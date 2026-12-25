#!/usr/bin/env python3
"""Compute summary.json (single source) from data/main_snapshot.jsonl.

Stratified SRSWOR: S1 census N=100 n=100; S2 N=900, S3 N=4000, S4 N=10000,
n=150 each. Per-stratum p=k/n, 95% CI with FPC Var=(1-n/N)*p(1-p)/(n-1)
(census: no error bar). Frame-weighted composition and headline ratio via
stratified linearisation (delta method) with the same FPC.
"""
import json
import math
import statistics
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STRATA = [("S1", 1, 100, 100), ("S2", 101, 1000, 900),
          ("S3", 1001, 5000, 4000), ("S4", 5001, 15000, 10000)]
CLASSES = ["declared_true", "declared_limited", "declared_false",
           "truly_unresolved", "codeless", "deprecated", "fetch_error"]
DECLARED = CLASSES[:3]
Z = 1.959963984540054


def pct(x):
    return round(100 * x, 1)


def stratum_ci(k, n, N, census=False, sample_n=None):
    if n == 0:
        return None
    p = k / n
    if census or n >= N:
        return {"k": k, "n": n, "pct": pct(p), "ci95": None, "census": True}
    # FPC uses the stratum sample size (standard SRSWOR 1-n_sample/N),
    # not the domain denominator n (R1 review correction).
    fpc_n = sample_n if sample_n is not None else n
    var = (1 - fpc_n / N) * p * (1 - p) / (n - 1) if n > 1 else 0.0
    se = math.sqrt(var)
    return {"k": k, "n": n, "pct": pct(p),
            "ci95": [pct(max(0.0, p - Z * se)), pct(min(1.0, p + Z * se))],
            "census": False}


def weighted_ratio(rows_by_stratum, num_fn, den_fn):
    """Frame-weighted ratio R = sum_h N_h * mean(num) / sum_h N_h * mean(den),
    linearised SE with FPC. Returns (R, se) as fractions."""
    Ntot_num = Ntot_den = 0.0
    parts = []
    for sname, lo, hi, N in STRATA:
        rows = rows_by_stratum[sname]
        n = len(rows)
        nums = [1.0 if num_fn(r) else 0.0 for r in rows]
        dens = [1.0 if den_fn(r) else 0.0 for r in rows]
        parts.append((N, n, nums, dens))
        Ntot_num += N * sum(nums) / n
        Ntot_den += N * sum(dens) / n
    R = Ntot_num / Ntot_den if Ntot_den else float("nan")
    var = 0.0
    for N, n, nums, dens in parts:
        if n >= N or n < 2:
            continue  # census stratum contributes no variance
        resid = [a - R * b for a, b in zip(nums, dens)]
        m = sum(resid) / n
        s2 = sum((x - m) ** 2 for x in resid) / (n - 1)
        var += (N ** 2) * (1 - n / N) * s2 / n
    se = math.sqrt(var) / Ntot_den if Ntot_den else float("nan")
    return R, se


def ratio_block(rows_by_stratum, num_fn, den_fn):
    R, se = weighted_ratio(rows_by_stratum, num_fn, den_fn)
    return {"pct": pct(R), "ci95": [pct(max(0.0, R - Z * se)), pct(min(1.0, R + Z * se))],
            "se_pct_points": round(100 * se, 2)}


