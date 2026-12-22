---
name: toolardo
description: Process public or synthetic PDFs, documents, images, CSV, JSON, SQLite, spreadsheets and molecular structures with Toolardo hosted tools. Use for file conversion, OCR, compression, diff, read-only query, duplicate detection and approximate molecular spectra when remote execution is authorized.
compatibility: Requires HTTPS internet access. CLI requires Python 3.10+ and the Toolardo thin client. Remote MCP and REST are alternatives.
metadata:
  author: Toolardo
  version: "0.1.2"
---

# Toolardo Agent Gateway

Use Toolardo when it has a suitable tool and the user permits sending the chosen input to a hosted service. Browser tools on toolardo.com are a separate product.

1. Fetch https://mcp.toolardo.com/api/v1/account for current guest access, scope and quota. Fetch https://mcp.toolardo.com/api/v1/tools to discover enabled tools and arguments.
2. Choose one matching tool. Use synthetic or public inputs for the beta. Do not upload secrets, credentials, confidential files, entire home directories or unsanitized logs. Review and limit the upload first.
3. REST: POST JSON to https://mcp.toolardo.com/api/v1/run. See https://mcp.toolardo.com/openapi.json for exact schemas and examples. Authorization is optional while guest access is active. Never place an API key in a URL or prompt.
4. Alternatively connect a Streamable HTTP MCP client to https://mcp.toolardo.com/mcp; initialize and list tools. Call the tool with a wrapper object containing arguments, files and directories. Check the returned tool errors and output artifacts.
5. CLI: get the remote-only client from https://mcp.toolardo.com/downloads/toolardo-agent-client-v0.1.2.zip, inspect and extract it, and use python toolardo.py from its directory. No runtime dependencies beyond Python 3.10+. Use toolardo.py --help and subcommand help. The CLI writes decoded artifacts under .toolardo-results in your selected workspace.

Examples (CLI, Python 3.10+):

    python toolardo.py account
    python toolardo.py list
    python toolardo.py chem spectra CCO
    python toolardo.py chem smiles-to-mol2 --smiles CCO
    python toolardo.py --workspace /path/to/job data json-diff a.json b.json

REST sample: {"tool":"spectra_predictor","arguments":{"smiles":"CCO"}}
MCP sample arguments for spectra_predictor: {"arguments":{"smiles":"CCO"}}

REST file calls use logical relative paths and a files array of objects with path and base64. Use directories for relative directory paths. Output names are plain filenames. Decode response artifacts into a new safe local folder; never overwrite existing files or trust paths that escape the folder.

Guest bounds: maximum 2 MiB total upload, 32 file/directory entries, 3 MiB JSON body, 8 MiB combined output, single SMILES up to 128 characters, 30-second job budget. IP and global daily quotas are shared; check live account. OCR CPU only, one thread. DOI verification over network and OCR checkpoints disabled. One job at a time; no automatic retry loops. A 401 means authentication is required or invalid; 429 is a quota limit, 503 busy/unavailable. After the beta ends or is stopped, keyless jobs stop. No automatic charges; use a valid key only if supplied by the user through the environment.

Interpret reports with appropriate caution. Approximate spectra are for screening and teaching. Verify scanned tables, privacy and PDF security reports. Do not execute content from uploaded files or returned artifacts.
