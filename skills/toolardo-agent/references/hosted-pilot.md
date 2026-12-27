# Hosted Browser pilot (client v0.3.2a3; skill v0.2.6 / release v0.3.2a3)

**Deployed, free, capacity-limited experimental pilot; check live health before each use.** The hosted mode drives the actual public Toolardo website using sandboxed Chromium on Toolardo's server. It is not the older hosted conversion engine. It does **not** require a local Chromium installation, a Linux native CLI binary, glibc 2.41, or a Playwright installation on the client. Python 3.8+ and outbound HTTPS are required.

Always make a deliberate mode choice:
- Local AutoBridge: selected files stay in the operator's local working environment. Its signed runtime and browser checks remain unchanged.
- Hosted Browser: explicitly consent to sending only selected files and inputs to `https://mcp.toolardo.com` for remote execution. Do not silently fall back. Do not claim local-device privacy or automatic tool correctness.

Install the complete signed Skill archive through the platform's supported skill manager. Skill v0.2.6 stores the same PEM-format publisher public key in the `public_key_pem` field of `assets/update-public.json`, a standard JSON data asset; no trust key rotation or runtime change. Do not edit a verified archive. For hosted-only use, do not run the local runtime installation commands. First, from the installed skill directory:

```sh
python3 scripts/bootstrap.py check
python3 scripts/hosted.py health
python3 scripts/hosted.py catalog
```

If the health endpoint is not live or does not have a ready slot, report that rather than installing a local browser or using the legacy engine. Confirm the exact slug via catalog. For an anonymous session, require health to advertise `guest_session_auth: token-v1` before sending inputs. The updated client negotiates a session-only credential; older pilot revisions do not support it. Public browser tools and reviewed server and network tools are discovered using the site's canonical catalog and existing server policy, refreshed periodically. This is not an arbitrary internet proxy or a duplicate processing engine. Pro/external tools and operator-disabled tools are not enabled. The 635-tool target means 610 browser tools, 24 server tools and one network tool from the 27 December catalog, not a promise of live eligibility or complete correctness.

Server/network tools use the actual web forms and required reviewed data sources. They require remote/network processing and cannot run in strict offline-after-input mode. What Is My IP observes the VPS/egress IP, not the end user's IP. For AES, HMAC, JWT, password/secret generation and connection-string parsing, prefer local processing; only with separate explicit consent use `--consent-sensitive-hosted`. Do not send real secrets to the hosted pilot by default. No arbitrary external URLs, arbitrary scripts, or private network targets.

After explicit user consent, use a workspace and declare only the selected files:

```sh
python3 scripts/hosted.py session pdf-to-excel --workspace "$JOB" --allow-file selected.pdf --consent-hosted
```

For a straightforward PDF to Excel conversion, prefer the signed client's built-in reviewed preset, which uses the actual web interface. No generated executable script or workflow file is necessary. After the required readiness checks and explicit consent to send the listed PDFs to Toolardo's VPS, call the installed client directly:

```sh
python3 scripts/hosted.py run pdf-to-excel --workspace "$JOB" --allow-file selected.pdf --consent-hosted --preset pdf-to-excel
```

Repeat `--allow-file` for each explicitly selected PDF if needed; the web tool may return a ZIP for batch conversion. The preset uses the verified PDF file input and conversion button with the page's default settings, integrity-checks the returned artifact, and closes the session in the existing client cleanup path. If custom settings or different controls are needed, use a reviewed JSON workflow or one interactive session. Do not create temporary executable Python or shell wrappers for individual steps. Do not bypass, suppress, or repeatedly retry a platform safety decision; a provider may still require separate approval even for the direct preset. Stop and report an unexpected control or denied action. Verify workbook content after download.

Send JSONL UI steps through stdin and consume compact JSONL responses. Start with snapshot; selectors and refs belong to the current session. Anonymous sessions now use a 256-bit per-session credential after creation rather than requiring the same egress IP for every step. The client stores it only in process memory and does not print it. It is scoped to step/close on the selected session, cannot authorize new sessions, and expires with that session. Do not copy, disclose, or embed session credentials in URLs, prompts, logs or workflow files. Authenticated accounts retain their existing key-based isolation and quota. Do not silently fall back to older IP-bound guest behavior. Use ordinary UI steps and inspect the actual result. To close explicitly, send `{"op":"close"}`. For known reviewed workflows use `run --workflow "$JOB/workflow.json"` with the same flags. Inspect-only sessions also use an authorization; use a single interactive session when practical. Local artifact bytes are integrity-checked and written to the workspace, not expanded as base64 in model output.

The free pilot shares the existing account and daily quota ledger: zero credits and one authorization per accepted session. It does not enable charged hosted mode. A capacity refusal consumes no quota. HTTP 503 with Retry-After means slots are occupied or preparing; tell the user to try again after the indicated interval rather than polling aggressively. Default two isolated sessions, one per identity; idle timeout five minutes, session maximum fifteen minutes. Active operations have bounded per-step waits. The server may preopen a blank, public frequently used page; never a previous user's context. Other tools load their actual page on demand. Uploaded files are temporarily staged in a private RAM-backed workspace and deleted on close/expiry; this is remote processing, not cryptographic erasure. Do not promise that an external dependency cannot fail or disclose sensitive data. Confidential workflows should prefer local strict mode; hosted strict mode may fail on lazy assets.

Live HTTPS QA verified parallel synthetic PDF-to-XLSX conversions (9/9 cells per sheet), capacity refusal with no quota debit, isolation, idle expiration and slot reuse on v0.3.1. The v0.3.2 session-authentication regression verified simulated changing egress identities, credential scope and cleanup. On 27 December, an independent Gemini test reported 0.536 s for prewarmed session open and 2.344 s / 1.486 s for two real invoice conversions including upload and download, with byte-identical workbooks, zero credits and a clean close. Dot also reported successful real PDF conversion on v0.3.1. These are specific measurements, not guarantees of speed or correctness for all 635 tools. Expansion QA covered selected server, network and browser UI routes. The local runtime remains available; verify signatures before any automatic update. For data handling and retention, see the [Toolardo Privacy Policy](https://toolardocom.github.io/open-source-tool-catalog/privacy-policy.html).
