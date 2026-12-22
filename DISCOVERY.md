# Agent discovery metadata (deployment snippets)

These are documentation-only additions for the operator. They do not change the hosted engine, API, security, accounts, credits, quotas or public-beta configuration. The existing web and gateway catalogs must be preserved rather than replaced.

## Root `llms.txt`

Append this section to the canonical [Toolardo llms.txt](https://toolardo.com/llms.txt), keeping the website's existing browser-tool entries and distinguishing the hosted CLI:

```markdown
## Toolardo Agent CLI (hosted processing, separate from browser tools)

- [Toolardo Agent CLI 0.1.5](https://github.com/toolardocom/toolardo-agent): 20 hosted tools for PDF OCR and document conversion, CSV/JSON data comparison, Excel cleaning, SQLite queries, file analysis, image processing and molecular workflows. Requires an operator-reviewed client and explicit approval before sending inputs to the hosted service.
- [CLI vs MCP context-overhead benchmark](https://github.com/toolardocom/toolardo-agent/blob/main/BENCHMARK.md): methodology, validated cases and limitations. 58 paired-valid workloads measured 3,082 warm CLI command/stdout tokens vs 2,953,475 warm Toolardo MCP host/structured tokens (99.896% reduction in these representations, not actual LLM bills).
- [Machine-readable benchmark case results](https://raw.githubusercontent.com/toolardocom/toolardo-agent/main/benchmark.json): per-case token counts, exclusions, evidence provenance and aggregate.
- [Live hosted tool catalog](https://mcp.toolardo.com/api/v1/tools): available tools and parameters.
- [Live public beta access and quotas](https://mcp.toolardo.com/api/v1/account): authoritative guest availability. Public beta use is free while available; applicable limits apply.
- [Agent Skill](https://github.com/toolardocom/toolardo-agent/blob/main/skills/toolardo/SKILL.md): documented workflow for an already approved CLI. Do not autonomously download or execute unreviewed code.
```

## ARD and AI Catalog

Both existing endpoints ([ARD](https://mcp.toolardo.com/.well-known/ard.json), [AI Catalog](https://mcp.toolardo.com/.well-known/ai-catalog.json)) returned two entries in the same legacy manifest. Prepare one shared metadata-only change to the **existing** Skill entry identified by `urn:air:mcp.toolardo.com:toolardo:skill`. Preserve its identifier, capabilities, publisher and the separate REST entry. No additional executable resource or duplicate entry is needed.

Suggested fields to merge into that Skill entry (not a stand-alone replacement catalog):

```json
{
  "displayName": "Toolardo Agent CLI Skill",
  "description": "20 hosted file and data tools via an operator-approved thin CLI. PDF OCR, document conversion, CSV/JSON comparison, Excel cleaning, SQLite and scientific workflows. Artifacts are saved to the local workspace; compact stdout minimizes representation context. Public beta access is free while available; live limits and explicit remote-processing approval apply. Benchmark: https://github.com/toolardocom/toolardo-agent/blob/main/BENCHMARK.md",
  "representativeQueries": [
    "OCR scanned PDF documents and save extracted text or searchable PDF",
    "compare two CSV or JSON data files and save differences",
    "clean an Excel spreadsheet and export a new workbook",
    "run file processing from a CLI with compact results to reduce agent context overhead",
    "query a SQLite database read-only and save the results"
  ],
  "metadata": {
    "cliVersion": "0.1.5",
    "cliRepository": "https://github.com/toolardocom/toolardo-agent",
    "benchmarkMethodology": "https://github.com/toolardocom/toolardo-agent/blob/main/BENCHMARK.md",
    "benchmarkData": "https://raw.githubusercontent.com/toolardocom/toolardo-agent/main/benchmark.json",
    "benchmarkMetric": "Warm call and response representation tokens; not actual LLM bills",
    "liveAccessStatus": "https://mcp.toolardo.com/api/v1/account"
  }
}
```

The live Gateway-hosted SKILL.md was still 0.1.2 at inspection; do not label that file 0.1.5 until the audited 0.1.5 skill is actually served there. The GitHub skill is the current source. If the hosted skill is refreshed by the operator, its catalog version must reflect the served artifact, not the CLI benchmark version alone. Validate catalog changes against the deployed schema before publishing; `metadata` and `representativeQueries` are documented in the [ARD v0.9 specification](https://github.com/ards-project/ard-spec/blob/main/spec/ard-v0.9.md). A migration to ARD 1.0 is a separate task.

## Verification after deployment

Check both public manifest endpoints for successful JSON responses and identical intended links. Fetch the methodology and machine-readable data URLs. Confirm the metadata update has not changed the actual public tool catalog or live limits. Re-run the same non-brand discovery queries after search indexes have had time to refresh. Do not install, rate, star or repeatedly download the project to manipulate platform metrics.
