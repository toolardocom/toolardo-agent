# Toolardo Agent — Local AutoBridge

Toolardo Local AutoBridge is a Linux CLI for AI agents and people who want to use Toolardo's actual public web tools, with processing performed by a browser on their own machine. Instead of maintaining a second set of tool engines, the agent controls the real Toolardo web UI.

## Release v0.2.0a1 (transition preview)

Download the official Linux x86_64 archive from [GitHub Releases](https://github.com/toolardocom/toolardo-agent/releases/tag/v0.2.0a1):

`Toolardo-Local-AutoBridge-v0.2.0a1-linux-x86_64.zip`

ZIP SHA-256: `b154b952d0378eb030eda294ef19e96107b6f3aec3333478659b091730a8e572`

Requirements: Linux x86_64, compatible glibc, installed Chrome or Chromium, HTTPS connection to Toolardo.com and mcp.toolardo.com. The binary was verified on Debian 13/glibc 2.41; older distros (including some WSL installations) are not certified. The browser is not bundled. Windows and macOS packages are not currently offered. Python installation is not required for the provided executable. The executable is not code-signed.

Review the release and verify its checksum before running it. Extract the archive to a directory you trust, then:

```bash
sha256sum Toolardo-Local-AutoBridge-v0.2.0a1-linux-x86_64.zip
unzip Toolardo-Local-AutoBridge-v0.2.0a1-linux-x86_64.zip -d toolardo-local
cd toolardo-local
sha256sum -c SHA256SUMS
chmod +x toolardo-local
./toolardo-local catalog --query sqlite
./toolardo-local meter-tools
./toolardo-local account
./toolardo-local inspect sqlite-database-studio --workspace "$PWD"
```

The archive includes synthetic example files and workflows. To run the bundled sample:

```bash
./toolardo-local run sqlite-database-studio --workspace "$PWD" --allow-file fixture.sql --workflow "$PWD/sqlite-workflow.json" --max-credits 0
```

A nonstandard browser location can be supplied with `--browser-path /path/to/chrome`. For agent integration, see [SKILL.md](SKILL.md). Inspect tool controls before creating a workflow; use `session` for interactive JSONL tool control. Return verified local artifact paths.

## How it works

- Public browser-tool metadata is discovered from Toolardo.com's live registry. The VPS refreshes eligibility every five minutes.
- The installed client controls the genuine web UI; it does not ship independent processing algorithms.
- The official hosted authorization API receives only five metadata fields: canonical tool name, random request ID, whether files are involved, maximum authorized credits, and client version. Selected documents, paths, queries, arguments and output files are not sent to that API.
- A session is counted when authorized; processing success is verified locally. The VPS cannot independently prove local execution success. Paid local authorization is disabled during this pilot; access and quotas remain subject to live account policy.
- The web browser must access required web assets. Confidential tasks can explicitly use `--offline-after-input` and approved asset preloading, failing closed on missing resources. Local execution is not an unconditional promise that all web scripts or third-party resources are offline.
- Newly published public browser tools are automatically discovered; individual controls and workflows must still be inspected. Non-browser tools, hidden/pro tools and unsupported UI actions are outside this preview.

## Validation and scope

On 26 December 2026, the live local authorization API listed 602 eligible browser tools. The packaged Linux binary passed live discovery and SQL Studio control inspection. Separate source-CLI integration tests exercised live SQL Studio and digital PDF to Excel using synthetic fixtures. SQL import, update, query and SQLite/SQL export content were independently verified. PDF to Excel preserved leading zeros, date strings and European numeric formats in the sample. Two sessions consumed two shared quota units and zero credits. The older hosted API listed 530 tools. These are specific test results, not certification of all 602 tools or scanned-PDF/OCR performance.

## Migration from older CLI and remote MCP

The old hosted engine is being deprecated. During the transition existing hosted requests remain available, subject to the existing policy. The planned retirement timestamp will be communicated through old service responses where supported. An existing installation does not automatically become local: it needs a one-time deliberate installation of this release and updated agent instructions. The new CLI requires a local execution environment with a browser. Remote-only MCP clients that cannot run a local browser do not currently have a drop-in replacement; do not promise that they do.

Public links: [Toolardo.com](https://toolardo.com) · [Official releases](https://github.com/toolardocom/toolardo-agent/releases)
