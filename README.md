# Toolardo Agent — Local AutoBridge

Use Toolardo's actual public browser tools locally. AutoBridge controls the genuine web UI rather than shipping a second set of processing engines.

## Signed release v0.2.0a2 — Full and Lite

- [Full v0.2.0a2](https://github.com/toolardocom/toolardo-agent/releases/tag/v0.2.0a2): the unchanged AutoBridge binary plus verified Chromium Headless Shell 156.0.8078.159, 202 MB, no separate browser install.
- [Lite v0.2.0a1](https://github.com/toolardocom/toolardo-agent/releases/tag/v0.2.0a1): smaller package for an already working compatible Chrome/Chromium.
- [Universal Skill](skills/toolardo-agent/SKILL.md) [v0.2.3](https://github.com/toolardocom/toolardo-agent/releases/tag/v0.2.0a3) includes Atom-based version checks, a pinned publisher key, safe local runtime installation, browser discovery, and signed self-update staging.

Full was tested on Linux x86_64 / Debian 13 / glibc 2.41. Compatible OS libraries, sandbox permissions and live HTTPS are still necessary. No Windows or macOS binaries are offered; cross-distribution compatibility is not certified.

### Install via a supported agent skill manager

Install the complete Skill ZIP from the signed Skill patch release (not just SKILL.md). Then, from the Skill folder:

```bash
python3 scripts/bootstrap.py check
python3 scripts/bootstrap.py install --download
python3 scripts/bootstrap.py doctor --probe-browser
```

A working system browser and the trusted Lite seed can instead use `install --flavor lite --download`. Downloads and executable installs require operator approval. Verify the publisher public key fingerprint independently (SHA-256 of DER):

`56782c97de3e30f8a70d9fd03f093687ab586b96882f1a186fdb890290ee30c5`

The Skill compares its own version and runtime versions to signed release manifests. A new verified Skill is staged for the platform's supported skill-update mechanism; not every platform permits an installed Skill to replace itself.

### Manual Full package usage

```bash
unzip Toolardo-Local-AutoBridge-Full-v0.2.0a2-linux-x86_64.zip -d toolardo-full
cd toolardo-full
sha256sum -c SHA256SUMS
./toolardo-local catalog --query "PDF to Excel"
./toolardo-local inspect pdf-to-excel --workspace "$PWD/samples" --browser-path "$PWD/browser/toolardo-chromium"
```

The bundled headless browser supports the operator's existing proxy and configured trust store without disabling TLS or sandbox protections. A real digital PDF-to-Excel test generated an XLSX, independently verified for leading-zero product codes and European numeric formats at zero credits. This is not an all-tool or scanned-OCR certification. See the release notes for specific scope.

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
