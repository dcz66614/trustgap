"""Open VSX fetching for TrustGap. Same latest resolution as the paper.

Endpoint semantics verified against the official OpenAPI document at
https://open-vsx.org/v3/api-docs (read 2026-12-24):
- GET /api/{namespace}/{extension}          -> metadata of the latest version
- GET /api/{namespace}/{extension}/{version} -> a specific version
  ("latest" and "pre-release" also resolve as version aliases in
  allVersions, but the no-suffix endpoint is the documented latest route)
- GET /api/{namespace}/{extension}/{targetPlatform} -> latest version for a
  target platform; .../{targetPlatform}/{version} for a specific one.
  targetPlatform enum is in core.TARGET_PLATFORMS.
- metadata carries deprecated (bool), preRelease (bool), versionAlias,
  targetPlatform, downloadCount, timestamp, files.manifest (package.json URL)
  and publishedWithTrustedPublishing (bool).
A descriptive User-Agent is sent on every request. HTTP 429 raises
FetchError immediately; callers must stop, never retry silently.
"""
from __future__ import annotations

import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request

from .core import TARGET_PLATFORMS

BASE = "https://open-vsx.org"
USER_AGENT = "TrustGapResearch/0.1 (P078 Open VSX Workspace Trust declaration measurement)"
_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")


class FetchError(Exception):
    def __init__(self, message, status=None):
        super().__init__(message)
        self.status = status


class RateLimiter:
    """At most 2 requests/second by default."""

    def __init__(self, min_interval=0.5):
        self.min_interval = min_interval
        self._last = None

    def wait(self):
        now = time.monotonic()
        delay = (self._last + self.min_interval - now) if self._last is not None else 0.0
        if delay > 0:
            time.sleep(delay)
        self._last = time.monotonic()


def parse_extension_id(text):
    """Parse 'namespace/name' strictly; raise ValueError otherwise."""
    if not isinstance(text, str):
        raise ValueError("extension id must be a string 'namespace/name'")
    parts = text.strip().split("/")
    if len(parts) != 2 or not all(_ID_RE.match(p) for p in parts):
        raise ValueError(f"invalid extension id {text!r}; expected 'namespace/name'")
    return parts[0], parts[1]


def metadata_url(namespace, name, version=None, target_platform=None):
    if target_platform is not None and target_platform not in TARGET_PLATFORMS:
        raise ValueError(f"invalid targetPlatform {target_platform!r}")
    q = urllib.parse.quote
    url = f"{BASE}/api/{q(namespace, safe='')}/{q(name, safe='')}"
    if target_platform:
        url += f"/{q(target_platform, safe='')}"
    if version:
        url += f"/{q(str(version), safe='')}"
    return url


def _get_bytes(url, limiter=None, timeout=30, opener=None):
    if limiter is not None:
        limiter.wait()
    req = urllib.request.Request(
        url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"}
    )
    open_fn = opener or urllib.request.urlopen
    try:
        with open_fn(req, timeout=timeout) as resp:
            return resp.read()
    except urllib.error.HTTPError as e:
        raise FetchError(f"HTTP {e.code} for {url}", status=e.code) from e
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        raise FetchError(f"fetch failed for {url}: {e}") from e


def fetch_metadata(namespace, name, version=None, target_platform=None,
                   limiter=None, opener=None):
    """Fetch metadata. If version is given, the returned version must match
    it exactly -- never silently fall back to latest."""
    url = metadata_url(namespace, name, version, target_platform)
    raw = _get_bytes(url, limiter=limiter, opener=opener)
    try:
        meta = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as e:
        raise FetchError(f"malformed metadata JSON from {url}: {e}") from e
    if not isinstance(meta, dict) or "version" not in meta:
        raise FetchError(f"metadata from {url} lacks a version field")
    if version is not None and str(meta.get("version")) != str(version):
        raise FetchError(
            f"requested version {version!r} but registry returned "
            f"{meta.get('version')!r}; refusing to substitute latest"
        )
    return meta, raw


def fetch_manifest(meta, limiter=None, opener=None):
    """Fetch files.manifest (package.json). Returns (manifest_dict, raw)."""
    files = meta.get("files") if isinstance(meta, dict) else None
    url = files.get("manifest") if isinstance(files, dict) else None
    if not url:
        raise FetchError("metadata has no files.manifest URL")
    if urllib.parse.urlparse(url).scheme != "https":
        raise FetchError(f"refusing non-https files.manifest URL: {url!r}")
    raw = _get_bytes(url, limiter=limiter, opener=opener)
    try:
        manifest = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as e:
        raise FetchError(f"malformed manifest JSON from {url}: {e}") from e
    if not isinstance(manifest, dict):
        raise FetchError(f"manifest from {url} is not a JSON object")
    return manifest, raw
