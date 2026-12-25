import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from sensitivity import (  # noqa: E402
    exclude_extension_pack, exclude_invalid_declaration,
    exclude_non_universal_latest, exclude_pre_release_latest,
    exclude_stale_latest, exclude_vscode_namespace, exclude_web_only,
    in_denominator,
)


def row(cls="truly_unresolved", meta=None, result=None, name="ns/x",
        fetched="2026-12-24T15:00:00+00:00"):
    r = {"class": cls, "invalid_declaration": False, "extension_pack": False,
         "web_only": False}
    r.update(result or {})
    return {"frame_name": name, "metadata": meta or {}, "result": r,
            "fetched_at": fetched, "stratum": "S2"}


def test_denominator_membership():
    for c in ("declared_true", "declared_limited", "declared_false", "truly_unresolved"):
        assert in_denominator(row(c))
    for c in ("codeless", "deprecated", "fetch_error"):
        assert not in_denominator(row(c))


def test_pre_release_filter_exact():
    assert exclude_pre_release_latest(row(meta={"preRelease": True}))
    assert not exclude_pre_release_latest(row(meta={"preRelease": False}))
    assert not exclude_pre_release_latest(row(meta={}))


def test_non_universal_filter_exact():
    assert exclude_non_universal_latest(row(meta={"targetPlatform": "darwin-arm64"}))
    assert not exclude_non_universal_latest(row(meta={"targetPlatform": "universal"}))
    assert not exclude_non_universal_latest(row(meta={}))


def test_invalid_declaration_filter_exact():
    assert exclude_invalid_declaration(row(result={"invalid_declaration": True}))
    assert not exclude_invalid_declaration(row())


def test_extension_pack_and_web_only_filters_exact():
    assert exclude_extension_pack(row(result={"extension_pack": True}))
    assert not exclude_extension_pack(row())
    assert exclude_web_only(row(result={"web_only": True}))
    assert not exclude_web_only(row())


def test_vscode_namespace_filter_exact():
    assert exclude_vscode_namespace(row(name="vscode/xml"))
    assert exclude_vscode_namespace(row(name="VSCode/xml"))
    assert not exclude_vscode_namespace(row(name="ms-vscode/cpptools"))


def test_stale_filter_exact():
    old = row(meta={"timestamp": "2023-01-01T00:00:00Z"})
    new = row(meta={"timestamp": "2026-12-01T00:00:00Z"})
    assert exclude_stale_latest(old)
    assert not exclude_stale_latest(new)
    assert not exclude_stale_latest(row(meta={}))
