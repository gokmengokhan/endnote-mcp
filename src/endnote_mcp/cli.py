"""Command-line interface for endnote-mcp.

Commands:
    endnote-mcp setup    — Interactive setup wizard (finds your library, configures paths)
    endnote-mcp index    — Index your library (incremental by default)
    endnote-mcp embed    — Generate semantic search embeddings
    endnote-mcp serve    — Start the MCP server (used by Claude Desktop)
    endnote-mcp status   — Show index statistics
    endnote-mcp install  — Add MCP server to Claude Desktop config
"""

from __future__ import annotations

import json
import logging
import os
import platform
import sys
import time
from pathlib import Path

import click
import yaml

from endnote_mcp.config import Config, get_config_dir, get_default_config_path

# Force UTF-8 stdio so non-ASCII output (✓, progress glyphs, Unicode filenames)
# doesn't crash on Windows code pages like cp950 (zh-TW), cp932 (ja), cp949 (ko).
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, OSError):
        pass


# ====================================================================
# Main group
# ====================================================================
@click.group()
@click.version_option()
def cli():
    """Connect your EndNote library to Claude via MCP.

    Get started:  endnote-mcp setup
    """
    pass


# ====================================================================
# setup — Interactive wizard
# ====================================================================
@cli.command()
def setup():
    """Interactive setup wizard — finds your library and configures everything."""
    click.echo()
    click.secho("  endnote-mcp — Setup Wizard", bold=True)
    click.secho("  Connect your reference library to Claude\n", dim=True)

    config_dir = get_config_dir()
    config_path = get_default_config_path()

    # --- Step 1: Find EndNote XML ---
    click.secho("Step 1: EndNote XML Export", bold=True)
    xml_path = _find_or_ask_xml()
    if xml_path is None:
        click.echo("\nSetup cancelled.")
        return
    click.secho(f"  ✓ {xml_path}\n", fg="green")

    # --- Step 2: Find PDF directory ---
    click.secho("Step 2: PDF Attachments Directory", bold=True)
    pdf_dir = _find_or_ask_pdf_dir(xml_path)
    if pdf_dir is None:
        click.echo("\nSetup cancelled.")
        return
    click.secho(f"  ✓ {pdf_dir}\n", fg="green")

    # --- Step 3: Database location ---
    db_path = config_dir / "library.db"

    # --- Step 4: Save config ---
    config_dir.mkdir(parents=True, exist_ok=True)
    config_data = {
        "endnote_xml": str(xml_path),
        "pdf_dir": str(pdf_dir),
        "db_path": str(db_path),
        "max_pdf_pages": 30,
    }
    with open(config_path, "w") as f:
        yaml.dump(config_data, f, default_flow_style=False, sort_keys=False)

    click.secho(f"Configuration saved to: {config_path}\n", fg="green")

    # --- Step 5: Offer to index now ---
    if click.confirm("Index your library now? (metadata takes ~1 sec, PDFs take longer)", default=True):
        skip_pdfs = not click.confirm(
            "Also extract text from PDFs? (enables fulltext search, takes ~1 min per 100 PDFs)",
            default=True,
        )
        click.echo()
        _run_index(config_path, full=True, skip_pdfs=skip_pdfs)

    # --- Step 6: Offer to install into Claude Desktop ---
    click.echo()
    if click.confirm("Add to Claude Desktop automatically?", default=True):
        _install_claude_desktop()

    click.echo()
    click.secho("Setup complete!", bold=True, fg="green")
    click.echo("Restart Claude Desktop, then try asking:")
    click.echo('  "Search my library for scenario planning"')
    click.echo('  "Give me the APA citation for reference #42"')


