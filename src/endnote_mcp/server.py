"""MCP server exposing 12 tools for Claude to interact with an EndNote library,
plus add_reference on macOS when the config opts in."""

from __future__ import annotations

import json
import logging
import os
import subprocess
import sys
from contextlib import contextmanager
from pathlib import Path

try:  # mcp >= 2.0 renamed FastMCP to MCPServer
    from mcp.server.mcpserver import MCPServer as _Server
except ImportError:  # mcp 1.x
    from mcp.server.fastmcp import FastMCP as _Server

from endnote_mcp.config import Config
from endnote_mcp.db import connect, get_stats
from endnote_mcp.search import (
    search_references as _search_refs,
    search_fulltext as _search_ft,
    search_library as _search_lib,
    get_reference_details as _get_details,
    list_by_topic as _list_topic,
    find_related as _find_related,
    get_references_batch as _get_refs_batch,
    search_semantic as _search_semantic,
)
from endnote_mcp.citation import (
    doi_url,
    format_bibtex,
    format_citation,
    group_temporary_citations,
)
from endnote_mcp.pdf_indexer import find_pdf, read_pages

logger = logging.getLogger(__name__)


def _doi_link(doi: str) -> str:
    """Format a DOI as a clickable link, or return empty string."""
    return f"  DOI: {doi_url(doi)}" if doi else ""

mcp = _Server(
    "EndNote Library",
    instructions=(
        "Search, cite, and read PDFs from the user's EndNote reference library. "
        "Each record has a number, shown as [n]; the other tools take it. "
        "Cite only records these tools return, formatted with get_citation or "
        "get_bibliography, never from memory. Quote only text read with "
        "search_fulltext or read_pdf_section. Page numbers in results count PDF "
        "pages from 1; for a citation, read the page and use the number printed on it."
    ),
)

# --- Lazy globals (initialized on first tool call) ---
_config: Config | None = None


def _get_config() -> Config:
    global _config
    if _config is None:
        _config = Config.load()
    return _config


@contextmanager
def _db():
    """Open a database connection for the duration of one tool call.

    mcp 2.x runs sync tools on anyio worker threads, which come and go (idle
    workers are retired after 10 s), and a sqlite3 connection refuses to be
    used from any thread but the one that opened it. A connection shared
    across calls therefore failed on the first call after an idle gap.
    Opening one per call costs under a millisecond, even on a large library,
    and leaves no connection shared between threads.
    """
    conn = connect(_get_config().db_path)
    try:
        yield conn
    finally:
        conn.close()


# ====================================================================
# Tool 1: search_references
# ====================================================================
@mcp.tool()
def search_references(
    query: str,
    year_from: str | None = None,
    year_to: str | None = None,
    author: str | None = None,
    ref_type: str | None = None,
    limit: int = 50,
) -> str:
    """Search your EndNote library by title, author, keywords, or abstract.

    Uses full-text search with BM25 relevance ranking.

    Args:
        query: Search terms (e.g. "social capital Bourdieu", "grounded theory").
            Terms are matched literally, so punctuation is safe; "quoted
            phrases" and the uppercase operators AND, OR and NOT are honoured.
        year_from: Optional start year filter (e.g. "2015").
        year_to: Optional end year filter (e.g. "2023").
        author: Optional author name filter (partial match).
        ref_type: Optional reference type filter (e.g. "Journal Article", "Book", "Patent").
        limit: Maximum results to return (default 50).
    """
    with _db() as conn:
        results = _search_refs(
            conn, query, year_from=year_from, year_to=year_to, author=author,
            ref_type=ref_type, limit=limit, search_notes=_get_config().search_notes,
        )
    if not results:
        return f"No references found for: {query}"
    lines = [f"Found {len(results)} reference(s):\n"]
    for r in results:
        kw = ", ".join(r["keywords"][:5]) if r.get("keywords") else ""
        lines.append(
            f"  [{r['rec_number']}] {r['authors']} ({r['year']}). {r['title']}."
            + (f" *{r['journal']}*." if r.get("journal") else "")
            + _doi_link(r.get("doi", ""))
            + (f"  Keywords: {kw}" if kw else "")
        )
    return "\n".join(lines)


