# Toolardo Agent — Local AutoBridge and Hosted Browser

Use Toolardo's actual public tools from compatible AI agents without maintaining a second set of processing engines. Choose explicitly between processing within the client environment and remote processing on Toolardo's infrastructure.

## Hosted Browser pilot — release v0.3.2a3 (live)

- 635 public tools discovered in the 27 December 2026 live catalog; not an all-tool correctness certification.
- The existing Toolardo website executes in a sandboxed warm browser pool on the VPS. The client needs Python 3.8+ and HTTPS, not local Chromium, Playwright or a native Linux binary.
- Free pilot: zero credits, one quota authorization per admitted session. Two isolated simultaneous slots, five-minute idle timeout, fifteen-minute maximum session. Capacity refusal returns HTTP 503 and `Retry-After` without quota debit.
- Per-session anonymous credentials keep subsequent requests associated with the same isolated session across changing egress connections. Account credentials are supported separately.
- **Remote mode requires explicit consent** to sending selected inputs. For confidential workflows, prefer supported local processing. See the [Privacy Policy](https://toolardocom.github.io/open-source-tool-catalog/privacy-policy.html) and [Hosted Browser instructions](skills/toolardo-agent/references/hosted-pilot.md).

Install the complete verified Skill v0.2.6 using your platform's supported skill manager from [official releases](https://github.com/toolardocom/toolardo-agent/releases). The v0.3.2a2 distribution update represents the public key in the `public_key_pem` field of `assets/update-public.json` (identical PEM bytes and publisher fingerprint), giving the asset an unambiguous JSON MIME type. The v0.3.2a3 update adds a reviewed PDF-to-Excel preset; no temporary executable script is required for this workflow. Never modify a signed archive after verification. From its directory, check readiness:

```bash
python3 scripts/bootstrap.py check
python3 scripts/hosted.py health
python3 scripts/hosted.py catalog
```

Use `hosted.py session` or `hosted.py run` for explicitly approved inputs. For a PDF selected and explicitly approved for VPS processing, run the installed signed client directly: `python3 scripts/hosted.py run pdf-to-excel --workspace "$JOB" --allow-file selected.pdf --consent-hosted --preset pdf-to-excel`. Platform safety approvals still apply. No browser installation or native CLI probe is required for hosted mode. The agent must inspect actual controls, verify the result and explicitly close the session. See the hosted reference for a complete workflow.

### Measured pilot results

Live HTTPS QA verified two simultaneous synthetic PDF→Excel conversions, quota enforcement, capacity refusal, session isolation, idle expiry and subsequent slot reuse. In an independent v0.3.2 real Turkish invoice test on 27 December 2026, Gemini reported a **0.536 s** prewarmed session open, **2.344 s** first conversion and **1.486 s** second conversion including upload and download; the two XLSX files were byte-identical and selected fields matched, with zero credits. These are measured examples, not service-level or all-tool guarantees.

## Local AutoBridge (optional)

Use Toolardo's actual public browser tools in the client environment. The local mode does not upload selected files to the authorization endpoint; network-dependent operations are separate.

## Signed release v0.2.0a2 — Full and Lite

- [Full v0.2.0a2](https://github.com/toolardocom/toolardo-agent/releases/tag/v0.2.0a2): the unchanged AutoBridge binary plus verified Chromium Headless Shell 156.0.8078.159, 202 MB, no separate browser install.
- [Lite v0.2.0a1](https://github.com/toolardocom/toolardo-agent/releases/tag/v0.2.0a1): smaller package for an already working compatible Chrome/Chromium.
- [Universal Skill](skills/toolardo-agent/SKILL.md) [v0.2.6](https://github.com/toolardocom/toolardo-agent/releases/tag/v0.3.2a3) includes Atom-based version checks, a pinned publisher key, safe local runtime installation, browser discovery, and signed self-update staging.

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

Legacy hosted CLI/MCP engines are distinct from the new Hosted Browser pilot and remain subject to their existing policy. The Hosted Browser client is Python-based and is not itself a drop-in MCP endpoint; an agent must support the client workflow or a compatible integration. The local native CLI requires a working client-side browser. Choose the mode explicitly; do not silently substitute one for another.

Public links: [Toolardo.com](https://toolardo.com) · [Official releases](https://github.com/toolardocom/toolardo-agent/releases)
