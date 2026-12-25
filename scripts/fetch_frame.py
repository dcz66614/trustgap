#!/usr/bin/env python3
"""Fetch the ecosyste.ms open-vsx.org frame: top 15,000 by downloads desc.

per_page is capped at 1000 by the API (per_page=1001 returns 1000 items,
verified 2026-12-24), so 15 pages. Descriptive User-Agent on every request
(the API blocks anonymous default agents). 429 stops the run.
"""
import json
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
UA = "TrustGapResearch/0.1 (P078 Open VSX Workspace Trust declaration measurement)"
TARGET = 15000
PER_PAGE = 1000


def main():
    rows = []
    pages = []
    for page in range(1, TARGET // PER_PAGE + 1):
        url = ("https://packages.ecosyste.ms/api/v1/registries/open-vsx.org/"
               f"packages?sort=downloads&order=desc&per_page={PER_PAGE}&page={page}")
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=90) as r:
                data = json.load(r)
                pages.append({"page": page, "items": len(data),
                              "rate_remaining": r.headers.get("x-ratelimit-remaining")})
        except urllib.error.HTTPError as e:
            print(f"STOP: HTTP {e.code} on page {page}", file=sys.stderr)
            return 2
        rows.extend(data)
        print(f"page {page}: {len(data)} rows, total {len(rows)}", flush=True)
        time.sleep(0.5)
    frame = []
    seen = set()
    dups = 0
    for i, x in enumerate(rows[:TARGET], start=1):
        name = x.get("name") or ""
        if name.lower() in seen:
            dups += 1
        seen.add(name.lower())
        frame.append({
            "rank": i,
            "name": name,
            "downloads": x.get("downloads"),
            "latest_release_number": x.get("latest_release_number"),
            "latest_release_published_at": x.get("latest_release_published_at"),
            "status": x.get("status"),
        })
    downloads = [f["downloads"] for f in frame if isinstance(f["downloads"], (int, float))]
    monotone = all(downloads[i] >= downloads[i + 1] for i in range(len(downloads) - 1))
    out = {
        "source": "ecosyste.ms packages API, registry open-vsx.org, sort=downloads&order=desc",
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        "per_page": PER_PAGE,
        "per_page_cap_note": "per_page=1001 returned 1000 items (cap 1000), verified 2026-12-24",
        "target": TARGET,
        "frame_size": len(frame),
        "duplicates_case_insensitive": dups,
        "downloads_monotone_nonincreasing": monotone,
        "pages": pages,
        "frame": frame,
    }
    (ROOT / "data" / "frame.json").write_text(json.dumps(out, indent=1))
    print(f"frame_size={len(frame)} dups={dups} monotone={monotone}")
    print("rank1", frame[0], "\nrank15000", frame[-1])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
