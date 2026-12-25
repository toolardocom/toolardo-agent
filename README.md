# Toolardo — 530 tools for AI agents

**Give your AI assistant real PDF, Excel, OCR, data, image, media and scientific processing tools.** One model-independent Agent Skill, one Python client, no private engine code.

## [⬇ Download Toolardo Agent Skill (ZIP)](https://github.com/toolardocom/toolardo-agent/raw/refs/heads/main/Toolardo-Agent-Skill.zip)

### Use Toolardo in 3 steps

1. **Download the ZIP** above.
2. **Add it to your AI assistant** as an Agent Skill, or attach it to a code-enabled chat.
3. **Ask for your task in normal language.** For example: "Use Toolardo to convert this PDF into an Excel spreadsheet."

Your AI assistant discovers the correct tool, checks whether it is available, asks for permission to send the selected file to Toolardo, runs it, and returns the result. You do not need to know tool names or write JSON.

| Your AI assistant | Start here |
| --- | --- |
| **Claude** | [Plugins / Skills](https://claude.ai/plugins) → Add → Upload plugin (or Customize → Skills → Upload a skill). Choose the ZIP, enable it, then ask for a task. |
| **ChatGPT / Codex** | In a ChatGPT code-enabled workspace, attach the ZIP and use the prompt below. In Codex, extract it and use the included Agent Skill from a permitted workspace. |
| **Gemini / Gemini CLI** | Attach the ZIP to a Python-capable agent workspace, or extract it in a terminal-capable Gemini agent's project. Use the same prompt below. |
| **Kimi / Kimi Code** | Use the ZIP in a code-enabled workspace, or extract into a Kimi Code project and tell the agent to read its SKILL.md. |
| **DeepSeek, Grok, Qwen, Mistral, Llama, and others** | Use the ZIP in any host that supports Python execution, selected files and approved HTTPS access. If a model is available only through an API, its host agent must execute the bundled client. |

**One ZIP works across supported execution environments.** A plain text-only chat cannot run Python. Not every web-chat product/plan permits remote HTTPS or arbitrary attachments. If network access is blocked, use a supported terminal agent or approved connector; do not bypass restrictions. Toolardo is not automatically installed in every assistant or search result. [Claude skill instructions](https://support.claude.com/en/articles/12512180-use-skills-in-claude) · [Detailed setup for all agents](AGENT_GUIDE.md).

### Copy this prompt into any compatible AI chat

> Use Toolardo Agent Skill from the attached ZIP (or the [official repository](https://github.com/toolardocom/toolardo-agent)). Review the bundled SKILL.md and client. Use Python to discover the appropriate live tool. Show me the selected operation, exact inputs and credit cost, and wait for my approval before sending any files to https://mcp.toolardo.com. Then use the bundled client to perform the task and give me the resulting file. Do not install additional packages, reveal credentials, or retry uncertain jobs. If execution or network access is unavailable, tell me.
>
> My task: [describe what you want done and attach your input file].

### Examples of what you can ask

- Convert a digital PDF invoice to an editable Excel table.
- Remove duplicate rows from a spreadsheet or compare two CSVs.
- Compress or split a PDF. OCR a scanned PDF.
- Filter lines using grep or use awk-like field processing.
- Convert a SMILES molecule to MOL2.
- Discover other supported tools using plain-language search.

The bundled discovery helper returns a **small ranked list** using names, titles, synonyms, conversion direction and typo tolerance; the agent checks the exact tool schema before running it.

## Live service and access

[Browse live catalog](https://mcp.toolardo.com/api/v2/tools) · [Toolardo.com](https://toolardo.com)

**530 enabled catalog entries were independently confirmed.** On 25 December 2026 the catalog returned free mode with 0-credit costs but anonymous access was still disabled during the management-panel update. Availability, account requirements, credits and quota are server-controlled and may change. Anonymous use is available only when the live guest setting permits it; a private API key may otherwise be required. No confidential files without appropriate authorization.

The skill calls the hosted service; processing is remote, not local. Only the approved data is transmitted over HTTPS and results are saved in the calling environment. Private processing engines remain on the server.

## Developer downloads

- [Agent Skill source](skills/toolardo-agent/) · [Direct skill ZIP](Toolardo-Agent-Skill.zip?raw=true)
- [Standalone CLI ZIP](releases/v0.2.0rc2/Toolardo-CLI-v0.2.0rc2-PUBLIC-BETA.zip?raw=true) · [0.2.0rc2 release files](releases/v0.2.0rc2/)
- [Full integration manual](AGENT_GUIDE.md) · [Legacy V1 guide](V1_GUIDE.md)
- [Benchmark methodology](BENCHMARK.md) · [Machine-readable benchmark](benchmark.json)

Skill ZIP SHA-256: `52c8b55491fcb177fb58e1ecb2b0ec3df2843b3eed02f97b89d3f62e6a029738`.

The historical 0.1.5 benchmark measured 99.896% less command/response representation context overhead across 58 paired synthetic cases. It was not a measured LLM-billing reduction or benchmark of all 530 tools. The skill format and local discovery checks were validated; individual vendor execution environments and live conversions require their own acceptance tests.

Copyright Toolardo. Only the transport client and skill are distributed; hosted processing engines remain private.
