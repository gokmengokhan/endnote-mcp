<!-- mcp-name: io.github.gokmengokhan/endnote-mcp -->
# endnote-mcp

**A reading room for your EndNote library.** Your files stay on your computer. Claude sees only what it asks for. [Install it.](#register-how-to-install)

<sub>Unofficial and independent: not made, endorsed or sponsored by Clarivate, which owns EndNote.</sub>

<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="docs/pictures/room-plan-dark-m.svg">
  <source media="(max-width: 600px)" srcset="docs/pictures/room-plan-light-m.svg">
  <source media="(prefers-color-scheme: dark)" srcset="docs/pictures/room-plan-dark.svg">
  <img src="https://raw.githubusercontent.com/gokmengokhan/endnote-mcp/main/docs/pictures/room-plan-light.svg" width="100%" alt="A floor plan of two joined rooms. The left room, with solid walls, is your computer: shelves for your EndNote library and PDFs, an index, and a desk called endnote-mcp. The right room is round: your chat with Claude, with a seat for you and a seat for Claude. One counter joins the rooms. A numbered line runs from you to Claude, across the counter, to the index and one shelf, and back across the counter to Claude. The line changes colour where it crosses.">
</picture>

1. **You ask** Claude a question.
2. **Claude asks the desk.** The desk is endnote-mcp. It runs on your computer.
3. **The desk searches the index** it made from your library.
4. **It opens the PDF** and finds the passage.
5. **Only the results and that passage cross the counter.** Claude gives the record number and the page.

The line changes colour where it leaves your computer.

[![Tests](https://github.com/gokmengokhan/endnote-mcp/actions/workflows/test.yml/badge.svg?branch=main)](https://github.com/gokmengokhan/endnote-mcp/actions/workflows/test.yml)
[![PyPI](https://img.shields.io/pypi/v/endnote-mcp)](https://pypi.org/project/endnote-mcp/)
[![DOI](https://img.shields.io/badge/DOI-10.5281%2Fzenodo.18617546-1f6feb)](https://doi.org/10.5281/zenodo.18617546)
[![License](https://img.shields.io/pypi/l/endnote-mcp)](https://github.com/gokmengokhan/endnote-mcp/blob/main/LICENSE)
[![gokmengokhan/endnote-mcp MCP server](https://glama.ai/mcp/servers/gokmengokhan/endnote-mcp/badges/score.svg)](https://glama.ai/mcp/servers/gokmengokhan/endnote-mcp)

## Rules of the room

Archives ask readers to keep rules like these.[^rules] Here, each rule is something the software does, or tells Claude to do.

| Rule | What it means here |
|---|---|
| **Pencils only** | The desk reads your library and does not change it. One extra tool can add a reference, on macOS only. It is off until you switch it on.[^readonly] |
| **Ask by number** | Every result carries its EndNote record number, so you can find the book again.[^number] |
| **One box at a time** | Claude can read up to 30 pages per request, never the whole shelf at once.[^pages] |
| **Books stay in the building** | Your library, PDFs and index stay on your computer. Search results and the passages Claude reads go into your chat.[^local] |
| **Note the printed page** | Page 6 of a PDF can be printed page 82. Claude is told to use the number printed on the page.[^printed] |
| **If it is not on the shelf, we say so** | When nothing matches, the desk answers "No references found". Claude is told never to cite from memory.[^empty] |

These rules lower the risk of invented references. They do not remove it: Claude can still misread a page, or break a rule it was given. So two more rules are yours.

- **Read the page before you cite it.**
- **Ask a librarian** if your PDFs came through a library. Some databases limit what you may do with them in AI tools.

## What happens to the text that crosses

It becomes part of your chat with Claude, and Anthropic handles it. Its [policy for personal plans](https://privacy.claude.com/en/articles/10023580-is-my-data-used-for-model-training) says that raw content from MCP tools like this one is not used to improve its models, unless you copy it into the chat yourself. The rest of the chat follows your privacy settings. Work and university plans have their own terms. Checked on 17 December 2026.

If you use another AI app, its own terms apply. The [privacy page](https://github.com/gokmengokhan/endnote-mcp/blob/main/PRIVACY.md) lists what the tool keeps on your computer and when it goes online.

## Try the desk

Pick a question. The tool results in the first and last are real, shortened to fit. The record in the second is made up.

<details>
<summary><b>"What did Knight mean by uncertainty? Quote him, with the page."</b></summary>

The desk looks for the words.

```text
search_fulltext  "radically distinct from the familiar notion"

Found 1 match(es) across 1 reference(s):
  [1252] Derbyshire, James (2017). Potential surprise theory as a
         theoretical foundation for scenario planning
      page 6
```

What would you do next?

- <details><summary>Cite Knight, 1921, p. 19.</summary>

  Not yet. You have read Derbyshire, not Knight. The desk found the sentence only where Derbyshire quotes it, so nothing has checked it against Knight's book.

  </details>
- <details><summary>Cite it second hand.</summary>

  Fine, and honest: *(Knight, 1921, p. 19, as cited in Derbyshire, 2017, p. 82)*. PDF page 6 is printed page 82.

  </details>
- <details><summary>Open the book.</summary>

  Best. Page 19 of the 1921 edition has the sentence. Now you can cite Knight directly, because you have read him.

  </details>

</details>

<details>
<summary><b>"Cite record 42."</b></summary>

This record is made up, to show the problem. The desk gives you this.

> Smith, P. J. (n.d.). AN EXAMPLE ARTICLE. *Example Journal*, *0*(ja), null.

What went wrong?

- <details><summary>Claude made it up.</summary>

  No. The desk copied the record as it stands. The record has no year, the title is in capitals, and "Professor" was typed into the author's name, so it became the initial P.

  </details>
- <details><summary>The record is wrong.</summary>

  Yes. A wrong record gives a wrong citation. Fix the record in EndNote, then export again. The desk then gives you this:

  > Smith, J. (2020). An example article. *Example Journal*, *12*(3), 45–67.

  If the same article is in your library twice, merge the two.

  </details>

</details>

<details>
<summary><b>"What do I have on medieval beekeeping?"</b></summary>

```text
search_references  medieval beekeeping

No references found for: medieval beekeeping
```

Does that mean nothing has been written about it?

- <details><summary>Yes.</summary>

  No. It means your shelf has nothing. The library can only speak for itself.

  </details>
- <details><summary>No. My shelf has a gap.</summary>

  Right. Search the databases your library gives you, add what you find to EndNote, and come back.

  </details>

</details>

## Register: how to install

You need EndNote 20 or later and the Claude Desktop app. You do not need Python or a terminal.

1. **Export your library.** In EndNote, choose File > Export, pick the **XML** format and save the file.
2. **Download** [`endnote-mcp.mcpb`](https://github.com/gokmengokhan/endnote-mcp/releases/latest/download/endnote-mcp.mcpb), the newest version.
3. **Open that file.** Claude Desktop asks for two things: your XML file and your PDF folder.
4. **Ask Claude:** *"Search my library for grounded theory."*

The PDF folder is usually `<your library>.Data/PDF/`, next to your `.enl` file. In an `.enlp` library it is the `PDF/` folder inside.

Prefer the terminal, or use Claude Code or another AI app? See [the full reference](#everything-on-the-desk-full-reference) below.

## Why have a desk at all?

AI tools can invent references. In a 2026 test, 26 language models were asked to supply a missing reference for 69 passages. The best of them got every field right in 54.6% of its answers.[^study] You already have a library you trust. The desk lets Claude use it.

## For librarians

There is a [one-page desk sheet](https://github.com/gokmengokhan/endnote-mcp/blob/main/docs/for-libraries.md). It says what the tool installs, reads, writes and sends, and how to try it on one machine. Some databases limit what readers may do with their PDFs in AI tools, so the sheet asks you to check your licences first.

## Keeping the lights on: sponsors

endnote-mcp is free and has no funder. Some libraries run adopt-a-book schemes, where a gift helps to look after a book.[^adopt] You can do the same here with one part of the tool.

| Adopt | What your money keeps working | Kept by |
|---|---|---|
| APA 7th | Names, dates, chapters and reports as the manual asks | *open* |
| Harvard | The same, for a style with many local versions | *open* |
| Chicago, IEEE, Vancouver | Author lists, page ranges and sources | *open* |
| Live citations in Word | The link between Claude's text and EndNote's bibliography | *open* |
| Windows | Testing every release on Windows | *open* |

Sponsors pay for maintenance. They do not buy your data, a say in what the tool returns, or features that others cannot have.

[**Become a sponsor**](https://github.com/sponsors/gokmengokhan)

## Cite the room

> Gokmen, G. (2026). *endnote-mcp: Connecting EndNote Reference Libraries to Claude AI* (Version 1.6.2) [Computer software]. https://doi.org/10.5281/zenodo.18617546

Corrections that may affect citations you have already made are listed in [CORRECTIONS.md](https://github.com/gokmengokhan/endnote-mcp/blob/main/CORRECTIONS.md).

## Everything on the desk: full reference

<details>
<summary><b>All tools</b></summary>

| Tool | Description |
|------|-------------|
| `search_references` | Search by author, title, year, keywords, abstract (BM25 ranked, with DOI links) |
| `search_fulltext` | Search inside PDF content — find concepts, quotes, methods |
| `search_library` | Combined metadata + PDF search in one call |
| `search_semantic` | Search by meaning using AI embeddings (requires `endnote-mcp[semantic]`) |
| `get_reference_details` | Full metadata for a reference (abstract, keywords, DOI, etc.) |
| `get_citation` | Format as APA 7th, Harvard, Vancouver, Chicago, or IEEE, or as a live EndNote citation for Word |
| `get_bibtex` | Export references as BibTeX entries for LaTeX |
| `get_bibliography` | Generate a formatted bibliography for multiple references |
| `find_related` | Find similar references (uses embeddings when available) |
| `read_pdf_section` | Read specific pages from a PDF attachment |
| `list_references_by_topic` | Broad topic-based listing |
| `rebuild_index` | Re-index after updating your EndNote library |
| `add_reference` | Add a new reference to your EndNote library (macOS only, off until you switch it on) |

</details>

<details>
<summary><b>Install from the terminal (PyPI)</b></summary>

Prefer the terminal? This path gives you the `endnote-mcp` CLI for indexing and embedding.

#### 1. Install

```bash
# With uv (recommended)
uv tool install endnote-mcp

# Or with pip
pip install endnote-mcp
```

#### 2. Export your library from EndNote

In EndNote: **File → Export** → choose **XML** format → save to a convenient location (e.g., Desktop).

#### 3. Run the setup wizard

```bash
endnote-mcp setup
```

The wizard will:
- Auto-detect your XML export and PDF directory
- Create the configuration
- Index your library
- Configure Claude Desktop automatically

#### 4. Restart Claude Desktop

Quit and reopen Claude Desktop. You'll see "EndNote Library" in your MCP connectors.

</details>

<details>
<summary><b>Claude Code plugin and agent skill</b></summary>

The repo includes a skill, [`endnote-library`](https://github.com/gokmengokhan/endnote-mcp/blob/main/plugin/skills/endnote-library/SKILL.md), that teaches an agent how to work with your library: cite only records the tools return, take page numbers from the printed page rather than the PDF position, check quotations word for word, and verify a draft's references one by one.

**Claude Code.** Install the CLI and index your library first (steps 1–3 above), then run:

```
/plugin install endnote-mcp --marketplace gokmengokhan/endnote-mcp
```

On Claude Code before 2.1.275, run `/plugin marketplace add gokmengokhan/endnote-mcp`, then `/plugin install endnote-mcp@endnote-mcp`. The plugin adds the skill and starts the server with `endnote-mcp serve`, so that command must be on your PATH. If you already added the server with `claude mcp add` and the same command, Claude Code connects it only once; if yours uses another command or path, remove it with `claude mcp remove endnote` to avoid duplicate tools.

**Claude Desktop.** Zip the `plugin/skills/endnote-library/` folder and upload it under Customize > Skills.

**Other agents.** Agents that read Agent Skills (`SKILL.md` folders) can use the same skill: copy `plugin/skills/endnote-library/` into the agent's skills directory.

</details>

<details>
<summary><b>Other AI apps</b></summary>

endnote-mcp is a standard MCP server, so any app that can start a local (stdio) MCP server should be able to use it. It is tested with Claude Desktop and Claude Code; tell us in [an issue](https://github.com/gokmengokhan/endnote-mcp/issues) how it goes elsewhere.

Install the CLI (see *Install from the terminal* above) and run `endnote-mcp setup`, then add the server to the app's MCP settings. Most apps use this form:

```json
{
  "mcpServers": {
    "endnote": {
      "command": "endnote-mcp",
      "args": ["serve"]
    }
  }
}
```

If the app can't find the command, give its full path, which `which endnote-mcp` prints (`where endnote-mcp` on Windows). Apps that run only in a browser can't reach a server on your computer.

</details>

<details>
<summary><b>Search by meaning (optional)</b></summary>

Enable meaning-based search that finds references even when they use different terminology than your query. For example, searching *"how companies prepare for uncertain futures"* finds papers on scenario planning and strategic foresight.

```bash
# Install semantic search dependencies
pip install endnote-mcp[semantic]

# Generate embeddings (~3 min for 4,000 references)
endnote-mcp embed
```

This uses the lightweight [all-MiniLM-L6-v2](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2) model locally — no API keys needed, and no text leaves your machine for this step.

</details>

<details>
<summary><b>Commands</b></summary>

| Command | What It Does |
|---------|-------------|
| `endnote-mcp setup` | Interactive setup wizard |
| `endnote-mcp index` | Re-index after adding new references (incremental) |
| `endnote-mcp index --full` | Full re-index from scratch |
| `endnote-mcp index --skip-pdfs` | Index metadata only (fast, ~1 sec) |
| `endnote-mcp index --embed` | Re-index and generate embeddings |
| `endnote-mcp embed` | Generate semantic search embeddings |
| `endnote-mcp embed --full` | Regenerate all embeddings from scratch |
| `endnote-mcp status` | Show index statistics |
| `endnote-mcp install` | Add to Claude Desktop config |
| `endnote-mcp serve` | Start MCP server (used by Claude Desktop automatically) |

</details>

<details>
<summary><b>After you add references to EndNote</b></summary>

When you add new references to your EndNote library:

1. **Re-export XML** from EndNote (overwrite the same file)
2. Either:
   - Run `endnote-mcp index` from a terminal, **or**
   - Ask Claude: *"Rebuild my library index"*

Indexing is **incremental** — it only processes new references and PDFs, not the entire library again. If semantic search is installed, new references are automatically embedded.

</details>

<details>
<summary><b>Let Claude add references (macOS, off by default)</b></summary>

Switch this on and Claude can put a source it has found, say a government report, straight into EndNote: *"Add that report to my EndNote library."* Claude fills in only what the source states, and the tool:

1. checks your library for the same DOI, URL, or title and year, and adds nothing if it finds one;
2. writes each value into the field EndNote shows for that reference type (a Report's Institution and Report Number, a Web Page's Access Date, and so on);
3. downloads and attaches the PDF when given a direct link to it;
4. reads the new record back from EndNote and reports any field that came out differently;
5. labels it "Added by Claude" and adds it to the search index, so Claude can cite it at once.

It handles Journal Article, Book, Book Section, Report, Web Page and Conference Proceedings. To switch it on, add this to `config.yaml` and restart Claude Desktop:

```yaml
add_references: true
```

The first time, macOS asks whether Claude may control EndNote; allow it (System Settings > Privacy & Security > Automation). If EndNote or your library is closed, it is opened.

To review what Claude adds, create a Smart Group in EndNote with **Label contains Added by Claude**. New records collect there and in Recently Added; clear the label once you've checked a record and it leaves the group.

This is the only tool that writes to your library, which is why it is off by default. It needs macOS, because it drives the EndNote app through AppleScript (tested with EndNote 2025), and it is not part of the Desktop bundle. The library is the one `pdf_dir` sits in; set `endnote_library` if that can't be worked out. An attached PDF's text becomes searchable after the next `endnote-mcp index`.

</details>

<details>
<summary><b>Citation styles, BibTeX and live citations in Word</b></summary>

Five built-in styles:

- **APA 7th** — `get_citation(rec_number=42, style="apa7")`
- **Harvard** — `style="harvard"`
- **Vancouver** — `style="vancouver"`
- **Chicago** (Author-Date, 17th ed.) — `style="chicago"`
- **IEEE** — `style="ieee"`

Use `get_bibliography` to format multiple references at once, sorted by author or year.

Reports, government documents and web pages are cited as online sources: with their URL (or DOI) and, where the style asks for it, the access date from EndNote.

#### Live citations in Word

If you write in Word with EndNote, ask Claude for EndNote citations: *"Draft this paragraph with EndNote temporary citations."* Claude then cites with `style="endnote"`, which gives EndNote's own placeholder instead of finished text:

> Reframing can precede strategic change {Smith, 2020 #42; Jones, 2019 #7}.

Paste the text into Word and, with your library open in EndNote, choose **Update Citations and Bibliography** on the EndNote tab. The placeholders become live citations in your document's style, and EndNote adds the bibliography.

You can ask for page numbers (`{Smith, 2020 #42@15-17}`), a prefix (`{see \Smith, 2020 #42}`), or the year alone (`{, 2020 #42}`).

The number after `#` is the record's number in your library. A co-author's library numbers the same reference differently, so convert the citations on your own computer before you share the document.

#### BibTeX

Export references as BibTeX entries for use in LaTeX:

- Ask Claude: *"Export references 42 and 100 as BibTeX"*
- Or use the `get_bibtex` tool directly with comma-separated record numbers

Generates complete entries with proper entry types (`@article`, `@book`, `@inproceedings`, etc.), cite keys, and all available fields.

</details>

<details>
<summary><b>Configuration</b></summary>

Config is stored at:
- **macOS**: `~/Library/Application Support/endnote-mcp/config.yaml`
- **Windows**: `%APPDATA%/endnote-mcp/config.yaml`
- **Linux**: `~/.config/endnote-mcp/config.yaml`

```yaml
endnote_xml: /path/to/your/library.xml
pdf_dir: /path/to/your/Library.Data/PDF
db_path: /path/to/library.db    # auto-set by setup
max_pdf_pages: 30                # max pages per read request
search_notes: false              # include the EndNote Notes field in searches
add_references: false            # let Claude add references to EndNote (macOS)
endnote_library: /path/to/your/Library.enlp  # optional; inferred from pdf_dir
```

#### Notes fields

EndNote's **Research Notes** — where you keep your own summaries and judgments —
is indexed and searched by default, ranked just below keywords and above the
abstract.

The plain **Notes** field is indexed but excluded from matching, because
reference managers use it as a dumping ground on import: author affiliations,
email addresses, thesaurus terms. Set `search_notes: true` to include it. The
setting takes effect immediately — no re-index needed.

</details>

<details>
<summary><b>Speed</b></summary>

| Operation | Time (4,000 references) |
|-----------|------------------------|
| Metadata indexing | ~1 second |
| PDF extraction (first time) | ~1 min per 100 PDFs |
| PDF extraction (incremental) | Only new PDFs |
| Embedding generation | ~3 minutes |
| Keyword search | < 50 ms |
| Semantic search | < 200 ms |

</details>

<details>
<summary><b>Troubleshooting</b></summary>

**"No configuration found"** — Run `endnote-mcp setup`

**"XML file not found"** — Re-export from EndNote: File → Export → XML format

**"PDF not found"** — Check that `pdf_dir` in your config points to the correct `.Data/PDF` directory

**Search returns no results** — Run `endnote-mcp index` to rebuild the database

**Claude Desktop doesn't show the tool** — Run `endnote-mcp install`, then restart Claude Desktop

**"Semantic search is not available"** — Run `pip install endnote-mcp[semantic]` then `endnote-mcp embed`

**Client reports the server "failed to connect" / `CONNECTION_CLOSED`** — The client hides the underlying error. Run `echo '' | endnote-mcp serve` to see the real traceback (the JSON decode error it prints afterwards is just the empty input, not a fault).

</details>

<details>
<summary><b>For maintainers: build and release</b></summary>

#### Build the desktop bundle

Maintainers (or anyone working from source) can build it with:

```bash
bash scripts/build_mcpb.sh
# → dist/endnote-mcp.mcpb
```

The build is a single cross-platform `.mcpb` file (about 60 KB). Dependencies resolve at install time via the `uv` runtime bundled with Claude Desktop.

> The format was called DXT and used the `.dxt` extension until it was renamed upstream to MCPB (MCP Bundles). See [modelcontextprotocol/mcpb](https://github.com/modelcontextprotocol/mcpb).

#### Release

Publishing runs on a tag push via [`.github/workflows/release.yml`](https://github.com/gokmengokhan/endnote-mcp/blob/main/.github/workflows/release.yml), which uploads to PyPI and the MCP Registry using OIDC — no API tokens are stored in the repository.

The version lives in eight places, and the registry rejects a `server.json` that does not exactly match the published PyPI release. Bump all of them, then verify before tagging:

```bash
# pyproject.toml, server.json (x2), CITATION.cff, the README citation
# block, mcpb/manifest.json, mcpb/pyproject.toml and
# plugin/.claude-plugin/plugin.json
python scripts/check_version.py v1.4.12

git commit -am "Bump version to 1.4.12"
git tag v1.4.12 && git push origin main --tags
```

</details>

<sub>endnote-mcp is an unofficial, independent open-source project by [Gokhan Gokmen](https://orcid.org/0000-0001-8883-1770). It is not made, endorsed or sponsored by Clarivate, which owns EndNote, or by Anthropic, which makes Claude. EndNote is a registered trademark of Clarivate. Free to use, change and share under the [AGPL-3.0 licence](https://github.com/gokmengokhan/endnote-mcp/blob/main/LICENSE).</sub>

[^study]: Topaz, M., Zhang, Z., Roguin, N., Gupta, P., Li, Z., & Peltonen, L.-M. (2026). *Biomedical reference generation remains unreliable across 26 large language models* [Preprint]. arXiv. https://arxiv.org/abs/2609.14988
[^rules]: For example, The National Archives (UK). *Visitor regulations*. https://www.nationalarchives.gov.uk/visit/plan-your-visit/visitor-regulations/
[^adopt]: For example, Smithsonian Libraries and Archives. *Adopt-a-Book*. https://library.si.edu/donate/adopt-a-book
[^readonly]: [`server.py`, lines 704 to 721](https://github.com/gokmengokhan/endnote-mcp/blob/v1.6.2/src/endnote_mcp/server.py#L704-L721): `add_reference` is offered only when the settings file switches it on, and only on macOS.
[^number]: [`server.py`, lines 46 to 56](https://github.com/gokmengokhan/endnote-mcp/blob/v1.6.2/src/endnote_mcp/server.py#L46-L56): each record has a number, shown as `[n]`, and the other tools take it.
[^pages]: [`server.py`, lines 336 to 339](https://github.com/gokmengokhan/endnote-mcp/blob/v1.6.2/src/endnote_mcp/server.py#L336-L339). The limit is 30 unless you change it in the settings.
[^local]: The index is one file in your settings folder: [`config.py`, line 91](https://github.com/gokmengokhan/endnote-mcp/blob/v1.6.2/src/endnote_mcp/config.py#L91). The code holds no tracking or analytics. It goes online to install itself, to fetch or check the model for search by meaning ([`embeddings.py`, line 41](https://github.com/gokmengokhan/endnote-mcp/blob/v1.6.2/src/endnote_mcp/embeddings.py#L41)), and to fetch a PDF when you ask it to add a reference ([`writer.py`, line 448](https://github.com/gokmengokhan/endnote-mcp/blob/v1.6.2/src/endnote_mcp/writer.py#L448)).
[^printed]: [`SKILL.md`, line 15](https://github.com/gokmengokhan/endnote-mcp/blob/v1.6.2/plugin/skills/endnote-library/SKILL.md?plain=1#L15). If no number is printed on the page, Claude is told to write "PDF p. 2" and to say so.
[^empty]: [`server.py`, line 119](https://github.com/gokmengokhan/endnote-mcp/blob/v1.6.2/src/endnote_mcp/server.py#L119) returns the empty answer. [Lines 51 and 52](https://github.com/gokmengokhan/endnote-mcp/blob/v1.6.2/src/endnote_mcp/server.py#L51-L52) tell Claude to cite only what the tools return.