# ====================================================================
# index — Run indexing
# ====================================================================
@cli.command()
@click.option("--full", is_flag=True, help="Full re-index (clear and rebuild from scratch)")
@click.option("--skip-pdfs", is_flag=True, help="Skip PDF text extraction (metadata only)")
@click.option("--embed", is_flag=True, help="Also generate semantic search embeddings (requires endnote-mcp[semantic])")
@click.option("--config", type=click.Path(exists=True), envvar="ENDNOTE_MCP_CONFIG", help="Path to config.yaml")
def index(full, skip_pdfs, embed, config):
    """Index your EndNote library into the search database.

    By default, runs incrementally — only processes new references and PDFs.
    """
    config_path = config or get_default_config_path()
    if not Path(config_path).exists():
        click.secho("No configuration found. Run 'endnote-mcp setup' first.", fg="red")
        raise SystemExit(1)
    _run_index(config_path, full=full, skip_pdfs=skip_pdfs)
    if embed:
        _run_embed(config_path, full=full)
    else:
        # Auto-embed new references if semantic dependencies are available
        _auto_embed(config_path)


# ====================================================================
# serve — Start MCP server
# ====================================================================
@cli.command()
def serve():
    """Start the MCP server (called by Claude Desktop automatically)."""
    from endnote_mcp.server import main as run_server
    run_server()


# ====================================================================
# status — Show stats
# ====================================================================
@cli.command()
@click.option("--config", type=click.Path(exists=True), envvar="ENDNOTE_MCP_CONFIG", help="Path to config.yaml")
def status(config):
    """Show index statistics."""
    config_path = config or get_default_config_path()
    if not Path(config_path).exists():
        click.secho("No configuration found. Run 'endnote-mcp setup' first.", fg="red")
        raise SystemExit(1)

    cfg = Config.load(config_path)
    if not cfg.db_path.exists():
        click.secho("Database not found. Run 'endnote-mcp index' first.", fg="yellow")
        return

    from endnote_mcp.db import connect, get_stats
    conn = connect(cfg.db_path)
    stats = get_stats(conn)
    conn.close()

    click.echo()
    click.secho("  endnote-mcp — Library Status", bold=True)
    click.echo(f"  Config:       {config_path}")
    click.echo(f"  XML source:   {cfg.endnote_xml}")
    click.echo(f"  PDF dir:      {cfg.pdf_dir}")
    click.echo(f"  Database:     {cfg.db_path} ({cfg.db_path.stat().st_size / 1024 / 1024:.1f} MB)")
    click.echo()
    click.echo(f"  References:        {stats['total_references']:,}")
    click.echo(f"  PDFs indexed:      {stats['references_with_pdf']:,}")
    click.echo(f"  PDF pages:         {stats['total_pdf_pages']:,}")
    emb = stats.get('references_with_embeddings', 0)
    if emb:
        click.echo(f"  Embeddings:        {emb:,}")
    else:
        click.echo(f"  Embeddings:        0  (run 'endnote-mcp embed' to enable semantic search)")
    click.echo()


# ====================================================================
# embed — Generate semantic search embeddings
# ====================================================================
@cli.command()
@click.option("--full", is_flag=True, help="Regenerate all embeddings from scratch")
@click.option("--config", type=click.Path(exists=True), envvar="ENDNOTE_MCP_CONFIG", help="Path to config.yaml")
def embed(full, config):
    """Generate semantic search embeddings for your references.

    Requires: pip install endnote-mcp[semantic]

    By default, only embeds references that don't have embeddings yet.
    """
    config_path = config or get_default_config_path()
    if not Path(config_path).exists():
        click.secho("No configuration found. Run 'endnote-mcp setup' first.", fg="red")
        raise SystemExit(1)
    _run_embed(config_path, full=full)


# ====================================================================
# install — Add to Claude Desktop
# ====================================================================
@cli.command()
def install():
    """Add the MCP server to Claude Desktop configuration."""
    _install_claude_desktop()


# ====================================================================
# Helpers
# ====================================================================

