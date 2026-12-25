"""TrustGap classifier: Workspace Trust declaration gap in Open VSX manifests.

Single source of classification for the paper measurement and the CLI.
Anti-inflation definitions (frozen in SPEC_FREEZE.md):
- headline class `truly_unresolved` = code-bearing (manifest has a non-empty
  string `main` or `browser` entry point), not deprecated, and no valid
  `capabilities.untrustedWorkspaces.supported` declaration.
- supported True / "limited" / False are all declarations. False is an
  explicit statement that the extension must stay disabled in Restricted
  Mode; it is NOT a gap.
- codeless extensions (no main/browser, e.g. themes/grammars) are a separate
  class and never enter the headline numerator or denominator.
- deprecated extensions are a separate class (precedence over the rest).
- An undeclared code-bearing extension is disabled by default in Restricted
  Mode; absence of a declaration is a declaration/availability gap, not
  evidence that the extension is unsafe.
"""
from __future__ import annotations

CLASSES = (
    "declared_true",
    "declared_limited",
    "declared_false",
    "truly_unresolved",
    "codeless",
    "deprecated",
    "fetch_error",
)
DECLARED = ("declared_true", "declared_limited", "declared_false")
TARGET_PLATFORMS = (
    "win32-x64", "win32-ia32", "win32-arm64", "linux-x64", "linux-arm64",
    "linux-armhf", "alpine-x64", "alpine-arm64", "darwin-x64",
    "darwin-arm64", "web", "universal",
)


def _entry(manifest: dict, key: str) -> bool:
    v = manifest.get(key)
    return isinstance(v, str) and bool(v.strip())


def classify(manifest, metadata=None) -> dict:
    """Classify one extension from its manifest dict and registry metadata.

    manifest=None (or non-dict) means the manifest could not be obtained or
    parsed -> fetch_error. metadata may carry deprecated/preRelease flags.
    """
    metadata = metadata if isinstance(metadata, dict) else {}
    out = {
        "class": None,
        "code_bearing": None,
        "has_main": False,
        "has_browser": False,
        "web_only": False,
        "supported_raw": None,
        "invalid_declaration": False,
        "extension_pack": False,
        "extension_pack_only": False,
        "contributes_themes": False,
        "contributes_grammars": False,
        "contributes_languages": False,
        "deprecated": bool(metadata.get("deprecated") is True),
        "pre_release": bool(metadata.get("preRelease") is True),
        "reason": "",
    }
    if not isinstance(manifest, dict):
        out["class"] = "fetch_error"
        out["reason"] = "manifest missing or not a JSON object"
        return out

    out["has_main"] = _entry(manifest, "main")
    out["has_browser"] = _entry(manifest, "browser")
    out["code_bearing"] = bool(out["has_main"] or out["has_browser"])
    out["web_only"] = bool(out["has_browser"] and not out["has_main"])
    pack = manifest.get("extensionPack")
    out["extension_pack"] = bool(isinstance(pack, list) and len(pack) > 0)
    out["extension_pack_only"] = bool(out["extension_pack"] and not out["code_bearing"])
    contrib = manifest.get("contributes")
    if isinstance(contrib, dict):
        out["contributes_themes"] = bool(contrib.get("themes"))
        out["contributes_grammars"] = bool(contrib.get("grammars"))
        out["contributes_languages"] = bool(contrib.get("languages"))

    # Parse the declaration (recorded even for deprecated/codeless so the
    # composition can be decomposed; precedence decides the class).
    declared_class = None
    caps = manifest.get("capabilities")
    if caps is not None and not isinstance(caps, dict):
        out["invalid_declaration"] = True
    elif isinstance(caps, dict) and "untrustedWorkspaces" in caps:
        uw = caps.get("untrustedWorkspaces")
        if not isinstance(uw, dict):
            out["invalid_declaration"] = True
        elif "supported" not in uw:
            out["invalid_declaration"] = True
        else:
            sup = uw.get("supported")
            out["supported_raw"] = sup if isinstance(sup, (bool, str)) else repr(sup)
            if sup is True:
                declared_class = "declared_true"
            elif sup is False:
                declared_class = "declared_false"
            elif sup == "limited":
                declared_class = "declared_limited"
            else:
                out["invalid_declaration"] = True
    out["declared_class"] = declared_class

    if out["deprecated"]:
        out["class"] = "deprecated"
        out["reason"] = "registry metadata marks the extension deprecated"
    elif not out["code_bearing"]:
        out["class"] = "codeless"
        out["reason"] = "no main/browser entry point (e.g. theme or grammar)"
    elif declared_class is not None:
        out["class"] = declared_class
        out["reason"] = f"capabilities.untrustedWorkspaces.supported={out['supported_raw']!r}"
    else:
        out["class"] = "truly_unresolved"
        out["reason"] = (
            "code-bearing, not deprecated, no valid "
            "capabilities.untrustedWorkspaces declaration"
            + (" (declaration present but invalid)" if out["invalid_declaration"] else "")
        )
    return out


def is_headline_denominator(result: dict) -> bool:
    """Code-bearing, non-deprecated, successfully fetched."""
    return result.get("class") in DECLARED + ("truly_unresolved",)