# ====================================================================
# Tool 2: search_fulltext
# ====================================================================
@mcp.tool()
def search_fulltext(query: str, limit: int = 50) -> str:
    """Search inside the PDF content of your references.

    Finds specific quotes, methods, concepts, or passages within papers.
    Results are grouped by reference — each paper appears once with its
    top matching snippets listed underneath.

    Args:
        query: Search terms to find inside PDF text.
            Terms are matched literally, so punctuation is safe; "quoted
            phrases" and the uppercase operators AND, OR and NOT are honoured.
        limit: Maximum references to return (default 50).
    """
    with _db() as conn:
        results = _search_ft(conn, query, limit=limit)
    if not results:
        return f"No fulltext matches for: {query}"
    total_snippets = sum(len(r["snippets"]) for r in results)
    lines = [f"Found {total_snippets} match(es) across {len(results)} reference(s):\n"]
    for r in results:
        lines.append(
            f"  [{r['rec_number']}] {r['authors']} ({r['year']}). {r['title']}"
            + _doi_link(r.get("doi", ""))
        )
        for s in r["snippets"]:
            lines.append(f"      — page {s['page']}: ...{s['snippet']}...")
    return "\n".join(lines)


# ====================================================================
# Tool 3: search_library (combined metadata + PDF search)
# ====================================================================
@mcp.tool()
def search_library(
    query: str,
    year_from: str | None = None,
    year_to: str | None = None,
    author: str | None = None,
    ref_type: str | None = None,
    limit: int = 30,
) -> str:
    """Search your entire library — metadata, PDF content, and semantic similarity — in one call.

    Combines keyword search, full-text PDF search, and AI semantic search.
    References matching across multiple methods are ranked highest.

    Args:
        query: Search terms (e.g. "grounded theory", "social capital").
            Terms are matched literally, so punctuation is safe; "quoted
            phrases" and the uppercase operators AND, OR and NOT are honoured.
        year_from: Optional start year filter (e.g. "2015").
        year_to: Optional end year filter (e.g. "2023").
        author: Optional author name filter (partial match).
        ref_type: Optional reference type filter (e.g. "Journal Article", "Book", "Patent").
        limit: Maximum references to return (default 30).
    """
    with _db() as conn:
        results = _search_lib(
            conn, query,
            year_from=year_from, year_to=year_to, author=author,
            ref_type=ref_type, limit=limit, search_notes=_get_config().search_notes,
        )
    if not results:
        return f"No references found for: {query}"

    with_pdf = sum(1 for r in results if r.get("snippets"))
    lines = [f"Found {len(results)} reference(s) ({with_pdf} with PDF matches):\n"]
    for r in results:
        kw = ", ".join(r["keywords"][:5]) if r.get("keywords") else ""
        lines.append(
            f"  [{r['rec_number']}] {r['authors']} ({r['year']}). {r['title']}."
            + (f" *{r['journal']}*." if r.get("journal") else "")
            + _doi_link(r.get("doi", ""))
        )
        if kw:
            lines.append(f"    Keywords: {kw}")
        if r.get("snippets"):
            lines.append("    PDF matches:")
            for s in r["snippets"]:
                lines.append(f"      — page {s['page']}: ...{s['snippet']}...")
    return "\n".join(lines)


