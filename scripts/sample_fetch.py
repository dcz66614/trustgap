#!/usr/bin/env python3
"""Draw a stratified sample from data/frame.json and fetch Open VSX latest
metadata + manifest for each sampled extension, storing a SHA-256 snapshot.

Usage:
  sample_fetch.py pilot   # 48 = 12/stratum, seed 7801
  sample_fetch.py main    # 550 = census 1-100 + 150/stratum, seed 20261224

Rate <= 2 req/s (shared limiter). HTTP 429 stops the run immediately and is
reported; partial snapshot is kept with a .partial marker in the log.
Per-extension fetch failures (404 etc.) become fetch_error rows, disclosed.
"""
import hashlib
import json
import random
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from trust_gap.core import classify  # noqa: E402
from trust_gap.fetch import FetchError, RateLimiter, fetch_manifest, fetch_metadata, parse_extension_id  # noqa: E402

STRATA = [("S1", 1, 100), ("S2", 101, 1000), ("S3", 1001, 5000), ("S4", 5001, 15000)]


def draw(frame, mode):
    by_rank = {f["rank"]: f for f in frame}
    if mode == "pilot":
        rng = random.Random(7801)
        picks = []
        for sname, lo, hi in STRATA:
            ranks = rng.sample(range(lo, hi + 1), 12)
            picks += [(sname, by_rank[r]) for r in sorted(ranks)]
        return picks, 7801
    rng = random.Random(20261224)
    picks = [("S1", by_rank[r]) for r in range(1, 101)]
    for sname, lo, hi in STRATA[1:]:
        ranks = rng.sample(range(lo, hi + 1), 150)
        picks += [(sname, by_rank[r]) for r in sorted(ranks)]
    return picks, 20261224


def main():
    mode = sys.argv[1] if len(sys.argv) in (2,) and sys.argv[1] in ("pilot", "main") else None
    if not mode:
        print(__doc__)
        return 2
    frame_doc = json.loads((ROOT / "data" / "frame.json").read_text())
    frame = frame_doc["frame"]
    assert len(frame) == 15000, len(frame)
    picks, seed = draw(frame, mode)
    sample = [{"stratum": s, "rank": f["rank"], "name": f["name"],
               "frame_downloads": f["downloads"]} for s, f in picks]
    (ROOT / "data" / f"{mode}_sample.json").write_text(json.dumps(
        {"mode": mode, "seed": seed, "n": len(sample), "sample": sample}, indent=1))

    limiter = RateLimiter(0.5)
    out_path = ROOT / "data" / f"{mode}_snapshot.jsonl"
    counts = {}
    with out_path.open("w") as fh:
        for i, (sname, f) in enumerate(picks, 1):
            row = {"stratum": sname, "rank": f["rank"], "frame_name": f["name"],
                   "frame_downloads": f["downloads"],
                   "fetched_at": datetime.now(timezone.utc).isoformat()}
            try:
                ns, name = parse_extension_id(f["name"])
                meta, meta_raw = fetch_metadata(ns, name, limiter=limiter)
                row["metadata"] = {k: meta.get(k) for k in (
                    "namespace", "name", "version", "targetPlatform", "preRelease",
                    "deprecated", "downloadCount", "timestamp", "versionAlias",
                    "publishedWithTrustedPublishing", "verified", "categories",
                    "extensionKind", "allVersions")}
                row["metadata_sha256"] = hashlib.sha256(meta_raw).hexdigest()
                row["manifest_url"] = (meta.get("files") or {}).get("manifest")
                manifest, man_raw = fetch_manifest(meta, limiter=limiter)
                row["manifest"] = manifest
                row["manifest_sha256"] = hashlib.sha256(man_raw).hexdigest()
                row["result"] = classify(manifest, meta)
            except FetchError as e:
                if e.status == 429:
                    print(f"STOP: HTTP 429 at {i}/{len(picks)} {f['name']}", file=sys.stderr)
                    fh.write(json.dumps(row | {"error": str(e), "status": 429}) + "\n")
                    return 3
                row["error"] = str(e)
                row["status"] = e.status
                row["result"] = classify(None, {})
            except ValueError as e:
                row["error"] = f"bad frame name: {e}"
                row["result"] = classify(None, {})
            counts[row["result"]["class"]] = counts.get(row["result"]["class"], 0) + 1
            fh.write(json.dumps(row) + "\n")
            fh.flush()
            if i % 50 == 0 or i == len(picks):
                print(f"{i}/{len(picks)} {counts}", flush=True)
    print("DONE", mode, counts)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
