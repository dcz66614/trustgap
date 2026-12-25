"""trust-gap CLI: triage one Open VSX extension's Workspace Trust declaration.

Exit codes: 1 iff the extension is truly_unresolved (code-bearing, not
deprecated, no valid capabilities.untrustedWorkspaces declaration);
2 on any fetch/parse failure (including 404 and 429); 0 otherwise
(declared true/limited/false, codeless, or deprecated).
"""
from __future__ import annotations

import argparse
import json
import sys

from .core import TARGET_PLATFORMS, classify
from .fetch import FetchError, RateLimiter, fetch_manifest, fetch_metadata, parse_extension_id


def main(argv=None, opener=None) -> int:
    p = argparse.ArgumentParser(
        prog="trust-gap",
        description="Check whether an Open VSX extension declares Workspace "
                    "Trust support (capabilities.untrustedWorkspaces).",
    )
    p.add_argument("extension", help="namespace/name, e.g. ms-python/python")
    p.add_argument("--version", default=None,
                   help="exact version to check (default: latest). A mismatch "
                        "with the registry response is an error, never a "
                        "silent fallback to latest.")
    p.add_argument("--target-platform", default=None, choices=TARGET_PLATFORMS,
                   help="target platform variant (default: registry default)")
    p.add_argument("--json", action="store_true", help="emit JSON")
    args = p.parse_args(argv)

    try:
        namespace, name = parse_extension_id(args.extension)
    except ValueError as e:
        print(f"trust-gap: {e}", file=sys.stderr)
        return 2

    limiter = RateLimiter()
    try:
        meta, _ = fetch_metadata(namespace, name, version=args.version,
                                 target_platform=args.target_platform,
                                 limiter=limiter, opener=opener)
        manifest, _ = fetch_manifest(meta, limiter=limiter, opener=opener)
    except FetchError as e:
        if args.json:
            print(json.dumps({"extension": args.extension, "error": str(e),
                              "status": e.status}, indent=2))
        else:
            print(f"trust-gap: fetch failed: {e}", file=sys.stderr)
        return 2

    result = classify(manifest, meta)
    record = {
        "extension": f"{meta.get('namespace', namespace)}/{meta.get('name', name)}",
        "version": meta.get("version"),
        "target_platform": meta.get("targetPlatform"),
        "pre_release": bool(meta.get("preRelease") is True),
        "deprecated": bool(meta.get("deprecated") is True),
        "class": result["class"],
        "code_bearing": result["code_bearing"],
        "supported": result["supported_raw"],
        "invalid_declaration": result["invalid_declaration"],
        "reason": result["reason"],
    }
    if args.json:
        print(json.dumps(record, indent=2))
    else:
        print(f"{record['extension']}@{record['version']}: {record['class']} "
              f"({record['reason']})")
        if record["class"] == "truly_unresolved":
            print("Note: undeclared extensions are disabled by default in "
                  "Restricted Mode; this is a declaration gap, not evidence "
                  "the extension is unsafe.")
    return 1 if result["class"] == "truly_unresolved" else 0


if __name__ == "__main__":
    raise SystemExit(main())