def _run_embed(config_path, *, full=False):
    """Generate embeddings for references."""
    from endnote_mcp import embeddings

    if not embeddings.is_available():
        click.secho(
            "Semantic search dependencies not installed.\n"
            "Install with:  uv tool install endnote-mcp[semantic]\n"
            "         or:   pip install endnote-mcp[semantic]",
            fg="red",
        )
        raise SystemExit(1)

    from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TaskProgressColumn, TimeRemainingColumn
    from endnote_mcp.config import Config
    from endnote_mcp.db import connect, upsert_embedding, clear_embeddings

    cfg = Config.load(config_path)
    conn = connect(cfg.db_path)

    if full:
        click.echo("Clearing existing embeddings...")
        clear_embeddings(conn)

    # Find references without embeddings
    rows = conn.execute("""
        SELECT r.rec_number, r.title, r.abstract, r.keywords
        FROM references_ r
        WHERE r.rec_number NOT IN (SELECT rec_number FROM reference_embeddings)
    """).fetchall()

    if not rows:
        click.echo("  All references already have embeddings.")
        conn.close()
        return

    click.echo(f"Loading embedding model ({embeddings.MODEL_NAME})...")
    model = embeddings.load_model()

    click.echo(f"Generating embeddings for {len(rows)} references...")

    batch_size = 64
    embedded = 0

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TaskProgressColumn(),
        TimeRemainingColumn(),
    ) as progress:
        task = progress.add_task("Embedding references...", total=len(rows))

        for i in range(0, len(rows), batch_size):
            batch_rows = rows[i:i + batch_size]

            texts = []
            rec_numbers = []
            for row in batch_rows:
                ref = {
                    "title": row["title"],
                    "abstract": row["abstract"],
                    "keywords": row["keywords"],
                }
                text = embeddings.build_search_text(ref)
                if text.strip():
                    texts.append(text)
                    rec_numbers.append(row["rec_number"])

            if texts:
                blobs = embeddings.encode_batch(model, texts)
                for rn, blob in zip(rec_numbers, blobs):
                    upsert_embedding(conn, rn, blob, embeddings.MODEL_NAME)
                embedded += len(blobs)

            progress.update(task, advance=len(batch_rows),
                           description=f"Embedding references... {embedded} done")

            if (i + batch_size) % (batch_size * 2) == 0:
                conn.commit()

    conn.commit()
    conn.close()

    click.secho(f"  ✓ {embedded:,} embeddings generated", fg="green")


def _auto_embed(config_path):
    """Auto-embed new references if semantic dependencies are installed."""
    try:
        from endnote_mcp import embeddings
        if not embeddings.is_available():
            return
    except Exception:
        return

    from endnote_mcp.config import Config
    from endnote_mcp.db import connect

    cfg = Config.load(config_path)
    conn = connect(cfg.db_path)

    # Check if there are un-embedded references
    count = conn.execute("""
        SELECT COUNT(*) FROM references_
        WHERE rec_number NOT IN (SELECT rec_number FROM reference_embeddings)
    """).fetchone()[0]
    conn.close()

    if count > 0:
        click.echo(f"\n  {count:,} references without embeddings — auto-embedding...")
        _run_embed(config_path, full=False)


# Directories that are enormous, cloud-backed (iCloud/Dropbox/OneDrive), or
# simply never hold a user's working EndNote library. Pruning these is what
# keeps auto-detection from stalling: on a fresh Mac mid-iCloud-sync, recursively
# globbing ~/Library or a CloudStorage tree blocks for minutes on dataless
# placeholder files that have to be fetched over the network (issue #4).
_SKIP_DIR_NAMES = {
    "Library",  # ~/Library only ever yields EndNote's cache/backup copies
    "Caches", "CloudStorage", "Containers", "Group Containers",
    "Mobile Documents", "Application Support", "Logs", "Mail", "Messages",
    "node_modules", "__pycache__", "venv", ".venv",
}
# Package-style directories: treat as opaque leaves — never descend into them.
_SKIP_DIR_SUFFIXES = (
    ".enlp", ".enl", ".Data",
    ".photoslibrary", ".musiclibrary", ".tvlibrary", ".aplibrary",
    ".app", ".bundle",
)


