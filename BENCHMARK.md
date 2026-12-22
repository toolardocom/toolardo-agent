# Toolardo Agent CLI vs MCP: representation token benchmark

**Client:** Toolardo Agent CLI 0.1.5 · **Benchmark:** v1.0.0, 22 December 2026 · [Machine-readable case results](benchmark.json)

## Result

For 58 of 60 planned synthetic workloads that passed validation on both routes:

| Warm representation | Total tokens |
|---|---:|
| Toolardo MCP (host/structured) | 2,953,475 |
| Toolardo CLI (command + compact stdout) | 3,082 |
| Weighted aggregate reduction | **99.896%** |

This is a comparison of measured tool-call and response representations, **not a measurement of LLM billing, network traffic, latency, model accuracy or end-to-end agent cost**. It compares Toolardo's own two interfaces, not every MCP implementation.

Selected validated cases:

| Workload | MCP tokens | CLI tokens |
|---|---:|---:|
| Compared 25,000 CSV rows per input file | 299,166 | 53 |
| Cleaned 25,000 Excel data rows | 242,405 | 51 |
| Split a 200-page PDF | 77,637 | 51 |
| OCR on five scanned PDF pages | 706,000 | 56 |
| Approximate molecular spectra (small, 3 heavy atoms requested) | 338,778 | 46 |

## Methodology

- 20 tools × 3 predefined synthetic workload sizes, with separate CLI and MCP calculations against the same hosted processing engine implementation. Tested CLI commit: [ddca34bcb0d5bb97c880727d99a33f56f7eb6f92](https://github.com/toolardocom/toolardo-agent/commit/ddca34bcb0d5bb97c880727d99a33f56f7eb6f92).
- An isolated in-process WSGI gateway, real Executor/worker and real MCP adapter were used. The CLI transport was connected to the isolated WSGI router for the experiment, not the public Internet. No production quota, credit or security settings were changed. This benchmark did not send prompts to an LLM provider.
- The initial run recorded tokenizer `o200k_base` (tiktoken 0.14.0), MCP protocol `2025-11-25`. Tokenization was applied to actual serialized representations, not estimated from byte length.
- **CLI warm:** tokenizer count of the shell command with relative workspace paths plus actual compact JSON stdout. The client saves the manifest and decoded output artifacts in the workspace; their contents are not automatically included in this scenario.
- **MCP warm (host/structured):** tokenizer count of compact JSON containing tool name, arguments and file path metadata (input Base64 omitted, assuming host-managed uploads) plus actual returned compact JSON `structuredContent` including Base64 artifacts. The separately returned text representation is not double-counted.
- For each workload, the harness checked output artifacts for existence, nonzero size, path containment and reported size; it also performed tool-specific semantic checks such as expected PDF page/part counts, known SQL aggregate, document marker, recognizable spreadsheet values, nonempty OCR text and expected MOL2 records/spectral arrays. These are basic functional checks, not exhaustive scientific or security validation.
- The headline uses the ratio of sums of the 58 paired-valid cases, not an average of per-case percentages: `100 × (1 − 3082 / 2953475) = 99.895648...` percent. Excluded: 15-page OCR (both routes failed processing in the initial run) and the large spectra case (no completed retry result in the evidence available). Neither is assigned a token saving.

## Evidence and audit scope

The totals were independently recalculated from 41 paired successes in the original CSV and matching JSONL event records, plus 17 paired passes in the operator's subsequent Node.js-path retry console log. The initial 60-case run had 19 unsuccessful pairs; 17 were subsequently reported as validated. The retry log gives the exact case names and both token counts. The full retry CSV and metadata have not yet been inspected; no independent fresh execution or retokenization of original payloads is claimed. The [JSON](benchmark.json) distinguishes these evidence sources per case and contains the numeric rows needed to reproduce the aggregate arithmetic.

## Limitations and fair comparison

- The reported warm figures exclude one-time skill/catalog/tool-schema discovery, command help, planning, prompt/system messages, reasoning, provider caching, tool wrapper overhead and final answer tokens.
- Reading the CLI's result manifest, output text, OCR contents or artifacts into the model adds context. If the task requires inspecting the full result, the headline reduction will not necessarily apply.
- MCP hosts can store artifacts outside the model context, filter payloads or expose metadata-only summaries. Those implementations may substantially reduce overhead. The headline represents the actual Toolardo MCP structured result format in this harness, not an inherent limitation of MCP.
- Real billed usage and latency require a separate matched end-to-end agent test using the same model, tasks, initial context and host configuration. Scientific predictions are approximate; outputs must be checked. Actual hosted quotas and availability vary. This study is not a claim that large files of any size can be processed.

## Discovery and access

- [CLI repository / commands](https://github.com/toolardocom/toolardo-agent)
- [Hosted live tool catalog](https://mcp.toolardo.com/api/v1/tools)
- [Current guest access and limits](https://mcp.toolardo.com/api/v1/account)
- [Agent skill (repository)](https://github.com/toolardocom/toolardo-agent/blob/main/skills/toolardo/SKILL.md)
- Keyless public beta usage is free while available; the live account endpoint is authoritative. Hosted processing requires informed authorization to transmit the selected input; use public or synthetic data and keep private data local. The benchmark is not a reason to prefer hosted processing for confidential data.
