# 0.2.0rc2 — public beta release preparation (2026-12-25)

## Included

- The existing tested V1/V2 thin client and wheel, unchanged at the code level.
- Public beta documentation and agent skill.
- A manifest of the distributed files.
- No server source, engine code, private catalog, test invoices, keys or operator configuration.

## Live operator validation

| Check | Observed result |
|---|---|
| V2 public discovery | 530 catalog entries returned |
| V2 digital PDF-to-Excel | successful real invoice conversion; operator checked the spreadsheet |
| Successful job accounting | exactly one credit deducted |
| Deliberately malformed PDF | HTTP 422; failed status; zero net charge |
| Maximum-credit limit | HTTP 409 credit_limit |
| Daily quota | HTTP 429 daily_quota |
| Result retention status | false on both tested jobs |
| Normal temporary file cleanup | zero remaining files in V2 processing and both Nginx RAM areas |
| Existing V1 discovery and spectra operation | successful |
| Shared V1/V2 accounting | V1 operation deducted one credit from the same account |
| Previous isolated server staging | 97/97 checks reported successful by operator |

The verification scope is not a live test of every individual V2 operation. The previous staging suite and live smoke tests cover different aspects. A separate per-tool production verification would be required to claim every tool was tested in production.

## Known limitations

- V2 API requires live discovery and operator-configured access; price and availability are mutable.
- PDF-to-Excel V2 is geometry-based for digital PDFs; scanned PDF OCR is not enabled in that operation.
- The client may display a generic request_failed label for error identifiers containing digits (e.g. v2_disabled); HTTP status and operation status remain authoritative. No executable code was changed from the tested release candidate.
- Remote completion and cleanup assertions are limited to the observed tests; interruption cleanup remains an operational target.