def _scan_for_libraries(
    roots: list[Path], *, max_depth: int = 5, time_budget: float = 8.0
) -> list[Path]:
    """Walk `roots` for .enlp/.enl libraries without ever hanging.

    Uses os.walk with in-place pruning of cloud/cache/package directories,
    a per-root depth limit, and a wall-clock budget. If the budget runs out
    (e.g. iCloud placeholders are blocking on the network) it returns whatever
    has been found so far rather than blocking — the wizard then falls back to
    asking for the path manually.
    """
    found: list[Path] = []
    deadline = time.monotonic() + time_budget
    for root in roots:
        if not root.exists():
            continue
        base_depth = len(root.parts)
        for dirpath, dirnames, filenames in os.walk(root, topdown=True):
            if time.monotonic() > deadline:
                return found  # out of time — bail with what we have
            here = Path(dirpath)
            # Record libraries at this level (.enlp is a dir, .enl a file).
            found.extend(here / d for d in dirnames if d.endswith(".enlp"))
            found.extend(here / f for f in filenames if f.endswith(".enl"))
            # Enforce the depth limit relative to this search root.
            if len(here.parts) - base_depth >= max_depth:
                dirnames[:] = []
                continue
            # Prune heavy / cloud / hidden / package dirs in place so os.walk
            # does not descend into them.
            dirnames[:] = [
                d for d in dirnames
                if d not in _SKIP_DIR_NAMES
                and not d.startswith(".")
                and not d.endswith(_SKIP_DIR_SUFFIXES)
            ]
    return found


def _find_endnote_libraries(extra_dirs: list[Path] | None = None) -> list[Path]:
    """Auto-detect EndNote library files in the usual locations.

    Scans Documents/Desktop/Downloads (plus any `extra_dirs`, e.g. the folder
    holding the chosen XML export). Deliberately excludes ~/Library: it only
    ever yields EndNote's cache/backup copies, and recursively globbing it on a
    fresh Mac with iCloud sync would hang the setup wizard (issue #4).
    """
    home = Path.home()
    roots = [home / "Documents", home / "Desktop", home / "Downloads"]
    if extra_dirs:
        roots.extend(extra_dirs)
    # De-dup roots while preserving order.
    seen: set[Path] = set()
    roots = [r for r in roots if not (r in seen or seen.add(r))]
    return sorted(set(_scan_for_libraries(roots)))


def _find_xml_exports() -> list[Path]:
    """Find XML files that look like EndNote exports."""
    candidates = []
    home = Path.home()

    for d in [home / "Desktop", home / "Documents", home / "Downloads"]:
        if not d.exists():
            continue
        for xml_file in d.glob("*.xml"):
            # Quick check: is it an EndNote XML? (look for <records> tag)
            try:
                with open(xml_file, "rb") as f:
                    head = f.read(2048)
                if b"<records>" in head or b"<record>" in head:
                    candidates.append(xml_file)
            except (PermissionError, OSError):
                continue

    return sorted(candidates, key=lambda p: p.stat().st_mtime, reverse=True)


def _find_pdf_dir_for_library(library_path: Path) -> Path | None:
    """Given an .enlp or .enl path, find its PDF directory.

    Checks the standard EndNote layout (<lib>.Data/PDF) by direct path before
    any scan, so we never walk thousands of PDFs just to locate the folder.
    """
    # .enlp package: standard layout is <lib>.enlp/<stem>.Data/PDF
    if library_path.suffix == ".enlp":
        direct = library_path / f"{library_path.stem}.Data" / "PDF"
        if direct.is_dir():
            return direct
        # Fallback: any *.Data/PDF one level inside the package.
        for data in library_path.glob("*.Data"):
            pdf_dir = data / "PDF"
            if pdf_dir.is_dir():
                return pdf_dir
        return None

    # .enl file: sibling <stem>.Data/PDF
    pdf_dir = library_path.with_suffix(".Data") / "PDF"
    if pdf_dir.is_dir():
        return pdf_dir

    # Or any *.Data/PDF next to the library file.
    for d in library_path.parent.glob("*.Data"):
        pdf_dir = d / "PDF"
        if pdf_dir.is_dir():
            return pdf_dir

    return None


