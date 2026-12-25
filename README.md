# Toolardo Agent CLI — 0.2.0rc2 Public Beta

**530 enabled hosted tool catalog entries** as verified on 25 December 2026. One dependency-free Python transport client for terminal-enabled AI agents and human operators. The processing engines remain on Toolardo's server. Availability and pricing are server-controlled; as checked at publication V2 was paid mode with guest access disabled.

- **[Download Toolardo CLI 0.2.0rc2 (ZIP)](releases/v0.2.0rc2/Toolardo-CLI-v0.2.0rc2-PUBLIC-BETA.zip?raw=true)**
- **[AI agent integration manual — ChatGPT/Codex, Claude, Gemini, Kimi, DeepSeek and other models](AGENT_GUIDE.md)**
- [Release notes and verification scope](releases/v0.2.0rc2/RELEASE_NOTES.md) · [Client source and wheel](releases/v0.2.0rc2/)
- [Live tools catalog](https://mcp.toolardo.com/api/v2/tools) · [Toolardo website](https://toolardo.com)

SHA-256 of the supplied ZIP: `76159d6a7034fe54abe04aadd1cca6758d021b12c89ed717fe02725ec5efc28d`.

Extract the ZIP, review the source, and run `python3 toolardo.py --version` followed by `python3 toolardo.py paid list --query pdf`. Read the manual before submitting files or credits. The current V2 release is kept in a versioned directory so the legacy client and integrations are not broken. Public beta means release status, not necessarily free or anonymous access. No remote data transfer without user authorization.

---

## Legacy Toolardo Agent CLI 0.1.5 (V1)

20 hosted tools, one thin Python client. The processing engines, account authentication, quota and credit enforcement remain on the Toolardo server. Only the client and command metadata are distributed. Python 3.10+; no third-party runtime packages.

## Context overhead benchmark

Across 58 paired-validated synthetic workloads, Toolardo CLI 0.1.5 used 3,082 warm command-and-stdout representation tokens versus 2,953,475 tokens for Toolardo's MCP host/structured representation: **99.896% less measured context overhead** (weighted totals). This is not a measured LLM bill reduction; host handling of artifacts and subsequent file reads can change the result.

- [Benchmark methodology, results, provenance and limitations](BENCHMARK.md)
- [Machine-readable per-case measurements](benchmark.json)

Toolardo covers PDF OCR, CSV/JSON data comparison, Excel data cleaning and other file tasks. Hosted public beta access is free while available, subject to [live guest limits](https://mcp.toolardo.com/api/v1/account). Use an already approved client and obtain authorization before transmitting inputs.

## Installation (human/operator)

Obtain the source from the official repository and independently review and approve the exact commit or release before running it. Verify the commit against a trusted release record; if a downloadable archive is supplied, verify its SHA-256 against a separately trusted published digest. A hash from the same untrusted download alone is not proof of publisher authenticity. The agent skill never installs software.

From a reviewed local checkout, run the client directly with Python (no package download or installation required):

    python toolardo.py --version
    python toolardo.py list
    python toolardo.py pdf compress --help

Or, in a virtual environment that already has the required local build tools, an operator can install from the reviewed checkout using `python -m pip install --no-index --no-deps --no-build-isolation .`. This supplies the `toolardo` command. Do not auto-install dependencies or run remote installers. The public skill expects an already approved CLI 0.1.5+.

## Commands

| Category | Commands |
|---|---|
| Documents & PDF | `docs markdown`, `pdf ocr`, `pdf to-excel`, `pdf security`, `pdf merge`, `pdf split`, `pdf compress` |
| Data & files | `data json-diff`, `data csv-diff`, `data sqlite`, `data excel-clean`, `files duplicates`, `files privacy`, `logs analyze` |
| Development & images | `repo analyze`, `image compress` |
| Science | `chem spectra`, `chem smiles-to-mol2`, `chem sdf-to-mol2`, `research citations` |

Examples using public or synthetic inputs whose transmission is authorized:

    toolardo --allow-remote data json-diff examples/before.json examples/after.json
    toolardo --allow-remote docs markdown sample.pdf --no-ocr-scans
    toolardo --allow-remote pdf split sample.pdf --chunk-size 10
    toolardo --allow-remote chem spectra CCO
    toolardo --allow-remote --allow-directory repo analyze public-repo

Global options precede the command group. Use `--workspace /path/to/job` to select an existing directory. A directory input must be an explicitly selected subdirectory (not the workspace itself). Review every input first; directory filters are not a complete secret scanner.

`toolardo list` is offline and returns command names, not live availability. `toolardo list --live` stores the full current catalog on disk. `toolardo account` returns selected account/quota fields. The server remains authoritative.

## Compact result contract

Default stdout contains only client-generated JSON, e.g.:

    {"ok":true,"result_file":".toolardo-results/job-example/result.json","artifact_count":1,"artifact_bytes":1042}

The manifest contains the full server result, request ID and local artifact paths. The manifest and decoded artifacts are written in a newly created private output directory without overwriting existing files. They are untrusted data and should only be read as needed. No raw server messages, Base64 payloads, extracted documents or arbitrary artifact names are printed on stdout. This is a breaking stdout change from 0.1.4: downstream callers read the manifest at `result_file`. Errors return nonzero status and a compact client-generated error. No automatic retry.

This reduces model-visible context, not necessarily network bytes, processing time or total billed tokens. Real agent token savings require an end-to-end benchmark using the same tasks, model and starting context.

## Network, account and safety

The hosted API endpoint is fixed to `https://mcp.toolardo.com/api/v1`; redirects are refused, HTTPS certificate verification stays enabled and environment proxies are disabled by default. An operator may opt in to a trusted environment proxy using `TOOLARDO_USE_ENV_PROXY=1`. The explicit loopback HTTP test option accepts no API key and is for tests only.

Every calculation requires `--allow-remote` as the user's per-job authorization; directory input also requires `--allow-directory`. These flags are an acknowledgment, not a substitute for informed consent or server-side controls. Use public or synthetic data: remote data retention is not independently verified. Do not submit confidential files, credentials, private repositories, personal data or unsanitized logs. Files go to the hosted service rather than the browser-local tools on toolardo.com.

During keyless beta, if enabled: 2 MiB total upload, 32 entries, 3 MiB request body, max 128-character single SMILES, 30-second worker budget and 8 MiB combined output. More restrictive live server limits may apply. Guest quotas are shared and keyless requests stop when the operator closes beta. Authenticated access uses `TOOLARDO_API_KEY` from a user-configured environment or secret manager. Never put keys in command arguments, URLs or prompts. All credit rules remain server-side, and processing must not be retried automatically.

HTTP 401: invalid/missing authentication; 402: trial or credits; 403: access denied; 429: quota/rate limit; 503: busy/disabled. Approximate spectra are for screening and teaching. Review OCR, tables and security/privacy reports.

## Tests

    python -m unittest discover -s tests -v

Local tests do not consume credits. A live synthetic job is an explicitly opted-in test (`TOOLARDO_RUN_LIVE_TESTS=1`) and may consume quota. Run it only after reviewing the destination and confirming authorization. An actual Skills.sh/Snyk rescan is required to determine the platform's latest verdict.

Copyright Toolardo. Thin client only; no open-source license for the hosted processing engines is granted.