# ====================================================================
# Tool 4: get_reference_details
# ====================================================================
@mcp.tool()
def get_reference_details(rec_number: int) -> str:
    """Get full metadata for a reference by its record number.

    Returns all fields: abstract, keywords, DOI, authors, journal info, etc.

    Args:
        rec_number: The EndNote record number (shown in search results as [number]).
    """
    with _db() as conn:
        ref = _get_details(conn, rec_number)
    if ref is None:
        return f"Reference #{rec_number} not found."

    lines = [f"Reference #{rec_number}:"]
    lines.append(f"  Type: {ref.get('ref_type', 'Unknown')}")
    lines.append(f"  Title: {ref.get('title', '')}")
    authors = ref.get("authors", [])
    if authors:
        lines.append(f"  Authors: {'; '.join(authors)}")
    lines.append(f"  Year: {ref.get('year', '')}")
    if ref.get("journal"):
        lines.append(f"  Journal: {ref['journal']}")
    if ref.get("volume"):
        vol = ref["volume"]
        if ref.get("issue"):
            vol += f"({ref['issue']})"
        lines.append(f"  Volume: {vol}")
    if ref.get("pages"):
        lines.append(f"  Pages: {ref['pages']}")
    if ref.get("doi"):
        lines.append(f"  DOI: {ref['doi']}")
    if ref.get("url"):
        lines.append(f"  URL: {ref['url']}")
    if ref.get("access_date"):
        lines.append(f"  Access Date: {ref['access_date']}")
    if ref.get("publisher"):
        lines.append(f"  Publisher: {ref['publisher']}")
    if ref.get("isbn"):
        lines.append(f"  ISBN: {ref['isbn']}")
    keywords = ref.get("keywords", [])
    if keywords:
        lines.append(f"  Keywords: {', '.join(keywords)}")
    if ref.get("abstract"):
        lines.append(f"  Abstract: {ref['abstract']}")
    if ref.get("research_notes"):
        lines.append(f"  Research Notes: {ref['research_notes']}")
    if ref.get("notes"):
        lines.append(f"  Notes: {ref['notes']}")
    lines.append(f"  Indexed PDF pages: {ref.get('indexed_pdf_pages', 0)}")
    if ref.get("pdf_path"):
        lines.append(f"  PDF: {ref['pdf_path'].split('/')[-1]}")
    return "\n".join(lines)


# ====================================================================
# Tool 5: get_citation
# ====================================================================
@mcp.tool()
def get_citation(rec_number: int, style: str = "apa7") -> str:
    """Format a reference as a citation in a specific style.

    Use style "endnote" when the user writes in Word with EndNote: it returns a
    temporary citation such as {Smith, 2020 #42}, to put in the text exactly as
    returned. EndNote turns it into a live citation and adds the reference to
    the bibliography when the user runs Update Citations and Bibliography.
    Variants: {Smith, 2020 #42@15-17} cites pages, {see \\Smith, 2020 #42} adds
    a prefix, {, 2020 #42} leaves out the author, and {Smith, 2020 #42; Jones,
    2019 #7} cites two records together.

    Args:
        rec_number: The EndNote record number.
        style: Citation style — one of: apa7, harvard, vancouver, chicago, ieee,
            or endnote (temporary citation for Word).
    """
    with _db() as conn:
        ref = _get_details(conn, rec_number)
    if ref is None:
        return f"Reference #{rec_number} not found."

    try:
        citation = format_citation(ref, style)
    except ValueError as e:
        return str(e)

    return f"[{style.upper()}] {citation}"


# ====================================================================
# Tool 6: read_pdf_section
# ====================================================================
@mcp.tool()
def read_pdf_section(rec_number: int, start_page: int = 1, end_page: int = 5) -> str:
    """Read specific pages from a reference's PDF attachment.

    Args:
        rec_number: The EndNote record number.
        start_page: First page to read (1-based, default 1).
        end_page: Last page to read (1-based, default 5).
    """
    cfg = _get_config()
    with _db() as conn:
        ref = _get_details(conn, rec_number)
    if ref is None:
        return f"Reference #{rec_number} not found."

    pdf_filename = ref.get("pdf_path", "")
    if not pdf_filename:
        return f"No PDF attachment for reference #{rec_number}."

    pdf_path = find_pdf(cfg.pdf_dir, pdf_filename)
    if pdf_path is None:
        return f"PDF file not found: {pdf_filename}. If the file is in EndNote, re-index the library."

    # Enforce page limit
    max_pages = cfg.max_pdf_pages
    if end_page - start_page + 1 > max_pages:
        end_page = start_page + max_pages - 1

    try:
        pages = read_pages(pdf_path, start_page, end_page)
    except Exception as e:
        return f"Error reading PDF: {e}"

    if not pages:
        return f"No text extracted from pages {start_page}-{end_page}."

    lines = [f"PDF: {ref.get('title', '')} — pages {start_page}-{end_page} (of {pages[0]['total_pages']})\n"]
    for p in pages:
        lines.append(f"--- Page {p['page']} ---")
        lines.append(p["text"])
        lines.append("")
    return "\n".join(lines)


