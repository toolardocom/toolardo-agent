## v0.2.0a1 — Toolardo Local AutoBridge (Linux pilot)

Toolardo's CLI now drives the actual web engines instead of maintaining separate implementations. The VPS handles authorized sessions, account credits and shared guest quotas; the official local client performs browser workflows on the machine running it.

- Live catalog: 602 eligible public browser tools at verification time (not an all-tools functional certification).
- New public browser tools are discovered automatically, without shipping a separate engine update.
- The Linux binary passed live discovery and SQL Studio control inspection. Separate source-CLI integration tests for SQL Studio and digital PDF to Excel passed with independently checked outputs.
- Existing accounts, credits and shared guest quotas are retained.
- Free mode is active; paid local authorization is disabled for the pilot.
- Linux amd64 binary; compatible Chrome/Chromium required. Tested on Debian 13/glibc 2.41. Windows/macOS packages not offered.
- Old hosted CLI and remote MCP remain operational during a planned one-week migration notice period. Existing agent installs need an explicit one-time update. Remote-only MCP environments without a local browser do not yet have a drop-in replacement.

**Release asset:** Toolardo-Local-AutoBridge-v0.2.0a1-linux-x86_64.zip

**SHA-256:** b154b952d0378eb030eda294ef19e96107b6f3aec3333478659b091730a8e572