def _count_pdfs(pdf_dir: Path, *, cap: int = 2000, time_budget: float = 2.0) -> tuple[int, bool]:
    """Count PDFs under a directory for the picker label.

    EndNote nests PDFs in per-record subfolders (PDF/<id>/file.pdf), so a
    non-recursive glob always reports 0. This recurses, but caps both the count
    and wall-clock time so it never stalls. Returns (count, was_capped).
    """
    deadline = time.monotonic() + time_budget
    n = 0
    try:
        for _ in pdf_dir.rglob("*.pdf"):
            n += 1
            if n >= cap or time.monotonic() > deadline:
                return n, True
    except OSError:
        pass
    return n, False


def _find_or_ask_xml() -> Path | None:
    """Find XML exports or ask the user to provide one."""
    xml_files = _find_xml_exports()

    if xml_files:
        click.echo("  Found EndNote XML export(s):")
        for i, path in enumerate(xml_files[:5], 1):
            size_mb = path.stat().st_size / 1024 / 1024
            click.echo(f"    [{i}] {path.name} ({size_mb:.1f} MB) — {path.parent}")

        click.echo(f"    [0] Enter a different path")
        choice = click.prompt("  Select", type=int, default=1)

        if 1 <= choice <= len(xml_files):
            return xml_files[choice - 1]

    click.echo("  No EndNote XML export found automatically.")
    click.echo("  In EndNote: File → Export → choose XML format")
    path_str = click.prompt("  Path to your exported XML file")
    path = Path(path_str).expanduser().resolve()
    if path.exists():
        return path

    click.secho(f"  File not found: {path}", fg="red")
    return None


def _find_or_ask_pdf_dir(xml_path: Path) -> Path | None:
    """Find the PDF directory or ask the user."""
    # Seed the search with the folder holding the XML export — the library is
    # often right next to it. This scan is bounded so it never hangs (issue #4).
    click.echo("  Scanning for your EndNote library…")
    libraries = _find_endnote_libraries(extra_dirs=[xml_path.parent])
    pdf_dirs = []
    for lib in libraries:
        pdf_dir = _find_pdf_dir_for_library(lib)
        if pdf_dir:
            count, capped = _count_pdfs(pdf_dir)
            pdf_dirs.append((pdf_dir, count, capped, lib))

    if pdf_dirs:
        click.echo("  Found PDF directories:")
        for i, (path, count, capped, lib) in enumerate(pdf_dirs[:5], 1):
            label = f"{count:,}+" if capped else f"{count:,}"
            click.echo(f"    [{i}] {path} ({label} PDFs)")

        click.echo(f"    [0] Enter a different path")
        choice = click.prompt("  Select", type=int, default=1)

        if 1 <= choice <= len(pdf_dirs):
            return pdf_dirs[choice - 1][0]

    click.echo("  Could not auto-detect your PDF directory.")
    click.echo("  It's usually inside your library's .Data/PDF folder, e.g.")
    click.echo("    ~/Documents/My EndNote Library.enlp/My EndNote Library.Data/PDF")
    path_str = click.prompt("  Path to your PDF directory")
    path = Path(path_str).expanduser().resolve()
    if path.exists():
        return path

    click.secho(f"  Directory not found: {path}", fg="red")
    return None


