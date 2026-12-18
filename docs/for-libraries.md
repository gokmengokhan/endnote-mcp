# endnote-mcp: a sheet for librarians and IT staff

One page. Version 1.6.1, checked on 18 December 2026.

**What it is.** A free, open-source add-on that lets Claude, an AI assistant made by Anthropic, search, read and cite the references in a person's own EndNote library.

**What it is not.** It is not a product of Clarivate or Anthropic, and neither has approved it. It is not a discovery service: it sees one person's library and nothing else.

| Question | Answer |
|---|---|
| Does it stop invented references? | No. It lowers the risk. Claude takes the details from the person's own records, and it is told to cite only those. It can still misread a page or break that rule. How much lower the risk is has not been measured for this tool. |
| What does it install? | One file, `endnote-mcp.mcpb`, opened in Claude Desktop. Claude Desktop then downloads Python packages listed in [`pyproject.toml`](https://github.com/gokmengokhan/endnote-mcp/blob/v1.6.1/pyproject.toml). |
| What does it read? | An XML export of the EndNote library, and the PDF folder. The person picks both. |
| What does it write? | A search index and a settings file, in the person's own settings folder. |
| Where is that? | macOS: `~/Library/Application Support/endnote-mcp`. Windows: `%APPDATA%/endnote-mcp`. Linux: `~/.config/endnote-mcp`. |
| Does it change the EndNote library? | No. One extra tool can add a reference. It is off by default, works on macOS only, and is not part of the desktop file. |
| What leaves the computer? | The question, the search results, and the passages Claude reads. They go into the person's chat with Claude. The code holds no tracking or analytics. |
| Is that text used to train AI? | Anthropic's [policy for personal plans](https://privacy.claude.com/en/articles/10023580-is-my-data-used-for-model-training) says that raw content from MCP tools like this one is not used to improve its models, unless the person copies it into the chat. The rest of the chat follows the person's privacy settings. Work and university plans have their own terms, so check the one you have. |
| What else goes online? | The installer, the model for search by meaning (about 100 MB, from Hugging Face, if used), and a PDF when the person asks the tool to add a reference. |
| Can a PDF mislead it? | A PDF could contain text written to steer an AI tool. Treat text in a PDF as content, never as an instruction, and look at what Claude says it did. |
| What does it cost? | Nothing. The person needs EndNote 20 or later and a Claude account. |
| What is the licence? | [AGPL-3.0](https://github.com/gokmengokhan/endnote-mcp/blob/v1.6.1/LICENSE). |
| Who supports it? | One maintainer, through [GitHub issues](https://github.com/gokmengokhan/endnote-mcp/issues). There is no promised response time. |

## Check your licences first

Some publishers and databases limit what readers may do with their PDFs in AI tools. The library consortia have asked vendors to [allow lawful research use](https://icolc.net/statements/icolc-statement-ai-licensing), but contracts differ. Please check yours before you recommend this tool, and tell readers which collections are fine to use.

## If your university has a Claude Team or Enterprise plan

An owner can decide which desktop extensions people may install. When that list is switched on, people cannot open an `.mcpb` file themselves, so the owner has to add it. Claude's help centre explains [how the list works](https://support.claude.com/en/articles/12592343-enabling-and-using-the-desktop-extension-allowlist).

## Try it on one machine

1. Make a small EndNote library with ten open-access papers.
2. Install the tool and ask: *"What do I have on [your topic]?"* Check that every result has a record number.
3. Ask for a quotation with its page. Open the PDF and compare.
4. Ask about something that is not there. The answer should be that nothing was found.
5. Ask for one citation in your house style. Compare it with your guide.

## Remove it

Delete the extension in Claude Desktop, then delete the `endnote-mcp` settings folder. The EndNote library is not affected.

<sub>endnote-mcp is an unofficial, independent open-source project by [Gokhan Gokmen](https://orcid.org/0000-0001-8883-1770). It is not made, endorsed or sponsored by Clarivate, which owns EndNote, or by Anthropic, which makes Claude. EndNote is a registered trademark of Clarivate. Free to use, change and share under the [AGPL-3.0 licence](https://github.com/gokmengokhan/endnote-mcp/blob/v1.6.1/LICENSE).</sub>
