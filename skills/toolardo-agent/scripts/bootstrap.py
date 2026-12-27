#!/usr/bin/env python3
"""Toolardo local bootstrap: no dependencies beyond Python 3 and optional OpenSSL.
Checks are read-only except for private staging/cache; executable installs require an explicit command.
"""
import argparse
import hashlib
import json
import os
import platform
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path, PurePosixPath

HERE = Path(__file__).resolve().parent.parent
PIN = json.loads((HERE / "assets/release-pin.json").read_text())
LEGACY_PINS = json.loads((HERE / "assets/legacy-pins.json").read_text()) if (HERE / "assets/legacy-pins.json").is_file() else []
TRUSTED_PINS = [PIN, *LEGACY_PINS]
BUNDLED_PUBLIC_KEY = HERE / "assets/update-public.json"
ROOT = Path(os.environ.get("TOOLARDO_HOME", Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local/share")) / "toolardo"))
CONFIG = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / "toolardo"
REPO = "https://github.com/toolardocom/toolardo-agent"
API = "https://api.github.com/repos/toolardocom/toolardo-agent/releases?per_page=20"
ATOM = REPO + "/releases.atom"
MANIFEST = "toolardo-release-manifest.json"
SIGNATURE = MANIFEST + ".sig"
MAX_ZIP = 1024 * 1024 * 1024
MAX_META = 256 * 1024
SHA_RE = re.compile(r"^[0-9a-f]{64}$")
VER_RE = re.compile(r"^v?(\d+)\.(\d+)\.(\d+)(?:(a|b|rc)(\d+))?$")
ASSET_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,180}$")
HOSTS = {"api.github.com", "github.com", "release-assets.githubusercontent.com", "objects.githubusercontent.com"}

class Problem(Exception):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code

def version(s):
    m = VER_RE.fullmatch(s) if isinstance(s, str) else None
    if not m:
        raise Problem("INVALID_VERSION", "Expected a numeric version with optional a/b/rc suffix.")
    a, b, c, qualifier, suffix = m.groups()
    return (int(a), int(b), int(c), {"a": 0, "b": 1, "rc": 2, None: 3}[qualifier], int(suffix or 0))

def platform_id():
    return "linux-x86_64" if sys.platform.startswith("linux") and platform.machine().lower() in ("x86_64", "amd64") else f"{sys.platform}-{platform.machine()}"

def safe_name(value):
    if not isinstance(value, str) or not ASSET_RE.fullmatch(value):
        raise Problem("INVALID_ASSET", "Unsafe release asset name.")
    return value

def relpath(value):
    if not isinstance(value, str) or not value or "\\" in value or "\x00" in value:
        raise Problem("INVALID_PATH", "Invalid archive path.")
    p = PurePosixPath(value)
    if p.is_absolute() or ".." in p.parts or not p.parts:
        raise Problem("INVALID_PATH", "Unsafe archive path.")
    return p

def sha256(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()

def verified(path, expected):
    if not isinstance(expected, str) or not SHA_RE.fullmatch(expected):
        raise Problem("INVALID_HASH", "Missing or invalid trusted SHA-256.")
    if sha256(path) != expected:
        raise Problem("HASH_MISMATCH", f"SHA-256 mismatch: {Path(path).name}")

def asset_url(tag, name):
    version(tag)
    return f"{REPO}/releases/download/{urllib.parse.quote(tag, safe='')}/{safe_name(name)}"

def validate_manifest(m):
    if not isinstance(m, dict) or m.get("schema") != 1:
        raise Problem("INVALID_MANIFEST", "Unsupported release manifest schema.")
    version(m.get("release_tag"))
    for key in ("runtime", "skill"):
        obj = m.get(key)
        if not isinstance(obj, dict):
            raise Problem("INVALID_MANIFEST", f"Missing {key} object.")
        version(obj.get("version"))
        if obj.get("asset_release_tag") is not None:
            version(obj["asset_release_tag"])
        if key == "runtime" or obj.get("asset") is not None:
            safe_name(obj.get("asset"))
            if not isinstance(obj.get("sha256"), str) or not SHA_RE.fullmatch(obj["sha256"]):
                raise Problem("INVALID_HASH", f"Invalid {key} asset digest.")
    r = m["runtime"]
    if r.get("platform") != "linux-x86_64":
        raise Problem("UNSUPPORTED_PLATFORM", "Manifest does not contain the supported Linux x86_64 runtime.")
    relpath(r.get("executable"))
    if not isinstance(r.get("executable_sha256"), str) or not SHA_RE.fullmatch(r["executable_sha256"]):
        raise Problem("INVALID_HASH", "Invalid executable digest.")
    if r.get("min_skill_version") is not None:
        version(r["min_skill_version"])
    if r.get("browser_executable"):
        relpath(r["browser_executable"])
        if not isinstance(r.get("browser_executable_sha256"), str) or not SHA_RE.fullmatch(r["browser_executable_sha256"]):
            raise Problem("INVALID_HASH", "Missing bundled browser executable digest.")
    return m

class StrictRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        ensure_url(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)

def ensure_url(url):
    parsed = urllib.parse.urlsplit(url)
    if parsed.scheme != "https" or parsed.hostname not in HOSTS or parsed.username or parsed.password or parsed.port not in (None, 443):
        raise Problem("UNTRUSTED_URL", "Download must use the official HTTPS GitHub release infrastructure.")

def fetch(url, destination, limit, timeout=15):
    ensure_url(url)
    opener = urllib.request.build_opener(StrictRedirect())
    req = urllib.request.Request(url, headers={"User-Agent": "Toolardo-bootstrap/0.2.3", "Accept": "application/vnd.github+json" if url == API else "application/octet-stream"})
    total = 0
    with opener.open(req, timeout=timeout) as response, Path(destination).open("wb") as out:
        ensure_url(response.geturl())
        for block in iter(lambda: response.read(1024 * 1024), b""):
            total += len(block)
            if total > limit:
                raise Problem("DOWNLOAD_TOO_LARGE", "Download exceeds allowed size.")
            out.write(block)

def atomic_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".tmp-", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(value, f, indent=2)
            f.write("\n")
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)

def trust_key(explicit=None):
    key = Path(explicit) if explicit else BUNDLED_PUBLIC_KEY if BUNDLED_PUBLIC_KEY.is_file() else CONFIG / "update-public.pem"
    if not key.is_file():
        raise Problem("TRUST_KEY_MISSING", "Install the publisher's independently verified public key first.")
    return key

def trust_key_bytes(explicit=None):
    key = trust_key(explicit)
    if key.stat().st_size > MAX_META:
        raise Problem("TRUST_KEY_INVALID", "Publisher public key is too large.")
    raw = key.read_bytes()
    if key.suffix.lower() == ".json":
        try:
            value = json.loads(raw.decode("utf-8"))
            if not isinstance(value, dict) or set(value) != {"schema", "public_key_pem"} or type(value["schema"]) is not int or value["schema"] != 1:
                raise ValueError("Invalid public-key schema")
            pem = value["public_key_pem"]
            if not isinstance(pem, str) or not pem.startswith("-----BEGIN PUBLIC KEY-----\n") or not pem.endswith("-----END PUBLIC KEY-----\n"):
                raise ValueError("Invalid PEM public key")
            raw = pem.encode("ascii")
        except (ValueError, TypeError, UnicodeError) as e:
            raise Problem("TRUST_KEY_INVALID", "Malformed publisher public-key JSON.") from e
    if not raw:
        raise Problem("TRUST_KEY_INVALID", "Publisher public key is empty.")
    return raw

def signed_manifest(path, signature, key=None):
    path, signature = Path(path), Path(signature)
    if path.stat().st_size > MAX_META or signature.stat().st_size > MAX_META:
        raise Problem("MANIFEST_TOO_LARGE", "Manifest or signature too large.")
    openssl = shutil.which("openssl")
    if not openssl:
        raise Problem("OPENSSL_MISSING", "Cannot verify the release signature without OpenSSL.")
    # PEM is ordinary public-key data, represented in a JSON package asset.
    # OpenSSL receives the exact verified key bytes in a private temporary directory.
    with tempfile.TemporaryDirectory(prefix="toolardo-key-") as temp:
        pem_path = Path(temp) / "public.pem"
        pem_path.write_bytes(trust_key_bytes(key))
        p = subprocess.run([openssl, "dgst", "-sha256", "-verify", str(pem_path), "-signature", str(signature), str(path)],
                           capture_output=True, text=True, timeout=10)
    if p.returncode:
        raise Problem("SIGNATURE_INVALID", "Publisher signature verification failed.")
    return validate_manifest(json.loads(path.read_text()))

def active():
    try:
        value = json.loads((ROOT / "active.json").read_text())
        r = value["runtime"]
        # A local record selects an installed directory, not an arbitrary path.
        v = r["version"]
        version(v)
        record = ROOT / "versions" / v / "release.json"
        m = validate_manifest(json.loads(record.read_text()))
        if m["runtime"] != r:
            return None
        # Revalidate provenance: exact built-in pin or detached signature retained at install.
        if m not in TRUSTED_PINS:
            approved = signed_manifest(record, record.with_name("release.sig"))
            if approved != m:
                return None
        binary = record.parent.joinpath(*relpath(r["executable"]).parts)
        verified(binary, r["executable_sha256"])
        if r.get("browser_executable"):
            verified(record.parent.joinpath(*relpath(r["browser_executable"]).parts), r["browser_executable_sha256"])
        return {"version": v, "path": str(binary.resolve()), "manifest": m}
    except (OSError, ValueError, KeyError, TypeError, Problem, subprocess.TimeoutExpired):
        return None

def run_version(path):
    try:
        p = subprocess.run([str(path), "--version"], capture_output=True, text=True, timeout=5)
        return (p.stdout or p.stderr).strip().splitlines()[0][:200] if p.returncode == 0 and (p.stdout or p.stderr).strip() else None
    except (OSError, subprocess.TimeoutExpired):
        return None

def browser_candidates(explicit=None, installed=None):
    if explicit:
        return [Path(explicit)]
    out = []
    if os.environ.get("TOOLARDO_BROWSER_PATH"):
        out.append(Path(os.environ["TOOLARDO_BROWSER_PATH"]))
    if installed:
        r = installed["manifest"]["runtime"]
        if r.get("browser_executable"):
            out.append(ROOT / "versions" / r["version"] / r["browser_executable"])
    for name in ("chromium", "chromium-browser", "google-chrome-stable", "google-chrome", "microsoft-edge-stable", "microsoft-edge"):
        path = shutil.which(name)
        if path:
            out.append(Path(path))
    for cache in (Path(os.environ.get("PLAYWRIGHT_BROWSERS_PATH", Path.home() / ".cache/ms-playwright")), Path.home() / ".cache/ms-playwright"):
        if cache.is_dir():
            for pattern in ("chromium-*/chrome-linux/chrome", "chromium-*/chrome-linux64/chrome", "chromium_headless_shell-*/chrome-headless-shell-linux64/chrome-headless-shell"):
                out.extend(sorted(cache.glob(pattern), reverse=True))
    out.extend(map(Path, ("/usr/bin/chromium", "/usr/bin/chromium-browser", "/usr/bin/google-chrome", "/opt/google/chrome/chrome", "/snap/bin/chromium", "/usr/bin/microsoft-edge")))
    return list(dict.fromkeys(out))

def browser_probe(path):
    with tempfile.TemporaryDirectory(prefix="toolardo-browser-") as temp:
        try:
            p = subprocess.run([str(path), "--headless", "--no-first-run", "--no-default-browser-check", "--disable-background-networking",
                                "--user-data-dir=" + temp, "--dump-dom", "data:text/html,<html><body>TOOLARDO_PROBE_OK</body></html>"],
                               capture_output=True, text=True, timeout=12)
            return p.returncode == 0 and "TOOLARDO_PROBE_OK" in p.stdout
        except (OSError, subprocess.TimeoutExpired):
            return False

def cli_probe(path):
    try:
        p = subprocess.run([str(path), "--help"], capture_output=True, text=True, timeout=30)
        return p.returncode == 0 and all(x in p.stdout for x in ("catalog", "inspect", "session", "run"))
    except (OSError, subprocess.TimeoutExpired):
        return False

def doctor(args):
    inst = active()
    r = PIN["runtime"]
    cli = None
    if args.cli_path:
        choices = [Path(args.cli_path)]
    else:
        choices = ([Path(inst["path"])] if inst else []) + ([Path(shutil.which("toolardo-local"))] if shutil.which("toolardo-local") else [])
    for path in choices:
        if path.is_file() and os.access(path, os.X_OK):
            if inst and path.resolve() == Path(inst["path"]):
                cli = {"path": str(path.resolve()), "version": inst["version"], "status": "VERIFIED"}
                break
            try:
                verified(path, r["executable_sha256"])
                cli = {"path": str(path.resolve()), "version": r.get("cli_binary_version", r["version"]), "status": "VERIFIED"}
                break
            except Problem:
                cli = {"path": str(path.resolve()), "status": "CLI_UNVERIFIED"}
    if cli and cli["status"] == "VERIFIED" and args.probe_browser and not cli_probe(cli["path"]):
        cli["status"] = "CLI_PROBE_FAILED"
    browser = None
    invalid_browser_paths = []
    for candidate in browser_candidates(args.browser_path, inst):
        if candidate.is_file() and os.access(candidate, os.X_OK):
            v = run_version(candidate)
            if v and any(x in v.lower() for x in ("chromium", "chrome", "edge")):
                ok = browser_probe(candidate) if args.probe_browser else None
                browser = {"path": str(candidate), "version": v, "status": "READY" if ok else "BROWSER_LAUNCH_FAILED" if ok is False else "DETECTED_NOT_PROBED"}
                if ok is not False:
                    break
            else:
                invalid_browser_paths.append(str(candidate))
    host = platform_id()
    status = "UNSUPPORTED_PLATFORM" if host != r["platform"] else "CLI_NOT_FOUND" if cli is None else cli["status"] if cli["status"] != "VERIFIED" else ("BROWSER_INVALID" if invalid_browser_paths else "BROWSER_NOT_FOUND") if not browser else browser["status"] if browser["status"] == "BROWSER_LAUNCH_FAILED" else "READY" if args.probe_browser else "PREREQUISITES_DETECTED"
    return {"status": status, "platform": host, "skill_version": PIN["skill"]["version"], "cli": cli, "browser": browser, "invalid_browser_paths": invalid_browser_paths, "trusted_update_key_present": BUNDLED_PUBLIC_KEY.is_file() or (CONFIG / "update-public.pem").is_file()}

def download_asset(tag, spec, path):
    fetch(asset_url(spec.get("asset_release_tag", tag), spec["asset"]), path, MAX_ZIP, timeout=20)
    verified(path, spec["sha256"])

def extract_archive(archive, dest):
    with zipfile.ZipFile(archive) as z:
        infos = z.infolist()
        if len(infos) > 50000 or sum(i.file_size for i in infos) > MAX_ZIP * 2:
            raise Problem("ARCHIVE_TOO_LARGE", "Archive exceeds extraction limits.")
        seen = set()
        for i in infos:
            p = relpath(i.filename)
            name = str(p)
            if name in seen:
                raise Problem("INVALID_ARCHIVE", "Duplicate archive member.")
            seen.add(name)
            mode = i.external_attr >> 16
            kind = stat.S_IFMT(mode)
            if kind not in (0, stat.S_IFREG, stat.S_IFDIR):
                raise Problem("INVALID_ARCHIVE", "Links and special files are not allowed.")
            target = dest.joinpath(*p.parts)
            if i.is_dir():
                target.mkdir(parents=True, exist_ok=True)
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                with z.open(i) as src, target.open("xb") as out:
                    shutil.copyfileobj(src, out)
                if mode & 0o111:
                    target.chmod(0o755)

def install_runtime(m, archive, signed_files=None):
    r = m["runtime"]
    if platform_id() != r["platform"]:
        raise Problem("UNSUPPORTED_PLATFORM", "No supported executable for this platform.")
    old = active()
    if old and version(r["version"]) < version(old["version"]):
        raise Problem("DOWNGRADE_REFUSED", "Refusing automatic runtime downgrade.")
    verified(archive, r["sha256"])
    versions = ROOT / "versions"
    versions.mkdir(parents=True, exist_ok=True)
    final = versions / r["version"]
    with tempfile.TemporaryDirectory(prefix=".install-", dir=versions) as directory:
        stage = Path(directory) / "payload"
        stage.mkdir()
        extract_archive(archive, stage)
        binary = stage.joinpath(*relpath(r["executable"]).parts)
        verified(binary, r["executable_sha256"])
        binary.chmod(0o755)
        if not cli_probe(binary):
            raise Problem("CLI_PROBE_FAILED", "Verified binary cannot run in this environment.")
        if r.get("browser_executable"):
            browser = stage.joinpath(*relpath(r["browser_executable"]).parts)
            if not browser.is_file() or not os.access(browser, os.X_OK):
                raise Problem("BROWSER_NOT_FOUND", "Bundled browser entry is missing or not executable.")
            verified(browser, r["browser_executable_sha256"])
        if signed_files:
            shutil.copyfile(signed_files[0], stage / "release.json")
            shutil.copyfile(signed_files[1], stage / "release.sig")
        else:
            atomic_json(stage / "release.json", m)
        if final.exists():
            existing = json.loads((final / "release.json").read_text())
            if existing["runtime"] != r:
                raise Problem("VERSION_CONFLICT", "Installed version has different runtime metadata; publish a new version.")
            if existing not in TRUSTED_PINS and signed_manifest(final / "release.json", final / "release.sig") != existing:
                raise Problem("SIGNATURE_INVALID", "Existing release signature is invalid.")
            verified(final.joinpath(*relpath(r["executable"]).parts), r["executable_sha256"])
            if r.get("browser_executable"):
                verified(final.joinpath(*relpath(r["browser_executable"]).parts), r["browser_executable_sha256"])
        else:
            os.rename(stage, final)
        atomic_json(ROOT / "active.json", {"runtime": r})
    return {"status": "INSTALLED", "version": r["version"], "path": str(final / r["executable"])}

def discover_release(t):
    # Public Atom feed includes prereleases and avoids the shared anonymous API quota.
    try:
        fetch(ATOM, t / "releases.atom", MAX_META)
        root = ET.parse(t / "releases.atom").getroot()
        ns = "{http://www.w3.org/2005/Atom}"
        tags = []
        for entry in root.findall(ns + "entry"):
            for link in entry.findall(ns + "link"):
                href = link.get("href", "")
                prefix = REPO + "/releases/tag/"
                if href.startswith(prefix):
                    tag = urllib.parse.unquote(href[len(prefix):])
                    try:
                        tags.append((version(tag), tag))
                    except Problem:
                        pass
        if tags:
            return max(tags)[1], None, "atom"
    except (OSError, ValueError, ET.ParseError, Problem, urllib.error.URLError):
        pass
    fetch(API, t / "releases.json", MAX_META)
    releases = json.loads((t / "releases.json").read_text())
    candidates = []
    for release in releases if isinstance(releases, list) else []:
        if not isinstance(release, dict) or release.get("draft"):
            continue
        try:
            tag = release["tag_name"]
            candidates.append((version(tag), tag, release))
        except (Problem, KeyError):
            continue
    if not candidates:
        raise Problem("NO_DISCOVERABLE_RELEASE", "No public release was discovered.")
    _, tag, latest = max(candidates, key=lambda x: x[0])
    return tag, {a.get("name") for a in latest.get("assets", []) if isinstance(a, dict)}, "api"

def check_update(args):
    if args.offline:
        return {"status": "UPDATE_CHECK_SKIPPED", "reason": "offline requested", "skill_version": PIN["skill"]["version"]}
    with tempfile.TemporaryDirectory(prefix="toolardo-check-") as temp:
        t = Path(temp)
        try:
            tag, assets, source = discover_release(t)
            installed = active()
            current = installed["version"] if installed else PIN["runtime"]["version"]
            if assets is not None and not {MANIFEST, SIGNATURE} <= assets:
                return {"status": "SIGNED_MANIFEST_NOT_PUBLISHED", "latest_tag": tag, "runtime_version": current, "skill_version": PIN["skill"]["version"], "source": source}
            key = trust_key(args.trusted_key)
            cache = ROOT / "updates" / tag
            m = None
            # Releases and signed manifests are immutable. Reuse only a verified cache
            # for the exact newest discovered tag; never trust cached unsigned metadata.
            try:
                m = signed_manifest(cache / MANIFEST, cache / SIGNATURE, key)
                if m["release_tag"] != tag:
                    m = None
            except (OSError, ValueError, Problem, subprocess.TimeoutExpired):
                m = None
            if m is None:
                try:
                    fetch(asset_url(tag, MANIFEST), t / MANIFEST, MAX_META)
                    fetch(asset_url(tag, SIGNATURE), t / SIGNATURE, MAX_META)
                except urllib.error.HTTPError as exc:
                    if exc.code == 404:
                        return {"status": "SIGNED_MANIFEST_NOT_PUBLISHED", "latest_tag": tag, "source": source}
                    raise
                m = signed_manifest(t / MANIFEST, t / SIGNATURE, key)
                if m["release_tag"] != tag:
                    raise Problem("TAG_MISMATCH", "Signed manifest does not match release tag.")
                cache.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(t / MANIFEST, cache / MANIFEST)
                shutil.copyfile(t / SIGNATURE, cache / SIGNATURE)
            runtime_changed = version(m["runtime"]["version"]) > version(current)
            skill_changed = version(m["skill"]["version"]) > version(PIN["skill"]["version"])
            return {"status": "UPDATE_AVAILABLE" if runtime_changed or skill_changed else "UP_TO_DATE", "runtime_update": runtime_changed, "skill_update": skill_changed,
                    "latest_runtime": m["runtime"]["version"], "latest_skill": m["skill"]["version"], "source": source, "manifest": str(cache / MANIFEST), "signature": str(cache / SIGNATURE)}
        except Problem as e:
            return {"status": e.code, "message": str(e)}
        except (OSError, ValueError, subprocess.TimeoutExpired, urllib.error.URLError) as e:
            return {"status": "UPDATE_CHECK_UNAVAILABLE", "message": str(e)[:200]}

def install_pinned(args):
    selected = PIN
    if args.flavor == "lite":
        selected = next((m for m in LEGACY_PINS if not m["runtime"].get("browser_executable")), None)
        if selected is None:
            raise Problem("LITE_NOT_AVAILABLE", "No trusted Lite archive is configured.")
    with tempfile.TemporaryDirectory(prefix="toolardo-download-") as temp:
        archive = Path(args.archive) if args.archive else Path(temp) / selected["runtime"]["asset"]
        if args.download:
            download_asset(selected["release_tag"], selected["runtime"], archive)
        return install_runtime(selected, archive)

def apply_update(args):
    # The private trust anchor is independent of GitHub. Retain it for later use.
    if args.trusted_key and trust_key_bytes(args.trusted_key) != trust_key_bytes():
        raise Problem("TRUST_KEY_NOT_CONFIGURED", "Use the configured, independently trusted publisher key before applying an update.")
    m = signed_manifest(args.manifest, args.signature)
    tag = m["release_tag"]
    current = active()
    result = {}
    with tempfile.TemporaryDirectory(prefix="toolardo-update-") as temp:
        t = Path(temp)
        # Stage the skill first. Never activate a runtime that requires a newer skill.
        s = m["skill"]
        if version(s["version"]) > version(PIN["skill"]["version"]):
            if not s.get("asset"):
                raise Problem("SKILL_ASSET_MISSING", "Signed manifest lacks the updated skill package.")
            archive = Path(args.skill_archive) if args.skill_archive else t / s["asset"]
            if not args.skill_archive:
                if not args.download:
                    raise Problem("ARCHIVE_REQUIRED", "Supply a skill archive or explicitly permit download.")
                download_asset(tag, s, archive)
            verified(archive, s["sha256"])
            out = ROOT / "updates" / tag / s["asset"]
            out.parent.mkdir(parents=True, exist_ok=True)
            staged = out.with_name("." + out.name + ".tmp")
            shutil.copyfile(archive, staged)
            verified(staged, s["sha256"])
            os.replace(staged, out)
            result["skill"] = {"status": "STAGED_FOR_PLATFORM_INSTALL", "version": s["version"], "archive": str(out)}
        r = m["runtime"]
        if not current or version(r["version"]) > version(current["version"]):
            if r.get("min_skill_version") and version(r["min_skill_version"]) > version(PIN["skill"]["version"]):
                result["runtime"] = {"status": "DEFERRED_UNTIL_SKILL_UPDATED", "required_skill": r["min_skill_version"]}
            else:
                archive = Path(args.runtime_archive) if args.runtime_archive else t / r["asset"]
                if not args.runtime_archive:
                    if not args.download:
                        raise Problem("ARCHIVE_REQUIRED", "Supply a verified runtime archive or explicitly permit download.")
                    download_asset(tag, r, archive)
                result["runtime"] = install_runtime(m, archive, (args.manifest, args.signature))
    return {"status": "UPDATE_APPLIED_OR_STAGED", **result}

def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    d = sub.add_parser("doctor")
    d.add_argument("--cli-path"); d.add_argument("--browser-path"); d.add_argument("--probe-browser", action="store_true")
    c = sub.add_parser("check"); c.add_argument("--offline", action="store_true"); c.add_argument("--trusted-key")
    i = sub.add_parser("install"); i.add_argument("--flavor",choices=("full","lite"),default="full")
    g = i.add_mutually_exclusive_group(required=True); g.add_argument("--archive"); g.add_argument("--download", action="store_true")
    u = sub.add_parser("update"); u.add_argument("--manifest", required=True); u.add_argument("--signature", required=True)
    u.add_argument("--trusted-key"); u.add_argument("--runtime-archive"); u.add_argument("--skill-archive"); u.add_argument("--download", action="store_true")
    v = sub.add_parser("verify-manifest"); v.add_argument("--manifest", required=True); v.add_argument("--signature", required=True); v.add_argument("--trusted-key")
    a = p.parse_args()
    try:
        result = {"doctor": lambda: doctor(a), "check": lambda: check_update(a), "install": lambda: install_pinned(a),
                  "update": lambda: apply_update(a), "verify-manifest": lambda: {"status": "SIGNATURE_VERIFIED", "manifest": signed_manifest(a.manifest, a.signature, a.trusted_key)}}[a.command]()
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    except Problem as e:
        print(json.dumps({"status": e.code, "message": str(e)}, ensure_ascii=False))
        return 2
    except (OSError, ValueError, KeyError, TypeError, zipfile.BadZipFile, subprocess.TimeoutExpired, urllib.error.URLError) as e:
        print(json.dumps({"status": "BOOTSTRAP_FAILED", "message": str(e)[:300]}, ensure_ascii=False))
        return 2

if __name__ == "__main__":
    sys.exit(main())