# ====================================================================
# Tool 7: list_references_by_topic
# ====================================================================
@mcp.tool()
def list_references_by_topic(
    topic: str,
    year_from: str | None = None,
    year_to: str | None = None,
    ref_type: str | None = None,
    limit: int = 50,
) -> str:
    """List references matching a broad topic or theme.

    Good for exploring what's in your library on a subject.

    Args:
        topic: Broad topic terms (e.g. "inequality", "qualitative methods").
            Terms are matched literally, so punctuation is safe; "quoted
            phrases" and the uppercase operators AND, OR and NOT are honoured.
        year_from: Optional start year filter.
        year_to: Optional end year filter.
        ref_type: Optional reference type filter (e.g. "Journal Article", "Book", "Patent").
        limit: Maximum results (default 50).
    """
    with _db() as conn:
        results = _list_topic(
            conn, topic, year_from=year_from, year_to=year_to, ref_type=ref_type,
            limit=limit, search_notes=_get_config().search_notes,
        )
    if not results:
        return f"No references found for topic: {topic}"
    lines = [f"Found {len(results)} reference(s) on '{topic}':\n"]
    for r in results:
        kw = ", ".join(r["keywords"][:5]) if r.get("keywords") else ""
        lines.append(
            f"  [{r['rec_number']}] {r['authors']} ({r['year']}). {r['title']}."
            + (f" *{r['journal']}*." if r.get("journal") else "")
            + _doi_link(r.get("doi", ""))
            + (f"  Keywords: {kw}" if kw else "")
        )
    return "\n".join(lines)


# ====================================================================
# Tool 8: find_related
# ====================================================================
@mcp.tool()
def find_related(rec_number: int, limit: int = 10) -> str:
    """Find references related to a given reference.

    Uses shared keywords, title terms, and topics to find similar papers
    in your library. Useful for literature reviews and discovering
    connected work.

    Args:
        rec_number: The record number to find related references for.
        limit: Maximum results (default 10).
    """
    with _db() as conn:
        ref = _get_details(conn, rec_number)
        if ref is None:
            return f"Reference #{rec_number} not found."

        results = _find_related(conn, rec_number, limit=limit)
    if not results:
        return f"No related references found for #{rec_number}."

    title = ref.get("title", "")
    lines = [f"References related to [{rec_number}] {title}:\n"]
    for r in results:
        kw = ", ".join(r["keywords"][:5]) if r.get("keywords") else ""
        lines.append(
            f"  [{r['rec_number']}] {r['authors']} ({r['year']}). {r['title']}."
            + (f" *{r['journal']}*." if r.get("journal") else "")
            + _doi_link(r.get("doi", ""))
            + (f"  Keywords: {kw}" if kw else "")
        )
    return "\n".join(lines)


# ====================================================================
# Tool 9: get_bibliography
# ====================================================================
@mcp.tool()
def get_bibliography(
    rec_numbers: str,
    style: str = "apa7",
    sort: str = "author",
) -> str:
    """Generate a formatted bibliography for multiple references.

    Produces a numbered reference list ready for use in a paper or report. With
    style "endnote" it returns temporary citations for Word instead, one per
    record and all in one group; EndNote then builds the bibliography itself.

    Args:
        rec_numbers: Comma-separated record numbers (e.g. "12,45,78,102").
        style: Citation style — one of: apa7, harvard, vancouver, chicago, ieee,
            or endnote (temporary citations for Word).
        sort: Sort order — "author" (alphabetical) or "year" (chronological).
    """
    try:
        numbers = [int(x.strip()) for x in rec_numbers.split(",") if x.strip()]
    except ValueError:
        return "Invalid rec_numbers format. Use comma-separated integers (e.g. '12,45,78')."

    if not numbers:
        return "No record numbers provided."

    with _db() as conn:
        refs = _get_refs_batch(conn, numbers)
    if not refs:
        return "None of the specified references were found."

    # Format citations
    entries: list[dict] = []
    not_found = set(numbers) - {r["rec_number"] for r in refs}
    for ref in refs:
        try:
            citation = format_citation(ref, style)
        except ValueError:
            citation = f"{ref.get('title', 'Unknown title')} (formatting error)"
        # Extract sort key
        authors = ref.get("authors", [])
        first_author = authors[0] if authors else ""
        entries.append({
            "citation": citation,
            "author_sort": first_author.lower(),
            "year": ref.get("year", ""),
            "rec_number": ref["rec_number"],
        })

    # Sort
    if sort == "year":
        entries.sort(key=lambda e: (e["year"] or "0", e["author_sort"]))
    else:
        entries.sort(key=lambda e: (e["author_sort"], e["year"] or "0"))

    if style.lower().strip() == "endnote":
        citations = [e["citation"] for e in entries]
        lines = [f"EndNote temporary citations ({len(entries)} references):\n"]
        lines += [f"  {c}" for c in citations]
        if len(citations) > 1:
            lines.append(f"\nCited together: {group_temporary_citations(citations)}")
        lines.append("\nEndNote builds the bibliography in Word from the citations in the text.")
    else:
        lines = [f"Bibliography ({len(entries)} references, {style.upper()}):\n"]
        for i, e in enumerate(entries, 1):
            lines.append(f"  {i}. {e['citation']}")

    if not_found:
        lines.append(f"\nNot found: {', '.join(str(n) for n in sorted(not_found))}")

    return "\n".join(lines)


