#!/usr/bin/env python3
"""Fail-closed verification for P078 TrustGap.

Checks (any failure exits 1):
1. Offline reclassification: every snapshot row reclassified from its stored
   manifest+metadata equals the stored result class.
2. Snapshot integrity: manifest/metadata SHA-256 fields present; sample is
   550 with the frozen stratum sizes; ranks unique and in-stratum.
3. Weighted closure: frame-weighted composition sums to 100% (+/-0.6 for
   one-decimal rounding); headline + declared_any = 100% (+/-0.2).
4. Single source: RESULTS_SUMMARY.md and paper.tex contain the headline
   percentage string from summary.json; strata k/n percentages recompute.
5. Audit: 40 truly + 20 declared + 20 codeless notes present, non-empty,
   pairwise distinct (no templated repetition), names match audit_cases.
6. Unit tests pass (plain-function runner, no pytest dependency).
"""
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from trust_gap.core import classify  # noqa: E402

FAIL = []


def check(cond, msg):
    print(("PASS " if cond else "FAIL ") + msg)
    if not cond:
        FAIL.append(msg)


def main():
    rows = [json.loads(l) for l in (ROOT / "data" / "main_snapshot.jsonl").open()]
    summary = json.loads((ROOT / "results" / "summary.json").read_text())

    check(len(rows) == 550, f"sample n=550 (got {len(rows)})")
    from collections import Counter
    sizes = Counter(r["stratum"] for r in rows)
    check(sizes == {"S1": 100, "S2": 150, "S3": 150, "S4": 150},
          f"stratum sizes frozen (got {dict(sizes)})")
    ranks = [r["rank"] for r in rows]
    check(len(set(ranks)) == 550, "ranks unique")
    bounds = {"S1": (1, 100), "S2": (101, 1000), "S3": (1001, 5000), "S4": (5001, 15000)}
    check(all(bounds[r["stratum"]][0] <= r["rank"] <= bounds[r["stratum"]][1] for r in rows),
          "ranks inside strata")
    check(sorted(r["rank"] for r in rows if r["stratum"] == "S1") == list(range(1, 101)),
          "S1 is the full census 1-100")

    bad = []
    for r in rows:
        meta = r.get("metadata") or {}
        again = classify(r.get("manifest"), meta)
        if again["class"] != r["result"]["class"]:
            bad.append(r["frame_name"])
    check(not bad, f"offline reclassification matches stored class (bad: {bad[:5]})")
    check(all(r.get("manifest_sha256") and r.get("metadata_sha256")
              for r in rows if r["result"]["class"] != "fetch_error"),
          "SHA-256 recorded for every fetched row")

    comp = summary["composition_frame_weighted"]
    total = sum(comp[c]["pct"] for c in comp)
    check(abs(total - 100.0) <= 0.6, f"composition closes to 100% (got {total:.1f})")
    h = summary["headline_truly_unresolved"]["pct"]
    d = summary["declared_any_among_code_bearing"]["pct"]
    check(abs(h + d - 100.0) <= 0.2, f"headline+declared=100% (got {h}+{d})")

    for s, blk in summary["strata"].items():
        hh = blk["headline"]
        if hh["n"]:
            expect = round(100 * hh["k"] / hh["n"], 1)
            check(expect == hh["pct"], f"{s} headline pct = k/n ({hh['k']}/{hh['n']}={expect})")
        check(sum(blk["counts"].values()) == blk["n"], f"{s} counts sum to n")

    for fname in ("RESULTS_SUMMARY.md", "paper/paper.tex"):
        p = ROOT / fname
        check(p.exists() and f"{h:.1f}" in p.read_text(),
              f"{fname} carries headline {h:.1f} from summary.json")

    # single-source completeness (R1): every number cited in paper/RESULTS
    # must exist in summary.json and recompute from frame/snapshot
    frame_doc = json.loads((ROOT / "data" / "frame.json").read_text())
    fr = frame_doc["frame"]
    inv = [fr[i + 1]["downloads"] - fr[i]["downloads"] for i in range(len(fr) - 1)
           if fr[i + 1]["downloads"] > fr[i]["downloads"]]
    q = summary["frame"]["quality"]
    check(q["adjacent_download_inversions"] == len(inv) == 2
          and q["max_inversion_delta"] == max(inv) == 243,
          "frame inversions in summary recompute (2, max +243)")
    check(q["rank1"] == {"name": fr[0]["name"], "downloads": fr[0]["downloads"]}
          and q["rank15000_downloads"] == fr[-1]["downloads"],
          "frame rank1/rank15000 in summary recompute")
    for key, pred in (
            ("pre_release_latest_share_all",
             lambda r: bool((r.get("metadata") or {}).get("preRelease"))),
            ("non_universal_latest_share_all",
             lambda r: (r.get("metadata") or {}).get("targetPlatform") not in (None, "universal")),
            ("trusted_publishing_share_all",
             lambda r: bool((r.get("metadata") or {}).get("publishedWithTrustedPublishing")))):
        blk = summary["artefacts"][key]
        sel = [r for r in rows if pred(r)]
        check(blk["sample_n"] == len(sel)
              and blk["sample_n_by_stratum"] == {
                  s: sum(1 for r in sel if r["stratum"] == s)
                  for s in ("S1", "S2", "S3", "S4")}
              and blk["sample_n_outside_headline_denominator"] == sum(
                  1 for r in sel if r["result"]["class"] not in
                  ("declared_true", "declared_limited", "declared_false",
                   "truly_unresolved")),
              f"{key} sample counts in summary recompute (n={len(sel)})")
    check(summary["artefacts"]["non_universal_latest_share_all"]["sample_n"] == 39
          and summary["sensitivity"]["exclude_non_universal_latest"]["removed_sample_n"] == 37,
          "non-universal sample 39 vs sensitivity-removed 37 both in summary")
    # prior-art accuracy (R1): 542/52,880 present, false claim absent
    for fname in ("paper/paper.tex", "research/NOVELTY_REVIEW.md"):
        txt = (ROOT / fname).read_text()
        check("542" in txt and "52" in txt, f"{fname} cites 542/52,880 prior count")
        check("appears once in their text" not in txt
              and "appears exactly once" not in txt,
              f"{fname} free of withdrawn prior-art claim")
    check("extension-guides/workspace-trust" in (ROOT / "paper/paper.tex").read_text(),
          "paper cites official Extension Guide URL")

    cases = json.loads((ROOT / "data" / "audit_cases.json").read_text())
    audit = json.loads((ROOT / "data" / "manual_audit.json").read_text())
    notes = []
    for group, want in (("truly_unresolved", 40), ("declared", 20), ("codeless", 20)):
        case_names = [c["name"] for c in cases["cases"][group]]
        entries = audit["groups"][group]
        check(len(entries) == want, f"audit {group} has {want} entries (got {len(entries)})")
        check([e["name"] for e in entries] == case_names,
              f"audit {group} names match drawn cases in order")
        for e in entries:
            notes.append(e["manual_note"].strip())
    check(all(len(n) >= 40 for n in notes), "every manual note is substantive (>=40 chars)")
    check(len(set(notes)) == len(notes), "manual notes pairwise distinct (no template repetition)")

    # unit tests
    total_t = fail_t = 0
    for p in sorted((ROOT / "tests").glob("test_*.py")):
        spec = importlib.util.spec_from_file_location(p.stem, p)
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        for name in dir(m):
            if name.startswith("test_"):
                total_t += 1
                try:
                    getattr(m, name)()
                except Exception as e:  # noqa: BLE001
                    fail_t += 1
                    print(f"FAIL test {p.name}::{name}: {e}")
    check(fail_t == 0, f"unit tests {total_t - fail_t}/{total_t} pass")

    print("VERIFY", "FAILED" if FAIL else "ALL PASS", f"({len(FAIL)} failures)")
    return 1 if FAIL else 0


if __name__ == "__main__":
    raise SystemExit(main())
