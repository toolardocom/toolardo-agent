# Hosted browser pilot (v0.3.0a1 candidate)

**Experimental; not active until the operator deploys and health checks pass.** The hosted mode drives the actual public Toolardo website using sandboxed Chromium on Toolardo's server. It is not the older hosted conversion engine. It does **not** require a local Chromium installation, a Linux native CLI binary, glibc 2.41, or a Playwright installation on the client. Python 3.8+ and outbound HTTPS are required.

Always make a deliberate mode choice:
- Local AutoBridge: selected files stay in the operator's local working environment. Its signed runtime and browser checks remain unchanged.
- Hosted Browser: explicitly consent to sending only selected files and inputs to `https://mcp.toolardo.com` for remote execution. Do not silently fall back. Do not claim local-device privacy or automatic tool correctness.

First, from the installed skill directory:

```sh
python3 scripts/bootstrap.py check
python3 scripts/hosted.py health
python3 scripts/hosted.py catalog
```

If the health endpoint is not live or does not have a ready slot, report that rather than installing a local browser or using the legacy engine. Confirm the exact slug via catalog. Public browser tools are discovered using the site's canonical catalog and existing server policy, refreshed periodically; no per-tool duplicate engine. Pro/server tools and disabled/held tools are not enabled by this pilot.

After explicit user consent, use a workspace and declare only the selected files:

```sh
python3 scripts/hosted.py session pdf-to-excel --workspace "$JOB" --allow-file selected.pdf --consent-hosted
```

Send JSONL UI steps through stdin and consume compact JSONL responses. Start with snapshot; selectors and refs belong to the current session. Use ordinary UI steps and inspect the actual result. To close explicitly, send `{"op":"close"}`. For known reviewed workflows use `run --workflow "$JOB/workflow.json"` with the same flags. Inspect-only sessions also use an authorization; use a single interactive session when practical. Local artifact bytes are integrity-checked and written to the workspace, not expanded as base64 in model output.

The free pilot shares the existing account and daily quota ledger: zero credits and one authorization per accepted session. It does not enable charged hosted mode. A capacity refusal consumes no quota. HTTP 503 with Retry-After means slots are occupied or preparing; tell the user to try again after the indicated interval rather than polling aggressively. Default two isolated sessions, one per identity; idle timeout five minutes, session maximum fifteen minutes. Active operations have bounded per-step waits. The server may preopen a blank, public frequently used page; never a previous user's context. Other tools load their actual page on demand. Uploaded files are temporarily staged in a private RAM-backed workspace and deleted on close/expiry; this is remote processing, not cryptographic erasure. Do not promise that an external dependency cannot fail or disclose sensitive data. Confidential workflows should prefer local strict mode; hosted strict mode may fail on lazy assets.

Local integration tests validated synthetic PDF-to-Excel cells, capacity refusal without quota use, session isolation and cleanup. Live VPS health, end-to-end latency, and all-tool coverage must be verified separately before any production claim. The signed local runtime stays available. This candidate needs a signed skill release after operator review; no unsigned automatic update.
