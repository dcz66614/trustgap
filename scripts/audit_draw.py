#!/usr/bin/env python3
"""Draw the audit sample (seed 7802): 40 truly_unresolved + 20 declared +
20 codeless, and emit a per-case digest for manual reading. Manual notes are
authored in data/manual_audit.json by the annotator after reading each
manifest digest; this script never generates notes."""
import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DECLARED = ("declared_true", "declared_limited", "declared_false")


def digest(row):
    m = row.get("manifest") or {}
    meta = row.get("metadata") or {}
    contrib = m.get("contributes") if isinstance(m.get("contributes"), dict) else {}
    return {
        "rank": row["rank"], "stratum": row["stratum"], "name": row["frame_name"],
        "class": row["result"]["class"],
        "version": meta.get("version"), "timestamp": meta.get("timestamp"),
        "target_platform": meta.get("targetPlatform"),
        "pre_release": meta.get("preRelease"),
        "display_name": m.get("displayName"), "description": (m.get("description") or "")[:300],
        "categories": m.get("categories"), "main": m.get("main"), "browser": m.get("browser"),
        "activation_events": (m.get("activationEvents") or [])[:6],
        "contributes_keys": sorted(contrib.keys()),
        "extension_pack": m.get("extensionPack"),
        "capabilities": m.get("capabilities"),
        "engines": m.get("engines"),
        "result_flags": {k: row["result"].get(k) for k in (
            "code_bearing", "web_only", "invalid_declaration", "extension_pack_only")},
    }


def main():
    rows = [json.loads(l) for l in (ROOT / "data" / "main_snapshot.jsonl").open()]
    rng = random.Random(7802)
    truly = [r for r in rows if r["result"]["class"] == "truly_unresolved"]
    declared = [r for r in rows if r["result"]["class"] in DECLARED]
    codeless = [r for r in rows if r["result"]["class"] == "codeless"]
    picks = {
        "truly_unresolved": rng.sample(truly, min(40, len(truly))),
        "declared": rng.sample(declared, min(20, len(declared))),
        "codeless": rng.sample(codeless, min(20, len(codeless))),
    }
    out = {"seed": 7802,
           "pool_sizes": {"truly_unresolved": len(truly), "declared": len(declared),
                          "codeless": len(codeless)},
           "cases": {k: [digest(r) for r in sorted(v, key=lambda x: x["rank"])]
                     for k, v in picks.items()}}
    (ROOT / "data" / "audit_cases.json").write_text(json.dumps(out, indent=1))
    print({k: len(v) for k, v in picks.items()}, out["pool_sizes"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