# ====================================================================
# Tool 10: search_semantic
# ====================================================================
@mcp.tool()
def search_semantic(query: str, limit: int = 20) -> str:
    """Search your library by meaning, not just keywords.

    Uses AI embeddings to find references related to your query even when
    they use different terminology. For example, searching "how companies
    prepare for uncertain futures" will find papers on scenario planning,
    strategic foresight, and risk management.

    Requires: pip install endnote-mcp[semantic]

    Args:
        query: Describe what you're looking for in natural language.
        limit: Maximum results (default 20).
    """
    from endnote_mcp import embeddings

    if not embeddings.is_available():
        return (
            "Semantic search is not available. Install the required dependencies:\n"
            "  pip install endnote-mcp[semantic]\n"
            "Then run: endnote-mcp embed"
        )

    with _db() as conn:
        if not embeddings.has_embeddings(conn):
            return (
                "No embeddings found. Generate them first:\n"
                "  endnote-mcp embed"
            )

        results = _search_semantic(conn, query, limit=limit)
    if not results:
        return f"No semantic matches for: {query}"

    lines = [f"Found {len(results)} reference(s) by semantic similarity:\n"]
    for r in results:
        sim_pct = f"{r.get('similarity', 0):.0%}"
        kw = ", ".join(r["keywords"][:5]) if r.get("keywords") else ""
        lines.append(
            f"  [{r['rec_number']}] ({sim_pct}) {r['authors']} ({r['year']}). {r['title']}."
            + (f" *{r['journal']}*." if r.get("journal") else "")
            + _doi_link(r.get("doi", ""))
            + (f"  Keywords: {kw}" if kw else "")
        )
    return "\n".join(lines)


# ====================================================================
# Tool 11: get_bibtex
# ====================================================================
@mcp.tool()
def get_bibtex(rec_numbers: str) -> str:
    """Export references as BibTeX entries for use in LaTeX.

    Returns complete BibTeX entries that can be pasted into a .bib file.

    Args:
        rec_numbers: Comma-separated record numbers (e.g. "12,45,78").
    """
    try:
        numbers = [int(x.strip()) for x in rec_numbers.split(",") if x.strip()]
    except ValueError:
        return "Invalid rec_numbers format. Use comma-separated integers (e.g. '12,45,78')."

    if not numbers:
        return "No record numbers provided."

    with _db() as conn:
        refs = _get_refs_batch(conn, numbers)
    if not refs:
        return "None of the specified references were found."

    entries = []
    not_found = set(numbers) - {r["rec_number"] for r in refs}
    for ref in refs:
        entries.append(format_bibtex(ref))

    result = "\n\n".join(entries)

    if not_found:
        result += f"\n\n% Not found: {', '.join(str(n) for n in sorted(not_found))}"

    return result


