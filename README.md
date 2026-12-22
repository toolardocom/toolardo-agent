# Toolardo CLI · public beta 0.1.3

Use Python 3.10+ with the standard library. The remote API runs on Toolardo.
During the operator's public beta window, leave TOOLARDO_API_KEY unset to try
the service without signing up for an account. Never share tokens in prompts.

    python toolardo.py account
    python toolardo.py list
    python toolardo.py chem spectra CCO
    python toolardo.py chem smiles-to-mol2 --smiles CCO
    python toolardo.py --workspace /path/to/job data json-diff a.json b.json

Install the thin client from this public GitHub repository:

    python -m pip install git+https://github.com/toolardocom/toolardo-agent.git

Or clone this repository and install with python -m pip install .
The installed command is toolardo. Use a subcommand with --help for details.

Run the offline tests with `python -m unittest discover -s tests -v`. The optional live test uses one beta job and only synthetic inputs; set `TOOLARDO_RUN_LIVE_TESTS=1` to enable it.

Discovery: https://mcp.toolardo.com/api/v1/tools
Quota: https://mcp.toolardo.com/api/v1/account
MCP: https://mcp.toolardo.com/mcp (Streamable HTTP, JSON response)
Execution: POST https://mcp.toolardo.com/api/v1/run with Content-Type application/json

    {"tool":"spectra_predictor","arguments":{"smiles":"CCO"}}

For MCP use the named tool with a wrapper object containing arguments, files and directories; omit tool. See https://mcp.toolardo.com/openapi.json for REST request shapes.
For REST or MCP file tools, use logical relative paths and a files array of
objects with path and base64 fields. The CLI handles upload/download automatically.

## Important

- Explicit files, selected directory trees, chemical structures and arguments
  are sent over HTTPS to Toolardo. Use public or synthetic samples only.
  Review directory contents before uploading. Skip private data and secrets.
- Outputs go to a new .toolardo-results/job-* folder inside the workspace.
  Review calculated spectra and reports before relying on them. JSON stdout
  contains the summary and local result paths. No automatic retries.
- Guest beta can be restricted to the two fileless SMILES commands. In full
  mode each guest call accepts at most 2 MiB of uploaded data and 32 entries,
  a 3 MiB request body and a 30-second worker budget. Use short SMILES (128
  characters or fewer). No batch SMILES upload in guest mode. 8 MiB results.
  The service accepts one job at a time during this beta. Daily usage limits
  apply to shared IPs and globally and reset at 00:00 UTC. A pseudonymous
  day/address tag is used for metering, no signup is needed. Shared addresses
  can use the same quota. No automated payments.
- Requests without a key stop working once the operator closes the campaign
  or it expires. For an individual account, configure TOOLARDO_API_KEY through
  your environment or a secret manager. Its own quota, trial and credit rules
  apply. Remove the variable for guest access. Invalid keys are rejected.
- HTTP 401: key required/invalid. 402: private trial or balance issue.
  403: access or scope denied. 429: quota reached. 503: busy or disabled.
- Copyright Toolardo. The hosted API remains under Toolardo operator control. No open-source license for the processing engines is granted.
