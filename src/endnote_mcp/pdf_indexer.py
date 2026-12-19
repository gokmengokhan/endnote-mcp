"""Extract text from PDFs using PyMuPDF."""

from __future__ import annotations

import contextlib
import logging
import os
import signal
import sys
import unicodedata
from pathlib import Path
from typing import Generator
from urllib.parse import unquote

# Not `import fitz`: since PyMuPDF 1.28.2 that prints a deprecation warning to
# stdout, which is the MCP protocol channel when the server runs over stdio.
import pymupdf


@contextlib.contextmanager
def _suppress_stderr():
    """Suppress stderr to silence harmless MuPDF warnings."""
    stderr_fd = sys.stderr.fileno()
    old_fd = os.dup(stderr_fd)
    devnull = os.open(os.devnull, os.O_WRONLY)
    try:
        os.dup2(devnull, stderr_fd)
        yield
    finally:
        os.dup2(old_fd, stderr_fd)
        os.close(old_fd)
        os.close(devnull)


class _PdfTimeout(Exception):
    pass


def _timeout_handler(signum, frame):
    raise _PdfTimeout("PDF extraction timed out")

logger = logging.getLogger(__name__)

# Cached filename → paths mapping (built once per pdf_dir). Several attachments
# can share a filename, so each name keeps every path it was found at.
_pdf_cache: dict[str, list[Path]] = {}
_pdf_cache_dir: Path | None = None


def _name_forms(name: str) -> list[str]:
    """The ways one filename may be written: as given, URL-decoded, and both in NFC.

    macOS stores filenames in NFD while EndNote's XML has them in NFC.
    """
    forms = [name, unquote(name)]
    forms += [unicodedata.normalize("NFC", form) for form in forms]
    return list(dict.fromkeys(forms))


def _build_pdf_cache(pdf_dir: Path) -> None:
    """Scan pdf_dir once and cache all PDF paths by filename."""
    global _pdf_cache, _pdf_cache_dir
    if _pdf_cache_dir == pdf_dir and _pdf_cache:
        return
    logger.info("Building PDF file cache for %s...", pdf_dir)
    _pdf_cache = {}
    count = 0
    for path in pdf_dir.rglob("*.[pP][dD][fF]"):
        count += 1
        for form in _name_forms(path.name):
            _pdf_cache.setdefault(form, []).append(path)
    _pdf_cache_dir = pdf_dir
    logger.info("Cached %d PDF files.", count)


def _paths_named(pdf_dir: Path, filename: str) -> list[Path]:
    """Every PDF under pdf_dir with this filename."""
    _build_pdf_cache(pdf_dir)
    found = (path for form in _name_forms(filename) for path in _pdf_cache.get(form, []))
    return list(dict.fromkeys(found))


def extract_pages(pdf_path: str | Path, timeout: int = 30) -> list[tuple[int, str]]:
    """Extract (page_number, text) for each page in a PDF.

    Page numbers are 1-based to match human-readable page references.
    Returns a list instead of generator so the timeout covers the full extraction.
    Skips PDFs that take longer than `timeout` seconds.
    """
    pdf_path = Path(pdf_path)

    # Set alarm-based timeout (Unix only, ignored on Windows)
    old_handler = None
    try:
        old_handler = signal.signal(signal.SIGALRM, _timeout_handler)
        signal.alarm(timeout)
    except (OSError, AttributeError):
        pass  # Windows or signal not available

    try:
        with _suppress_stderr():
            doc = pymupdf.open(str(pdf_path))
    except _PdfTimeout:
        logger.warning("Timeout opening PDF %s", pdf_path.name)
        return []
    except Exception as e:
        logger.warning("Failed to open PDF %s: %s", pdf_path.name, e)
        return []

    results = []
    try:
        with _suppress_stderr():
            for page_idx in range(len(doc)):
                page = doc[page_idx]
                text = page.get_text("text")
                if text and text.strip():
                    results.append((page_idx + 1, text.strip()))
    except _PdfTimeout:
        logger.warning("Timeout extracting PDF %s (got %d pages before timeout)", pdf_path.name, len(results))
    finally:
        doc.close()
        # Cancel alarm and restore handler
        try:
            signal.alarm(0)
            if old_handler is not None:
                signal.signal(signal.SIGALRM, old_handler)
        except (OSError, AttributeError):
            pass

    return results


def read_pages(pdf_path: str | Path, start: int, end: int) -> list[dict]:
    """Read specific pages from a PDF.

    Args:
        pdf_path: Path to the PDF file.
        start: First page to read (1-based, inclusive).
        end: Last page to read (1-based, inclusive).

    Returns:
        List of dicts with 'page' and 'text' keys.
    """
    pdf_path = Path(pdf_path)
    if not pdf_path.exists():
        raise FileNotFoundError(f"PDF not found: {pdf_path}")

    with _suppress_stderr():
        doc = pymupdf.open(str(pdf_path))
    results = []
    try:
        total = len(doc)
        start = max(1, start)
        end = min(total, end)
        with _suppress_stderr():
            for page_num in range(start, end + 1):
                page = doc[page_num - 1]
                text = page.get_text("text").strip()
                results.append({"page": page_num, "text": text, "total_pages": total})
    finally:
        doc.close()

    return results


def find_pdf(pdf_dir: Path, pdf_path: str) -> Path | None:
    """Locate a record's PDF, given its path as EndNote stores it.

    That path is normally "0123456789/smith.pdf". If the file is not there, a
    file of the same name is accepted only when it must be the same attachment:
    it sits in a folder of the same name, or loose in pdf_dir. Any other match
    could be a different paper, so the answer is None rather than a guess.

    A path without a folder (an index made before 1.6.2) is looked up by name,
    and found only if a single file has that name.
    """
    if not pdf_path:
        return None

    for form in _name_forms(pdf_path):
        relative = Path(form)
        if relative.is_absolute() or ".." in relative.parts:
            continue  # never leave pdf_dir
        direct = pdf_dir / relative
        if direct.exists():
            return direct

    *folders, filename = pdf_path.split("/")
    candidates = _paths_named(pdf_dir, filename)
    if folders:
        candidates = (
            [path for path in candidates if path.parent.name == folders[-1]]
            or [path for path in candidates if path.parent == pdf_dir]
        )
    return candidates[0] if len(candidates) == 1 else None


def indexed_text_is_stale(pdf_dir: Path, old_path: str, new_path: str) -> bool:
    """Whether text indexed for old_path may not belong to the PDF at new_path.

    Indexes made before 1.6.2 kept only the filename and could take the text
    from another record's file of the same name. Where the name is unique the
    text is right, so moving to the full path costs no new extraction.
    """
    if old_path == new_path:
        return False
    filename = new_path.split("/")[-1]
    if old_path != filename:
        return True  # the record has a different PDF now
    same_name = _paths_named(pdf_dir, filename)
    if len(same_name) == 1:
        return find_pdf(pdf_dir, new_path) is None  # the one file is another record's
    return len(same_name) > 1