# ====================================================================
# Tool 12: rebuild_index
# ====================================================================
@mcp.tool()
def rebuild_index() -> str:
    """Re-index your EndNote library after adding new references.

    Run this after you've exported a new XML file from EndNote.
    This re-parses the XML and extracts text from new PDFs only.
    """
    try:
        # Force UTF-8 in subprocess stdio so non-ASCII output doesn't crash
        # on Windows code pages (cp950 zh-TW, cp932 ja, cp949 ko, etc.).
        env = {**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1"}
        result = subprocess.run(
            [sys.executable, "-m", "endnote_mcp.cli", "index"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            env=env,
            timeout=7200,  # 2 hour timeout for large libraries
        )
        if result.returncode != 0:
            return (
                f"Re-indexing failed (exit code {result.returncode}).\n\n"
                f"Output:\n{result.stdout}\n"
                f"Errors:\n{result.stderr}"
            )

        # A fresh connection sees what the indexer just wrote.
        with _db() as conn:
            stats = get_stats(conn)
        return (
            f"Re-indexing complete.\n"
            f"  References: {stats['total_references']}\n"
            f"  PDFs indexed: {stats['references_with_pdf']}\n"
            f"  PDF pages: {stats['total_pdf_pages']}\n\n"
            f"Output:\n{result.stdout}"
        )
    except subprocess.TimeoutExpired:
        return "Re-indexing timed out after 2 hours. Try running the indexing script manually."
    except Exception as e:
        return f"Re-indexing failed: {e}"


# ====================================================================
# Tool 13 (opt-in, macOS): add_reference
# ====================================================================
def add_reference(
    reference_type: str,
    title: str,
    authors: list[str] | None = None,
    year: str = "",
    url: str = "",
    fields: dict[str, str | list[str]] | None = None,
    pdf_url: str = "",
    allow_duplicate: bool = False,
) -> str:
    """Add a new reference to the user's EndNote library.

    Use this only when the user asks to add a source to EndNote. Fill in only
    what the source itself states (its title page, cover, imprint or web
    page) and leave out a field rather than guess it. The record is labelled
    "Added by Claude", shows in EndNote's Recently Added group, and can be
    cited straight away with the [n] this returns. It first checks the
    library for the same DOI, URL, or title and year, and adds nothing if
    it finds one. Report back to the user what was stored.

    Args:
        reference_type: "Journal Article", "Book", "Book Section", "Report",
            "Web Page" or "Conference Proceedings". File a report from a
            government, agency or other organisation as "Report".
        title: The title as the source gives it.
        authors: Each person as "Last, First Middle", e.g. "Öztürk, İsmail Çağrı".
            Each organisation in braces, e.g. "{Scottish Government}". When an
            organisation issues a report with no named authors, it is the author.
        year: Four-digit year of publication.
        url: The source's web address. For a Report or Web Page, today's date
            goes into Access Date unless fields gives one.
        fields: Other fields, keyed by the name EndNote shows for the type, e.g.
            Report: Institution, Place Published, Report Number, Date, Pages, Series Title;
            Journal Article: Journal, Volume, Issue, Pages, DOI;
            Book: Publisher, Place Published, Edition, ISBN, Editor;
            Book Section: Book Title, Editor, Publisher, Place Published, Pages;
            Web Page: Publisher, Last Update Date, Access Date;
            Conference Proceedings: Conference Name, Conference Location, Editor, Pages.
            Names (Editor, Series Editor, ...) take a list written like authors;
            Keywords takes a list. An unknown field name returns the type's full list.
        pdf_url: Direct link to the source's PDF; it is downloaded and attached.
        allow_duplicate: Add it even if the library already has a matching record.
    """
    from endnote_mcp.endnote_app import EndNoteApp
    from endnote_mcp.writer import add_reference as _add

    return _add(
        EndNoteApp(), _get_config(),
        reference_type=reference_type, title=title, authors=authors, year=year,
        url=url, fields=fields, pdf_url=pdf_url, allow_duplicate=allow_duplicate,
    )


def register_optional_tools() -> list[str]:
    """Register the tools a config opts into; returns their names.

    add_reference writes to the user's EndNote library, so it is offered only
    when config.yaml sets add_references: true, and only on macOS, where
    EndNote can be driven through AppleScript. Called at startup, before the
    client first lists the tools.
    """
    if sys.platform != "darwin":
        return []
    try:
        cfg = _get_config()
    except Exception:  # no config yet: the other tools report that when used
        return []
    if not cfg.add_references:
        return []
    mcp.tool()(add_reference)
    return ["add_reference"]


# ====================================================================
# Entry point
# ====================================================================
def main():
    register_optional_tools()
    mcp.run()


if __name__ == "__main__":
    main()
