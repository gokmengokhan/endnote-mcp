# Privacy

endnote-mcp runs on your own computer. It has no accounts, collects no usage data, and sends nothing to its author.

**What it keeps.** A search index (one SQLite file) with your references, the text of your PDFs and, if you use semantic search, embeddings. A small settings file records where your EndNote export and PDFs are. Both stay in the endnote-mcp settings folder: `~/Library/Application Support/endnote-mcp` on macOS, `%APPDATA%/endnote-mcp` on Windows and `~/.config/endnote-mcp` on Linux. Delete that folder to remove them.

**What it changes.** Nothing in your EndNote library, unless you switch on the optional tool that adds references (macOS only, off by default).

**What your AI app sees.** When Claude or another AI app uses a tool, the result (reference details, search snippets, pages of a PDF) becomes part of your conversation. It then goes to the company that runs the AI, under that company's privacy terms, like anything you type there. Keep this in mind for confidential documents, and check what your publishers' licences allow.

**When it goes online.** Apart from installing itself, only in two cases:

- **Semantic search (optional)** downloads its language model from huggingface.co, and may contact that site again when it loads the model. Your references and PDFs are not sent.
- **Adding references (optional, off by default)** downloads a PDF from the web address it is given.

Questions: [open an issue](https://github.com/gokmengokhan/endnote-mcp/issues).
