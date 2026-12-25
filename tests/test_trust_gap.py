import io
import json
import sys
import urllib.error
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from trust_gap.cli import main as cli_main
from trust_gap.core import classify
from trust_gap.fetch import (FetchError, RateLimiter, fetch_manifest,
                             fetch_metadata, metadata_url, parse_extension_id)

CODE = {"name": "x", "publisher": "ns", "main": "./out/main.js"}


def with_supported(v):
    m = dict(CODE)
    m["capabilities"] = {"untrustedWorkspaces": {"supported": v}}
    return m


# --- classifier -----------------------------------------------------------
def test_declared_true_limited_false():
    assert classify(with_supported(True))["class"] == "declared_true"
    assert classify(with_supported("limited"))["class"] == "declared_limited"
    # false is an explicit declaration, not a gap
    assert classify(with_supported(False))["class"] == "declared_false"


def test_undeclared_code_bearing_is_truly_unresolved():
    r = classify(dict(CODE))
    assert r["class"] == "truly_unresolved" and r["code_bearing"]


def test_browser_only_is_code_bearing_web_only():
    r = classify({"name": "x", "browser": "./dist/web.js"})
    assert r["class"] == "truly_unresolved" and r["web_only"]


def test_codeless_theme_not_headline():
    m = {"name": "theme", "contributes": {"themes": [{"label": "T"}]}}
    r = classify(m)
    assert r["class"] == "codeless" and not r["code_bearing"]


def test_codeless_even_with_declaration():
    m = {"name": "g", "contributes": {"grammars": [{}]},
         "capabilities": {"untrustedWorkspaces": {"supported": True}}}
    r = classify(m)
    assert r["class"] == "codeless" and r["declared_class"] == "declared_true"


def test_empty_main_is_codeless():
    assert classify({"name": "x", "main": ""})["class"] == "codeless"
    assert classify({"name": "x", "main": 123})["class"] == "codeless"


def test_deprecated_precedence():
    r = classify(dict(CODE), {"deprecated": True})
    assert r["class"] == "deprecated"
    r2 = classify(with_supported(True), {"deprecated": True})
    assert r2["class"] == "deprecated" and r2["declared_class"] == "declared_true"


def test_capabilities_non_dict_invalid():
    m = dict(CODE); m["capabilities"] = "yes"
    r = classify(m)
    assert r["class"] == "truly_unresolved" and r["invalid_declaration"]


def test_untrusted_non_dict_and_missing_supported():
    m = dict(CODE); m["capabilities"] = {"untrustedWorkspaces": True}
    assert classify(m)["invalid_declaration"]
    m2 = dict(CODE); m2["capabilities"] = {"untrustedWorkspaces": {"description": "d"}}
    r = classify(m2)
    assert r["class"] == "truly_unresolved" and r["invalid_declaration"]


def test_supported_illegal_values():
    for v in ("true", "false", 1, 0, None, "full"):
        r = classify(with_supported(v))
        assert r["class"] == "truly_unresolved" and r["invalid_declaration"], v


def test_malformed_manifest_fetch_error():
    assert classify(None)["class"] == "fetch_error"
    assert classify([1, 2])["class"] == "fetch_error"
    assert classify("nope")["class"] == "fetch_error"


def test_extension_pack_only_flag():
    m = {"name": "pack", "extensionPack": ["a.b"]}
    r = classify(m)
    assert r["class"] == "codeless" and r["extension_pack_only"]


# --- id parsing / urls ------------------------------------------------------
def test_parse_id():
    assert parse_extension_id("ms-python/python") == ("ms-python", "python")
    for bad in ("python", "a/b/c", "/x", "a/", "a b/c", "", "a//b", "../x"):
        try:
            parse_extension_id(bad)
            raise AssertionError(bad)
        except ValueError:
            pass


