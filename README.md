# Toolardo Agent CLI

**20 hosted tools. One command. No SDK, API key or signup needed during the public beta.**

Toolardo is a remote command-line toolbox for AI agents and developers: process PDFs, documents, spreadsheets, datasets, images and molecular structures without installing separate processing engines. The lightweight client runs on Python 3.10+ (standard library only). It sends explicitly selected inputs over HTTPS, saves output files locally, and prints JSON summaries with artifact paths. The model does not need to put file contents or Base64 blobs into its prompt. Actual token savings depend on the agent and its alternatives; simple jobs may be cheaper locally.

## Install and run

```sh
python -m pip install git+https://github.com/toolardocom/toolardo-agent.git@0d688512b5ebec8cb62657c953c713f383cf1df7
toolardo --version
toolardo account
toolardo list
```

Inspect the pinned source and authorize software installation first. For an isolated installation, clone the repository and install with `python -m pip install .` in a virtual environment. You can also install the [agent skill](https://skills.sh/toolardocom/toolardo-agent/toolardo):

```sh
npx skills add toolardocom/toolardo-agent --skill toolardo
```

Try these commands with public or synthetic files inside the selected workspace. Use command-specific `--help` for details.

```sh
toolardo data json-diff examples/before.json examples/after.json
toolardo docs markdown sample.pdf --no-ocr-scans
toolardo pdf split sample.pdf --chunk-size 10
toolardo pdf ocr scanned.pdf
toolardo chem spectra CCO
toolardo chem smiles-to-mol2 --smiles CCO
```

The first example requires the repository's examples/ directory; the other file examples require your own authorized sample files. Use `toolardo --workspace /path/to/job ...` to select an existing directory. CLI summaries contain artifact paths; the files are saved in a new `.toolardo-results/job-*` folder. Read only the necessary result fields. Never paste raw artifact data into a prompt.

## 20 tools

| Category | Commands |
|---|---|
| Documents & PDF | `docs markdown`, `pdf ocr`, `pdf to-excel`, `pdf security`, `pdf merge`, `pdf split`, `pdf compress` |
| Data & files | `data json-diff`, `data csv-diff`, `data sqlite`, `data excel-clean`, `files duplicates`, `files privacy`, `logs analyze` |
| Development & images | `repo analyze`, `image compress` |
| Science | `chem spectra`, `chem smiles-to-mol2`, `chem sdf-to-mol2`, `research citations` |

The live catalog and account status are authoritative: [tools](https://mcp.toolardo.com/api/v1/tools), [account](https://mcp.toolardo.com/api/v1/account).

## Network and safety

- The hosted tools are distinct from the browser-local tools on [Toolardo.com](https://toolardo.com/). Explicit files, selected directories, structures and arguments are transmitted to Toolardo. During beta, use only public or synthetic inputs and authorize the remote transmission. Do not upload credentials, sensitive documents, entire home directories or unsanitized logs.
- The client disables environment proxies by default. On an agent network that requires a trusted proxy, explicitly set `TOOLARDO_USE_ENV_PROXY=1` and configure the environment's HTTPS proxy. TLS verification and no redirects still apply. Don't route confidential data or keys through an untrusted proxy.
- Guest beta is limited and temporary. Leave `TOOLARDO_API_KEY` unset for keyless access. If full guest scope is enabled, each job accepts up to 2 MiB uploaded data, 32 entries, a 3 MiB request body and a 30-second worker budget; results up to 8 MiB. More restrictive tool limits may apply. Split large PDFs into smaller batches if needed. Guest SMILES is limited to 128 characters, one molecule per job. OCR is CPU-only in beta; no checkpoints or network DOI verification. Check the actual account scope and quota; the beta accepts one job at a time.
- Daily quotas are shared by IP and globally and reset at 00:00 UTC. A pseudonymous day/address tag is used for metering. No automated charges or retries. No signup is needed in public beta; it can end or be closed by the operator. After beta, an authorized individual API key can be set via the environment or secret manager for its trial, quota and credit rules; do not put keys in prompts or URLs.
- A 401 indicates required/invalid authentication; 402 a trial or balance issue; 403 access restriction; 429 quota/rate limit; 503 busy/disabled. Review all output, especially scanned tables, approximate spectra, PDF security and privacy reports.

## Developer access and tests

The CLI uses the hosted REST API at `https://mcp.toolardo.com/api/v1`. [OpenAPI](https://mcp.toolardo.com/openapi.json). MCP is supported as an alternative for clients requiring it at `https://mcp.toolardo.com/mcp`, but the CLI is recommended for file workflows because it materializes artifacts without exposing Base64 to model context.

Run `python -m unittest discover -s tests -v`. Set `TOOLARDO_RUN_LIVE_TESTS=1` for one real hosted JSON diff test with synthetic data; check quota first.

Copyright Toolardo. Thin client only; no open-source license for the hosted processing engines is granted.