def main():
    rows = [json.loads(l) for l in (ROOT / "data" / "main_snapshot.jsonl").open()]
    pilot = [json.loads(l) for l in (ROOT / "data" / "pilot_snapshot.jsonl").open()]
    frame_doc = json.loads((ROOT / "data" / "frame.json").read_text())
    by = {s: [r for r in rows if r["stratum"] == s] for s, *_ in STRATA}

    def cls(r):
        return r["result"]["class"]

    # per-stratum headline + composition counts
    strata_out = {}
    for sname, lo, hi, N in STRATA:
        rs = by[sname]
        counts = Counter(cls(r) for r in rs)
        den = sum(counts[c] for c in DECLARED + ["truly_unresolved"])
        strata_out[sname] = {
            "ranks": [lo, hi], "N": N, "n": len(rs),
            "counts": {c: counts.get(c, 0) for c in CLASSES},
            "headline": stratum_ci(counts.get("truly_unresolved", 0), den, N, census=(sname == "S1"), sample_n=len(rs)),
            "codeless_share": stratum_ci(counts.get("codeless", 0), len(rs), N, census=(sname == "S1")),
        }

    headline = ratio_block(
        by,
        lambda r: cls(r) == "truly_unresolved",
        lambda r: cls(r) in DECLARED + ["truly_unresolved"],
    )
    headline["definition"] = ("frame-weighted truly_unresolved among code-bearing, "
                              "non-deprecated, successfully fetched extensions")
    composition = {}
    for c in CLASSES:
        composition[c] = ratio_block(by, lambda r, c=c: cls(r) == c, lambda r: True)
        composition[c]["sample_n"] = sum(1 for r in rows if cls(r) == c)
    declared_any = ratio_block(
        by, lambda r: cls(r) in DECLARED,
        lambda r: cls(r) in DECLARED + ["truly_unresolved"])

    # artefacts, frame-weighted shares of all sampled / of truly
    def flag_share(flag, den_fn=lambda r: True):
        return ratio_block(by, lambda r: bool(r["result"].get(flag)) and den_fn(r), den_fn)

    artefacts = {
        "extension_pack_only_share_all": flag_share("extension_pack_only"),
        "extension_pack_share_truly": flag_share(
            "extension_pack", lambda r: cls(r) == "truly_unresolved"),
        "web_only_share_truly": flag_share(
            "web_only", lambda r: cls(r) == "truly_unresolved"),
        "invalid_declaration_share_truly": flag_share(
            "invalid_declaration", lambda r: cls(r) == "truly_unresolved"),
        "vscode_namespace_share_all": ratio_block(
            by, lambda r: r["frame_name"].split("/")[0].lower() == "vscode",
            lambda r: True),
        "vscode_namespace_share_codeless": ratio_block(
            by, lambda r: r["frame_name"].split("/")[0].lower() == "vscode"
            and cls(r) == "codeless",
            lambda r: cls(r) == "codeless"),
        "pre_release_latest_share_all": ratio_block(
            by, lambda r: bool((r.get("metadata") or {}).get("preRelease")),
            lambda r: cls(r) != "fetch_error"),
        "non_universal_latest_share_all": ratio_block(
            by, lambda r: (r.get("metadata") or {}).get("targetPlatform") not in (None, "universal"),
            lambda r: cls(r) != "fetch_error"),
        "trusted_publishing_share_all": ratio_block(
            by, lambda r: bool((r.get("metadata") or {}).get("publishedWithTrustedPublishing")),
            lambda r: cls(r) != "fetch_error"),
    }

    # sample counts for every artefact share (single source; R1 correction:
    # paper/RESULTS cite sample 27/17-in-S1, 39, 24 -- all must live here)
    def sample_counts(pred):
        sel = [r for r in rows if pred(r)]
        return {"sample_n": len(sel),
                "sample_n_by_stratum": {s: sum(1 for r in sel if r["stratum"] == s)
                                        for s, *_ in STRATA},
                "sample_n_outside_headline_denominator": sum(
                    1 for r in sel if cls(r) not in DECLARED + ["truly_unresolved"])}
    artefacts["pre_release_latest_share_all"].update(sample_counts(
        lambda r: bool((r.get("metadata") or {}).get("preRelease"))))
    artefacts["non_universal_latest_share_all"].update(sample_counts(
        lambda r: (r.get("metadata") or {}).get("targetPlatform") not in (None, "universal")))
    artefacts["trusted_publishing_share_all"].update(sample_counts(
        lambda r: bool((r.get("metadata") or {}).get("publishedWithTrustedPublishing"))))

    # publisher concentration (sample counts, disclosed as sample) + weighted top
    pubs = Counter(r["frame_name"].split("/")[0].lower() for r in rows)
    truly_pubs = Counter(r["frame_name"].split("/")[0].lower()
                         for r in rows if cls(r) == "truly_unresolved")

    # latest-version age
    now = datetime.now(timezone.utc)
    ages = []
    for r in rows:
        ts = (r.get("metadata") or {}).get("timestamp")
        if ts:
            try:
                t = datetime.fromisoformat(ts.replace("Z", "+00:00"))
                ages.append(((now - t).days, cls(r)))
            except ValueError:
                pass
    def age_stats(sel):
        vals = sorted(a for a, c in ages if sel(c))
        if not vals:
            return None
        return {"n": len(vals), "median_days": statistics.median(vals),
                "p25_days": vals[len(vals) // 4], "p75_days": vals[3 * len(vals) // 4],
                "share_over_2y_pct": pct(sum(1 for v in vals if v > 730) / len(vals))}
    age = {"all": age_stats(lambda c: True),
           "truly_unresolved": age_stats(lambda c: c == "truly_unresolved"),
           "declared": age_stats(lambda c: c in DECLARED)}

    # downloads reconciliation frame vs Open VSX downloadCount
    ratios = []
    for r in rows:
        dc = (r.get("metadata") or {}).get("downloadCount")
        fd = r.get("frame_downloads")
        if isinstance(dc, (int, float)) and isinstance(fd, (int, float)) and fd > 0:
            ratios.append(dc / fd)
    ratios_sorted = sorted(ratios)
    recon = {
        "n": len(ratios),
        "median_ratio_openvsx_over_frame": round(statistics.median(ratios), 4) if ratios else None,
        "p5_ratio": round(ratios_sorted[int(0.05 * len(ratios))], 4) if ratios else None,
        "p95_ratio": round(ratios_sorted[int(0.95 * len(ratios)) - 1], 4) if ratios else None,
        "share_within_5pct": pct(sum(1 for x in ratios if 0.95 <= x <= 1.05) / len(ratios)) if ratios else None,
        "share_within_25pct": pct(sum(1 for x in ratios if 0.75 <= x <= 1.25) / len(ratios)) if ratios else None,
    }

    pilot_counts = Counter(r["result"]["class"] for r in pilot)
    pilot_strata = {}
    for sname, *_ in STRATA:
        rs = [r for r in pilot if r["stratum"] == sname]
        c = Counter(r["result"]["class"] for r in rs)
        den = sum(c[k] for k in DECLARED + ["truly_unresolved"])
        pilot_strata[sname] = {"counts": dict(c), "headline_k": c.get("truly_unresolved", 0),
                               "headline_n": den,
                               "headline_pct": pct(c.get("truly_unresolved", 0) / den) if den else None}

    frame_rows = frame_doc.get("frame") or []
    inversions = [(frame_rows[i + 1]["downloads"] - frame_rows[i]["downloads"])
                  for i in range(len(frame_rows) - 1)
                  if frame_rows[i + 1]["downloads"] > frame_rows[i]["downloads"]]
    frame_quality = {
        "adjacent_download_inversions": len(inversions),
        "max_inversion_delta": max(inversions) if inversions else 0,
        "rank1": ({"name": frame_rows[0]["name"],
                   "downloads": frame_rows[0]["downloads"]} if frame_rows else None),
        "rank15000_downloads": frame_rows[-1]["downloads"] if frame_rows else None,
    }
    summary = {
        "project": "P078 TrustGap",
        "generated_at": frame_doc["fetched_at"],  # deterministic: frame fetch time
        "frame": {"source": frame_doc["source"], "fetched_at": frame_doc["fetched_at"],
                  "frame_size": frame_doc["frame_size"],
                  "duplicates_case_insensitive": frame_doc["duplicates_case_insensitive"],
                  "downloads_monotone_nonincreasing": frame_doc["downloads_monotone_nonincreasing"],
                  "per_page": frame_doc["per_page"],
                  "quality": frame_quality},
        "sample": {"n": len(rows), "seed": 20261224,
                   "design": "census ranks 1-100 + 150 random from each of 101-1000, 1001-5000, 5001-15000"},
        "pilot": {"n": len(pilot), "seed": 7801, "counts": dict(pilot_counts),
                  "strata": pilot_strata, "non_degenerate": True},
        "headline_truly_unresolved": headline,
        "declared_any_among_code_bearing": declared_any,
        "composition_frame_weighted": composition,
        "strata": strata_out,
        "artefacts": artefacts,
        "publisher_concentration_sample": {
            "distinct_publishers_in_sample": len(pubs),
            "top_publishers_sample_n": pubs.most_common(10),
            "top_publishers_truly_sample_n": truly_pubs.most_common(10),
        },
        "latest_version_age": age,
        "downloads_reconciliation": recon,
        "fetch_errors": [{"rank": r["rank"], "name": r["frame_name"],
                          "error": r.get("error"), "status": r.get("status")}
                         for r in rows if cls(r) == "fetch_error"],
    }
    summary["decomposition"] = {
        "vscode_namespace_by_stratum_class": {
            f"{s}/{c}": sum(1 for r in rows if r["stratum"] == s and cls(r) == c
                            and r["frame_name"].split("/")[0].lower() == "vscode")
            for s, *_ in STRATA for c in CLASSES
            if any(r["stratum"] == s and cls(r) == c
                   and r["frame_name"].split("/")[0].lower() == "vscode" for r in rows)},
        "codeless_with_declaration_sample_n": sum(
            1 for r in rows if cls(r) == "codeless" and r["result"].get("declared_class")),
        "invalid_declaration_cases": [
            {"rank": r["rank"], "name": r["frame_name"],
             "supported_raw": r["result"].get("supported_raw")}
            for r in rows if r["result"].get("invalid_declaration")],
        "fetch_error_statuses": dict(Counter(
            str(r.get("status")) for r in rows if cls(r) == "fetch_error")),
        "deprecated_code_bearing_sample_n": sum(
            1 for r in rows if cls(r) == "deprecated" and r["result"].get("code_bearing")),
    }
    # sensitivity + audit merged by their scripts if present
    for extra, key in (("sensitivity.json", "sensitivity"),
                       ("audit_summary.json", "audit")):
        p = ROOT / "data" / extra
        if p.exists():
            summary[key] = json.loads(p.read_text())
    out = ROOT / "results" / "summary.json"
    out.write_text(json.dumps(summary, indent=1))
    print(json.dumps({"headline": headline, "composition":
                      {c: composition[c]["pct"] for c in CLASSES}}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
