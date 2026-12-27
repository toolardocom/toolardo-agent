# Release protocol

The bootstrap's trusted seed is `assets/release-pin.json`. This contains the exact Full Linux preview archive, executable, launcher and browser-engine digests. The previously trusted Lite seed is retained in `assets/legacy-pins.json`. Runtime installs use the current user's data directory (`$XDG_DATA_HOME/toolardo` or `~/.local/share/toolardo`), organized by version; the active pointer is written only after archive verification and a local CLI smoke test. `TOOLARDO_HOME` overrides that directory. No hardcoded scratch paths, system package installation, or hosted fallback.

## Publisher prerequisites

This is an opt-in signed update protocol. The v0.2.0a1 release was the unsigned Lite seed. This skill includes the independently established publisher public key in `assets/update-public.json` (schema 1, `public_key_pem` field containing the exact same PEM-format public key bytes and fingerprint as the formerly bundled `.pem` file). The bootstrap parses this JSON and supplies the original public-key bytes to OpenSSL. For a separate deployment, establish an independently trusted release signing key with the owner; do not download a key and manifest from the same untrusted source and treat them as proof of publisher identity. Keep the private signing key off the distributed package and never enter it into an agent conversation. For example, generate the key in the publisher's protected environment, export its public part, and independently communicate the public-key fingerprint:

```bash
openssl genpkey -algorithm RSA -pkeyopt rsa_keygen_bits:3072 -out release-private.pem
openssl pkey -in release-private.pem -pubout -out update-public.pem
openssl pkey -pubin -in update-public.pem -outform DER | openssl dgst -sha256
```

The bundled public key is the default trust anchor. From the installed skill directory, run `python3 scripts/bootstrap.py verify-manifest --manifest /path/to/toolardo-release-manifest.json --signature /path/to/toolardo-release-manifest.json.sig` to verify a release using the bundled key. For versions without a bundled key, the user's explicitly vetted public key belongs at `$XDG_CONFIG_HOME/toolardo/update-public.pem` (default `~/.config/toolardo/update-public.pem`). Do not automatically trust a replacement public key. If the runtime environment is ephemeral, reestablish the independently trusted key in that environment through the approved installation mechanism.

## Signed release contract

Upload the exact runtime and skill ZIPs as GitHub release assets in the official `toolardocom/toolardo-agent` repository, plus:
- `toolardo-release-manifest.json`
- `toolardo-release-manifest.json.sig`

Use tags with three numeric components and an optional a/b/rc suffix (e.g., `v0.2.0a2`). Manifest schema 1 (replace the placeholders with the actual computed values, not example digests):

```json
{
  "schema": 1,
  "release_tag": "v0.2.0a2",
  "skill": {
    "version": "0.2.2",
    "asset": "Toolardo-Skill-v0.2.2.zip",
    "sha256": "<actual 64 lowercase hexadecimal characters>"
  },
  "runtime": {
    "version": "0.2.0a2",
    "platform": "linux-x86_64",
    "asset": "Toolardo-Local-AutoBridge-v0.2.0a2-linux-x86_64.zip",
    "sha256": "<actual ZIP SHA-256>",
    "executable": "toolardo-local",
    "executable_sha256": "<actual binary SHA-256>",
    "min_skill_version": "0.2.2",
    "browser_executable": null
  }
}
```

The `skill.version` must match the new skill's bundled `assets/release-pin.json` version and its human-readable instructions. The skill ZIP must contain the complete installable skill directory, including its bootstrap and stable trusted release pin. For a full runtime ZIP, set `browser_executable` to its ZIP-relative executable path and add `browser_executable_sha256` with its actual hash; preserve required executable permissions, browser support files, and redistribution notices. Use an independently tested compatible browser build, not an arbitrary latest build. The bootstrap prefers the verified bundled browser when present, otherwise checks the installed browser. A path does not establish compatibility; test the actual headless browser.

Sign the exact uploaded manifest bytes:

```bash
openssl dgst -sha256 -sign release-private.pem -out toolardo-release-manifest.json.sig toolardo-release-manifest.json
openssl dgst -sha256 -verify update-public.pem -signature toolardo-release-manifest.json.sig toolardo-release-manifest.json
```

Publish all assets together. Platform file-type restrictions must be addressed in a new signed package; never rename or modify an already verified archive for installation. Never reuse a runtime version for different bytes. For a skill-only release that references a previously published identical runtime asset, include an optional component asset_release_tag field with the exact older official release tag; set the runtime min_skill_version to the first bootstrap version that supports that reference. Older bootstraps must stage the new skill before installing a cross-release runtime. Do not claim the live update channel works before testing the signed release with its trusted key. The bootstrap checks the official public GitHub Atom feed including prereleases (official API fallback avoids failures if the feed is unavailable), verifies signatures before staging or installing, checks ZIP and executable hashes, refuses runtime downgrade, and checks the minimum skill version. Old installed runtime versions are retained. A new skill is staged for the platform's authorized update operation rather than self-modifying a managed skill in place. The updater intentionally does not install browser OS packages or alter the VPS. The publisher signing key is held as a GitHub Actions encrypted repository secret, never in the distributed skill, source repository, or release archive.

## Operator troubleshooting

- `SIGNED_MANIFEST_NOT_PUBLISHED` / `TRUST_KEY_MISSING`: update discovery can run, but new releases cannot be trusted automatically yet; keep the verified seed or publish/configure the signed channel.
- `CLI_NOT_FOUND`: install the independently verified pinned archive or explicitly approve its official download.
- `CLI_UNVERIFIED`: do not execute; provide the trusted archive/manifest.
- `BROWSER_INVALID`: an executable-looking path failed version detection; fix the installed browser or supply a compatible full release.
- `BROWSER_LAUNCH_FAILED`: compatible-looking browser cannot launch with its sandbox in this environment. Do not bypass sandbox protections.
- `UPDATE_CHECK_UNAVAILABLE`: network/policy failure; only continue with a verified local runtime and working browser.

A successful authorization, CLI probe, browser probe, catalog query, and completed tool conversion are distinct checks. Do not conflate them.
