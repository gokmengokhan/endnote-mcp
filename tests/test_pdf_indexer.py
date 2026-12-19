"""Tests for PDF file lookup."""

from pathlib import Path
from urllib.parse import quote

import pytest

from endnote_mcp.pdf_indexer import find_pdf, indexed_text_is_stale, read_pages


@pytest.fixture(autouse=True)
def _reset_pdf_cache():
    """Reset the global PDF cache between tests."""
    import endnote_mcp.pdf_indexer as mod
    mod._pdf_cache = {}
    mod._pdf_cache_dir = None
    yield
    mod._pdf_cache = {}
    mod._pdf_cache_dir = None


def test_find_pdf_direct(tmp_path):
    pdf = tmp_path / "test.pdf"
    pdf.write_bytes(b"%PDF-1.4 fake")
    result = find_pdf(tmp_path, "test.pdf")
    assert result == pdf


def test_find_pdf_cache(tmp_path):
    subdir = tmp_path / "subdir"
    subdir.mkdir()
    pdf = subdir / "nested.pdf"
    pdf.write_bytes(b"%PDF-1.4 fake")
    # Not at direct path, should be found via cache
    result = find_pdf(tmp_path, "nested.pdf")
    assert result == pdf


def test_find_pdf_not_found(tmp_path):
    result = find_pdf(tmp_path, "nonexistent.pdf")
    assert result is None


def test_find_pdf_empty_filename(tmp_path):
    result = find_pdf(tmp_path, "")
    assert result is None


def test_find_pdf_url_decoded(tmp_path):
    # Create a file with spaces in the name
    pdf = tmp_path / "my paper.pdf"
    pdf.write_bytes(b"%PDF-1.4 fake")
    # Look up with URL-encoded name
    encoded_name = quote("my paper.pdf")
    result = find_pdf(tmp_path, encoded_name)
    assert result == pdf


def _pdf(root, relative):
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"%PDF-1.4 fake")
    return path


def test_find_pdf_same_name_in_two_folders(tmp_path):
    first, second = _pdf(tmp_path, "111/main.pdf"), _pdf(tmp_path, "222/main.pdf")
    assert find_pdf(tmp_path, "111/main.pdf") == first
    assert find_pdf(tmp_path, "222/main.pdf") == second


def test_find_pdf_never_guesses(tmp_path):
    """Another record's file of the same name is not an answer."""
    for relative in ("111/main.pdf", "222/main.pdf", "333/single.pdf"):
        _pdf(tmp_path, relative)
    assert find_pdf(tmp_path, "444/main.pdf") is None
    assert find_pdf(tmp_path, "444/single.pdf") is None
    assert find_pdf(tmp_path, "main.pdf") is None


def test_find_pdf_folder_elsewhere(tmp_path):
    """pdf_dir may be set a level too high, or be a flat copy of the PDFs."""
    nested = _pdf(tmp_path, "PDF/111/main.pdf")
    _pdf(tmp_path, "PDF/222/main.pdf")
    loose = _pdf(tmp_path, "flat.pdf")
    assert find_pdf(tmp_path, "111/main.pdf") == nested
    assert find_pdf(tmp_path, "444/flat.pdf") == loose


def test_find_pdf_encoded_and_decomposed_names(tmp_path):
    spaced = _pdf(tmp_path, "111/my paper.pdf")
    assert find_pdf(tmp_path, "111/my%20paper.pdf") == spaced
    _pdf(tmp_path, "222/Bu\u0308hler.pdf")  # NFD, as macOS stores it
    found = find_pdf(tmp_path, "222/B\u00fchler.pdf")  # NFC, as the XML has it
    assert found is not None and found.parent.name == "222"


def test_find_pdf_stays_inside_pdf_dir(tmp_path):
    outside = _pdf(tmp_path, "private.pdf")
    inside = tmp_path / "PDF"
    inside.mkdir()
    assert find_pdf(inside, "../private.pdf") is None
    assert find_pdf(inside, str(outside)) is None


def test_indexed_text_is_stale(tmp_path):
    for relative in ("111/main.pdf", "222/main.pdf", "333/unique.pdf"):
        _pdf(tmp_path, relative)
    stale = lambda old, new: indexed_text_is_stale(tmp_path, old, new)
    assert not stale("111/main.pdf", "111/main.pdf")
    assert stale("main.pdf", "111/main.pdf")  # could have been read from 222
    assert not stale("unique.pdf", "333/unique.pdf")
    assert stale("unique.pdf", "444/unique.pdf")  # that file is another record's
    assert stale("111/main.pdf", "555/new.pdf")
    assert stale("111/main.pdf", "")
    assert not stale("gone.pdf", "666/gone.pdf")  # nothing it can be confused with


def test_read_pages_not_found():
    with pytest.raises(FileNotFoundError):
        read_pages("/nonexistent/path/to.pdf", 1, 5)