def _run_index(config_path, *, full=False, skip_pdfs=False):
    """Run the indexing process with progress display."""
    from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TaskProgressColumn, TimeRemainingColumn
    from endnote_mcp.config import Config
    from endnote_mcp.db import (
        connect, clear_all, delete_pdf_pages, get_stats, insert_pdf_page, upsert_reference,
    )
    from endnote_mcp.endnote_parser import parse_endnote_xml
    from endnote_mcp.pdf_indexer import extract_pages, find_pdf, indexed_text_is_stale

    cfg = Config.load(config_path)

    if not cfg.endnote_xml.exists():
        click.secho(f"XML file not found: {cfg.endnote_xml}", fg="red")
        raise SystemExit(1)

    conn = connect(cfg.db_path)

    if full:
        click.echo("Clearing existing data...")
        clear_all(conn)

    # --- Phase 1: Parse XML ---
    # First pass to count records
    click.echo(f"Reading {cfg.endnote_xml.name}...")
    ref_count = 0
    pdf_refs = []
    stale_count = 0
    # PDF path of every record whose text is already in the index
    indexed_paths = dict(conn.execute("""
        SELECT rec_number, COALESCE(pdf_path, '') FROM references_
        WHERE rec_number IN (SELECT rec_number FROM pdf_pages)
    """).fetchall())
    pdf_dir_available = cfg.pdf_dir.is_dir()

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TaskProgressColumn(),
        TimeRemainingColumn(),
    ) as progress:
        task = progress.add_task("Parsing references...", total=None)

        for ref in parse_endnote_xml(cfg.endnote_xml):
            rec_number = ref["rec_number"]
            if rec_number in indexed_paths:
                old_path = indexed_paths[rec_number]
                if not pdf_dir_available:
                    # Nothing to compare with: keep the old path, so that the
                    # next run still sees the change.
                    ref["pdf_path"] = old_path
                elif indexed_text_is_stale(cfg.pdf_dir, old_path, ref["pdf_path"]):
                    # Same transaction as the new path: if this run stops here,
                    # the next one still finds the record without text.
                    delete_pdf_pages(conn, rec_number)
                    stale_count += 1
            upsert_reference(conn, ref)
            ref_count += 1
            if ref.get("pdf_path"):
                pdf_refs.append((ref["rec_number"], ref["pdf_path"]))
            progress.update(task, completed=ref_count, description=f"Parsing references... {ref_count}")
            if ref_count % 500 == 0:
                conn.commit()

        conn.commit()
        progress.update(task, description=f"Parsed {ref_count} references", completed=ref_count, total=ref_count)

    click.secho(f"  ✓ {ref_count:,} references parsed ({len(pdf_refs):,} with PDFs)", fg="green")
    if stale_count:
        click.echo(f"  {stale_count:,} records have a changed or ambiguous PDF — reading them again")

    # --- Phase 2: Extract PDFs ---
    if not skip_pdfs and pdf_refs:
        # Check already indexed
        already_indexed = set()
        if not full:
            rows = conn.execute("SELECT DISTINCT rec_number FROM pdf_pages").fetchall()
            already_indexed = {row[0] for row in rows}
            if already_indexed:
                click.echo(f"  {len(already_indexed):,} PDFs already indexed — skipping")

        new_pdf_refs = [(r, p) for r, p in pdf_refs if r not in already_indexed]

        if new_pdf_refs:
            pdf_ok = 0
            pdf_fail = 0
            pdf_skipped = 0
            total_pages = 0
            max_pdf_size = 200 * 1024 * 1024  # Skip PDFs larger than 200 MB

            with Progress(
                SpinnerColumn(),
                TextColumn("[progress.description]{task.description}"),
                BarColumn(),
                TaskProgressColumn(),
                TimeRemainingColumn(),
            ) as progress:
                task = progress.add_task("Extracting PDFs...", total=len(new_pdf_refs))

                for i, (rec_number, pdf_filename) in enumerate(new_pdf_refs, 1):
                    pdf_path = find_pdf(cfg.pdf_dir, pdf_filename)
                    if pdf_path is None:
                        pdf_fail += 1
                        progress.update(task, advance=1)
                        continue

                    file_size = pdf_path.stat().st_size
                    if file_size > max_pdf_size:
                        pdf_skipped += 1
                        progress.update(task, advance=1)
                        continue

                    # Give large PDFs (>50 MB) more time to extract
                    timeout = 120 if file_size > 50 * 1024 * 1024 else 30

                    try:
                        page_count = 0
                        for page_num, text in extract_pages(pdf_path, timeout=timeout):
                            insert_pdf_page(conn, rec_number, page_num, text)
                            page_count += 1
                        total_pages += page_count
                        pdf_ok += 1
                    except Exception:
                        pdf_fail += 1

                    progress.update(task, advance=1, description=f"Extracting PDFs... ({pdf_ok} OK, {pdf_fail} failed)")

                    # Commit every 25 PDFs for more visible progress
                    if i % 25 == 0:
                        conn.commit()

                conn.commit()

            summary = f"  ✓ {pdf_ok:,} PDFs extracted ({total_pages:,} pages)"
            if pdf_fail:
                summary += f", {pdf_fail} not found"
            if pdf_skipped:
                summary += f", {pdf_skipped} skipped (>200 MB)"
            click.secho(summary, fg="green")
        else:
            click.echo("  No new PDFs to index.")

    elif skip_pdfs:
        click.echo("  Skipping PDF extraction.")

    # --- Summary ---
    stats = get_stats(conn)
    conn.close()

    click.echo()
    click.secho("Indexing complete!", bold=True, fg="green")
    click.echo(f"  References:   {stats['total_references']:,}")
    click.echo(f"  PDFs indexed: {stats['references_with_pdf']:,}")
    click.echo(f"  PDF pages:    {stats['total_pdf_pages']:,}")
    click.echo(f"  Database:     {cfg.db_path}")


