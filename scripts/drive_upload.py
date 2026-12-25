#!/usr/bin/env python3
"""Upload P078 deliverables to Drive and MD5-verify each readback."""
import hashlib
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CLI = "/opt/hatch/bin/hatch_gws_cli"
FOLDER = "1KDkqUXUJqXFHaW_R_uY5H8CVoreuPM8j"       # P078-trustgap
REVIEW = "1SDJJMesnBNam6qLhqEKyLXRnm004Y75Q"       # final-review-r1

ROOT_FILES = ["release/P078_RELEASE.zip", "README.md", "RESULTS_SUMMARY.md",
              "SPEC_FREEZE.md", "UNIT_TEST_REPORT.md", "research/NOVELTY_REVIEW.md",
              "results/summary.json", "paper/paper.pdf", "paper/paper.tex"]
REVIEW_FILES = ["BRIEF.md", "paper.pdf", "paper.tex", "RESULTS_SUMMARY.md",
                "summary.json", "SPEC_FREEZE.md", "NOVELTY_REVIEW.md",
                "UNIT_TEST_REPORT.md", "core.py", "cli.py", "fetch.py"]


def run(args):
    r = subprocess.run([CLI] + args, capture_output=True, text=True, timeout=300)
    if r.returncode != 0:
        raise RuntimeError(f"{args[:3]} failed: {r.stdout[-500:]} {r.stderr[-500:]}")
    return json.loads(r.stdout)


def upload(path, parent):
    out = run(["drive", "+upload", str(path), "--parent", parent,
               "--name", path.name])
    fid = out.get("id") or (out.get("file") or {}).get("id")
    if not fid:
        raise RuntimeError(f"no id in upload response for {path}: {out}")
    meta = run(["drive", "files", "get", "--params",
                json.dumps({"fileId": fid, "fields": "id,name,md5Checksum,size,parents"})])
    local_md5 = hashlib.md5(path.read_bytes()).hexdigest()
    ok = meta.get("md5Checksum") == local_md5
    print(f"{'OK ' if ok else 'BAD'} {path.name} id={fid} md5={local_md5}")
    return {"name": path.name, "id": fid, "md5": local_md5,
            "drive_md5": meta.get("md5Checksum"), "match": ok,
            "size": path.stat().st_size}


def main():
    record = {"folder_id": FOLDER, "review_folder_id": REVIEW, "root": [], "review": []}
    for rel in ROOT_FILES:
        record["root"].append(upload(ROOT / rel, FOLDER))
    for name in REVIEW_FILES:
        record["review"].append(upload(ROOT / "handoff" / "final-review-r1" / name, REVIEW))
    (ROOT / "drive" / "readback.json").write_text(json.dumps(record, indent=1))
    bad = [e for e in record["root"] + record["review"] if not e["match"]]
    print("uploads", len(record["root"]) + len(record["review"]), "mismatches", len(bad))
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