def test_metadata_url_variants():
    assert metadata_url("ns", "x") == "https://open-vsx.org/api/ns/x"
    assert metadata_url("ns", "x", version="1.2.3") == "https://open-vsx.org/api/ns/x/1.2.3"
    assert metadata_url("ns", "x", target_platform="web") == "https://open-vsx.org/api/ns/x/web"
    assert metadata_url("ns", "x", version="1.0", target_platform="linux-x64") == \
        "https://open-vsx.org/api/ns/x/linux-x64/1.0"
    try:
        metadata_url("ns", "x", target_platform="plan9")
        raise AssertionError("bad platform accepted")
    except ValueError:
        pass


# --- fetch behaviour with fake opener ---------------------------------------
class FakeResp(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.close()


def opener_for(meta, manifest):
    def _open(req, timeout=None):
        url = req.full_url
        assert "TrustGapResearch" in req.headers.get("User-agent", "")
        if url.endswith("package.json"):
            return FakeResp(json.dumps(manifest).encode())
        return FakeResp(json.dumps(meta).encode())
    return _open


META = {"namespace": "ns", "name": "x", "version": "1.2.3", "deprecated": False,
        "preRelease": False, "targetPlatform": "universal",
        "files": {"manifest": "https://open-vsx.org/api/ns/x/1.2.3/file/package.json"}}


def test_version_mismatch_never_falls_back():
    try:
        fetch_metadata("ns", "x", version="9.9.9", opener=opener_for(META, CODE))
        raise AssertionError("mismatch accepted")
    except FetchError as e:
        assert "refusing to substitute" in str(e)


def http_error_opener(code):
    def _open(req, timeout=None):
        raise urllib.error.HTTPError(req.full_url, code, "err", {}, None)
    return _open


def test_404_and_429_are_fetch_errors():
    for code in (404, 429):
        try:
            fetch_metadata("ns", "x", opener=http_error_opener(code))
            raise AssertionError(code)
        except FetchError as e:
            assert e.status == code


# --- CLI exit codes ---------------------------------------------------------
def test_cli_exit_1_truly_unresolved(capsys=None):
    assert cli_main(["ns/x", "--json"], opener=opener_for(META, dict(CODE))) == 1


def test_cli_exit_0_declared_codeless_deprecated():
    assert cli_main(["ns/x"], opener=opener_for(META, with_supported(False))) == 0
    assert cli_main(["ns/x"], opener=opener_for(META, {"name": "t"})) == 0
    meta_dep = dict(META, deprecated=True)
    assert cli_main(["ns/x"], opener=opener_for(meta_dep, dict(CODE))) == 0


def test_cli_exit_2_fetch_failure_and_bad_id():
    assert cli_main(["ns/x"], opener=http_error_opener(404)) == 2
    assert cli_main(["ns/x"], opener=http_error_opener(429)) == 2
    assert cli_main(["not-an-id"], opener=opener_for(META, CODE)) == 2


def test_cli_version_flag_passed_through():
    seen = []
    base = opener_for(META, with_supported(True))

    def _open(req, timeout=None):
        seen.append(req.full_url)
        return base(req, timeout=timeout)

    assert cli_main(["ns/x", "--version", "1.2.3"], opener=_open) == 0
    assert seen[0].endswith("/api/ns/x/1.2.3")
    # wrong version -> exit 2, not latest
    assert cli_main(["ns/x", "--version", "9.9.9"], opener=opener_for(META, CODE)) == 2


def test_manifest_url_must_be_https():
    for bad in ("file:///etc/passwd", "http://open-vsx.org/x/package.json"):
        try:
            fetch_manifest({"files": {"manifest": bad}}, opener=opener_for(META, CODE))
            raise AssertionError(bad)
        except FetchError as e:
            assert "non-https" in str(e)


def test_rate_limiter_first_wait_no_delay():
    import time as _t
    rl = RateLimiter(min_interval=60.0)
    t0 = _t.monotonic(); rl.wait()
    assert _t.monotonic() - t0 < 1.0  # first call never sleeps