def _install_claude_desktop():
    """Add MCP server entry to Claude Desktop config."""
    if platform.system() == "Darwin":
        config_path = Path.home() / "Library" / "Application Support" / "Claude" / "claude_desktop_config.json"
    elif platform.system() == "Windows":
        config_path = Path(os.environ.get("APPDATA", "")) / "Claude" / "claude_desktop_config.json"
    else:
        config_path = Path.home() / ".config" / "claude" / "claude_desktop_config.json"

    if not config_path.parent.exists():
        click.secho("Claude Desktop config directory not found. Is Claude Desktop installed?", fg="red")
        return

    # Find uv or python executable
    uv_path = _find_uv()

    if uv_path:
        server_entry = {
            "command": str(uv_path),
            "args": ["run", "--directory", str(Path(__file__).resolve().parents[2]), "endnote-mcp", "serve"],
        }
    else:
        # Fallback to direct python
        server_entry = {
            "command": sys.executable,
            "args": ["-m", "endnote_mcp.cli", "serve"],
        }

    # Read existing config or create new
    if config_path.exists():
        with open(config_path) as f:
            config = json.load(f)
    else:
        config = {}

    if "mcpServers" not in config:
        config["mcpServers"] = {}

    config["mcpServers"]["endnote-library"] = server_entry

    with open(config_path, "w") as f:
        json.dump(config, f, indent=2)

    click.secho(f"  ✓ Added to Claude Desktop config: {config_path}", fg="green")
    click.echo("  Restart Claude Desktop to activate.")


def _find_uv() -> Path | None:
    """Find the uv executable."""
    import shutil
    # Check common locations
    uv = shutil.which("uv")
    if uv:
        return Path(uv)

    for candidate in [
        Path.home() / ".local" / "bin" / "uv",
        Path.home() / ".cargo" / "bin" / "uv",
        Path("/usr/local/bin/uv"),
        Path("/opt/homebrew/bin/uv"),
    ]:
        if candidate.exists():
            return candidate

    return None


def main():
    cli()


if __name__ == "__main__":
    main()
