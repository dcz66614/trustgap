#!/usr/bin/env python3
"""Pre-registered sensitivities. Filter conditions are hard-coded here and
unit-tested in tests/test_sensitivity.py -- each filter states exactly which
rows it removes, so a label can never drift from its predicate.

Base headline denominator: class in declared_* or truly_unresolved
(code-bearing, non-deprecated, fetched). Each sensitivity recomputes the
frame-weighted headline after removing the named rows from BOTH numerator
and denominator (never relabelling them).
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from analyze import STRATA, ratio_block  # noqa: E402

DECLARED = ("declared_true", "declared_limited", "declared_false")


def in_denominator(row):
    return row["result"]["class"] in DECLARED + ("truly_unresolved",)


# --- hard-coded exclusion predicates (True = remove the row) ---------------
def exclude_pre_release_latest(row):
    """Remove rows whose registry-resolved latest is a pre-release build."""
    return (row.get("metadata") or {}).get("preRelease") is True


def exclude_non_universal_latest(row):
    """Remove rows whose latest resolved to a non-universal platform build."""
    tp = (row.get("metadata") or {}).get("targetPlatform")
    return tp is not None and tp != "universal"


def exclude_invalid_declaration(row):
    """Remove truly_unresolved rows whose declaration was present but invalid."""
    return bool(row["result"].get("invalid_declaration"))


def exclude_extension_pack(row):
    """Remove code-bearing rows that also ship an extensionPack."""
    return bool(row["result"].get("extension_pack"))


def exclude_web_only(row):
    """Remove web-only rows (browser entry, no main)."""
    return bool(row["result"].get("web_only"))


def exclude_vscode_namespace(row):
    """Remove rows in the vscode namespace (built-in-style extensions)."""
    return row["frame_name"].split("/")[0].lower() == "vscode"


def exclude_stale_latest(row, max_age_days=730):
    """Remove rows whose latest version is older than max_age_days at fetch."""
    from datetime import datetime
    ts = (row.get("metadata") or {}).get("timestamp")
    fetched = row.get("fetched_at")
    if not ts or not fetched:
        return False
    try:
        t = datetime.fromisoformat(ts.replace("Z", "+00:00"))
        f = datetime.fromisoformat(fetched.replace("Z", "+00:00"))
    except ValueError:
        return False
    return (f - t).days > max_age_days


FILTERS = {
    "exclude_pre_release_latest": exclude_pre_release_latest,
    "exclude_non_universal_latest": exclude_non_universal_latest,
    "exclude_invalid_declaration": exclude_invalid_declaration,
    "exclude_extension_pack": exclude_extension_pack,
    "exclude_web_only": exclude_web_only,
    "exclude_vscode_namespace": exclude_vscode_namespace,
    "exclude_stale_latest_over_2y": exclude_stale_latest,
}


def headline_with(rows, exclude_fn=None):
    # Keep every sampled row in its stratum; exclusion only zeroes the
    # numerator/denominator indicators, so stratum weights stay N_h/n_h.
    by = {sname: [r for r in rows if r["stratum"] == sname] for sname, *_ in STRATA}
    removed = sum(1 for r in rows if in_denominator(r)
                  and exclude_fn is not None and exclude_fn(r))
    kept = sum(1 for r in rows if in_denominator(r)) - removed
    def den(r):
        return in_denominator(r) and not (exclude_fn is not None and exclude_fn(r))
    block = ratio_block(by, lambda r: den(r) and r["result"]["class"] == "truly_unresolved",
                        den)
    block["denominator_sample_n"] = kept
    block["removed_sample_n"] = removed
    return block


def main():
    rows = [json.loads(l) for l in (ROOT / "data" / "main_snapshot.jsonl").open()]
    out = {"base": headline_with(rows)}
    for name, fn in FILTERS.items():
        out[name] = headline_with(rows, fn)
    # deprecated / codeless / fetch_error are already outside the denominator;
    # state their sample counts so the exclusion is auditable, not implied.
    from collections import Counter
    out["outside_denominator_sample_counts"] = dict(Counter(
        r["result"]["class"] for r in rows if not in_denominator(r)))
    (ROOT / "data" / "sensitivity.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
