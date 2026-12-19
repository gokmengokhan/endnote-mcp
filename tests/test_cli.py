"""CLI behaviour that the server's rebuild_index tool depends on."""

import shutil
import sqlite3

import pymupdf
import pytest
import yaml
from click.testing import CliRunner

from endnote_mcp.cli import _run_index, cli


def test_index_reads_config_from_env(sample_xml, tmp_path, monkeypatch):
    """rebuild_index runs `endnote-mcp index` without --config, so a server
    configured through ENDNOTE_MCP_CONFIG, as the desktop bundle is, must have
    its indexer read that file rather than the platform default."""
    db_path = tmp_path / "library.db"
    config = tmp_path / "config.yaml"
    config.write_text(yaml.safe_dump({
        "endnote_xml": str(sample_xml),
        "pdf_dir": str(tmp_path),
        "db_path": str(db_path),
    }), encoding="utf-8")
    monkeypatch.setenv("ENDNOTE_MCP_CONFIG", str(config))
    # Keep the platform default out of reach: it may hold a real library.
    monkeypatch.setattr(
        "endnote_mcp.cli.get_default_config_path", lambda: tmp_path / "missing.yaml",
    )
    monkeypatch.setattr("endnote_mcp.embeddings.is_available", lambda: False)

    result = CliRunner().invoke(cli, ["index", "--skip-pdfs"])

    assert result.exit_code == 0, result.output
    conn = sqlite3.connect(db_path)
    assert conn.execute("SELECT COUNT(*) FROM references_").fetchone()[0] == 3
    conn.close()


@pytest.fixture
def library(tmp_path, monkeypatch, capfd):
    """Three records: two hold different papers under the same filename."""
    import endnote_mcp.pdf_indexer as pdf_indexer

    attachments = {1: "111/main.pdf", 2: "222/main.pdf", 3: "333/unique.pdf"}
    records = ""
    for rec_number, relative in attachments.items():
        path = tmp_path / "PDF" / relative
        path.parent.mkdir(parents=True)
        with pymupdf.open() as doc:
            doc.new_page().insert_text((72, 72), f"paper {rec_number}")
            doc.save(path)
        records += (
            f"<record><rec-number>{rec_number}</rec-number><urls><pdf-urls>"
            f"<url>internal-pdf://{relative}</url></pdf-urls></urls></record>"
        )
    (tmp_path / "library.xml").write_text(f"<xml><records>{records}</records></xml>", encoding="utf-8")
    config = tmp_path / "config.yaml"
    config.write_text(yaml.safe_dump({
        "endnote_xml": str(tmp_path / "library.xml"),
        "pdf_dir": str(tmp_path / "PDF"),
        "db_path": str(tmp_path / "library.db"),
    }), encoding="utf-8")

    class Library:
        pdf_dir = tmp_path / "PDF"

        def index(self):
            monkeypatch.setattr(pdf_indexer, "_pdf_cache", {})
            monkeypatch.setattr(pdf_indexer, "_pdf_cache_dir", None)
            # Not through CliRunner: PDF extraction needs a real stderr.
            _run_index(config)
            return capfd.readouterr().out

        def sql(self, *statements):
            with sqlite3.connect(tmp_path / "library.db") as conn:
                for statement in statements:
                    rows = conn.execute(statement).fetchall()
            conn.close()
            return rows

        def texts(self):
            return dict(self.sql("SELECT rec_number, text_content FROM pdf_pages"))

        def make_old(self):
            """The index as 1.6.1 left it: bare filenames, record 1 with record 2's text."""
            self.sql(
                "UPDATE references_ SET pdf_path = 'main.pdf' WHERE rec_number IN (1, 2)",
                "UPDATE references_ SET pdf_path = 'unique.pdf' WHERE rec_number = 3",
                "UPDATE pdf_pages SET text_content = 'paper 2' WHERE rec_number = 1",
                "UPDATE pdf_pages SET text_content = 'paper 3, kept' WHERE rec_number = 3",
            )

    return Library()


def test_index_same_filename_in_two_records(library):
    library.index()
    assert library.texts() == {1: "paper 1", 2: "paper 2", 3: "paper 3"}


def test_index_repairs_an_old_index(library):
    """An ordinary index run replaces text taken from another record's PDF,
    and reads again only the records that could be affected."""
    library.index()
    library.make_old()

    assert "2 records have a changed or ambiguous PDF" in library.index()
    assert library.texts() == {1: "paper 1", 2: "paper 2", 3: "paper 3, kept"}
    # The search index follows the pages
    assert library.sql(
        "SELECT pp.rec_number FROM pdf_fts JOIN pdf_pages pp ON pp.id = pdf_fts.rowid "
        "WHERE pdf_fts MATCH '\"paper 1\"'"
    ) == [(1,)]
    assert "ambiguous" not in library.index()


def test_index_without_pdf_folder_keeps_text(library):
    """A PDF folder that is away for one run (an unmounted drive) loses nothing,
    and the old index is still repaired once it is back."""
    library.index()
    library.make_old()
    away = library.pdf_dir.with_name("away")
    shutil.move(library.pdf_dir, away)
    library.index()
    assert library.texts() == {1: "paper 2", 2: "paper 2", 3: "paper 3, kept"}

    shutil.move(away, library.pdf_dir)
    library.index()
    assert library.texts() == {1: "paper 1", 2: "paper 2", 3: "paper 3, kept"}


def test_index_reads_a_replaced_pdf_again(library):
    library.index()
    xml = library.pdf_dir.with_name("library.xml")
    xml.write_text(xml.read_text("utf-8").replace("333/unique.pdf", "222/main.pdf"), encoding="utf-8")
    library.index()
    assert library.texts()[3] == "paper 2"
