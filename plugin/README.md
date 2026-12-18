# endnote-mcp

<sub>Unofficial and independent: not made, endorsed or sponsored by Clarivate, which owns EndNote.</sub>

Let Claude search, read and cite your own EndNote library. This plugin has two parts:

- **The endnote-mcp server**, which runs on your computer and gives Claude tools to search your references and PDFs, read pages, and format citations, bibliographies and BibTeX.
- **A skill** that teaches Claude to use them carefully: cite only records you have, quote word for word, take page numbers from the printed page, and check a draft's references one by one.

Ask things like:

- *"What does my library say about grounded theory? Give page numbers."*
- *"Check every citation in this draft against my library."*
- *"Draft this paragraph with EndNote citations for Word."* EndNote turns these into live citations in your document.

## Set up first

The plugin does not install the server for you. You need EndNote 20 or later and [uv](https://docs.astral.sh/uv/getting-started/installation/), and you do this once:

1. In a terminal, run `uv tool install endnote-mcp`.
2. In EndNote, choose File > Export, pick the XML format, and save the file.
3. In a terminal, run `endnote-mcp setup`. It finds the export and your PDFs, then builds the search index.
4. Restart Claude.

To install the plugin from this repository rather than from the Claude directory, run this in Claude Code:

```
/plugin install endnote-mcp --marketplace gokmengokhan/endnote-mcp
```

On Claude Code before 2.1.275, run `/plugin marketplace add gokmengokhan/endnote-mcp`, then `/plugin install endnote-mcp@endnote-mcp`.

The plugin works in Claude Code, and in Cowork when the session runs on your computer. For ordinary chats in the Claude desktop app, use the [Claude Desktop bundle](https://github.com/gokmengokhan/endnote-mcp#register-how-to-install).

## What it runs and sends

The plugin starts one program, `endnote-mcp serve`, which reads the index on your computer. Results Claude looks up become part of your conversation. The server goes online only to download the model for optional semantic search (from huggingface.co), or a PDF you ask it to attach to a new reference. It collects no usage data. See the [privacy page](https://github.com/gokmengokhan/endnote-mcp/blob/main/PRIVACY.md).

By default it only reads your library. Adding references to EndNote is a separate, macOS-only feature that stays off until you enable it in the settings file.

## About

Free and open source (AGPL-3.0), by Gokhan Gokmen. Full guide: [github.com/gokmengokhan/endnote-mcp](https://github.com/gokmengokhan/endnote-mcp). It is an unofficial, independent project, not made, endorsed or sponsored by Clarivate, which owns EndNote, or by Anthropic, which makes Claude. EndNote is a registered trademark of Clarivate.
