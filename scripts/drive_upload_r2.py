#!/usr/bin/env python3
"""Upload P078 R2 revision: root files + final-review-r2 folder, MD5 readback."""
import hashlib, json, subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
CLI="/opt/hatch/bin/hatch_gws_cli"
FOLDER="1KDkqUXUJqXFHaW_R_uY5H8CVoreuPM8j"
ROOT_FILES=["release/P078_RELEASE.zip","release/RELEASE_INFO.txt","README.md","RESULTS_SUMMARY.md","SPEC_FREEZE.md","UNIT_TEST_REPORT.md","research/NOVELTY_REVIEW.md","results/summary.json","paper/paper.pdf","paper/paper.tex"]
REVIEW_FILES=["BRIEF.md","paper.pdf","paper.tex","RESULTS_SUMMARY.md","summary.json","SPEC_FREEZE.md","NOVELTY_REVIEW.md","UNIT_TEST_REPORT.md","core.py","cli.py","fetch.py"]
def run(args):
    r=subprocess.run([CLI,"drive"]+args,capture_output=True,text=True,timeout=300)
    if r.returncode!=0: raise RuntimeError(f"{args[:3]} failed: {r.stdout[-500:]} {r.stderr[-500:]}")
    return json.loads(r.stdout)
def find_folder(name,parent):
    q=f"name = '{name}' and '{parent}' in parents and mimeType = 'application/vnd.google-apps.folder' and trashed=false"
    out=run(["files","list","--params",json.dumps({"q":q,"pageSize":10,"fields":"files(id,name)"})])
    f=out.get("files",[]); return f[0]["id"] if f else None
def make_folder(name,parent):
    e=find_folder(name,parent)
    if e: return e
    out=run(["files","create","--params",json.dumps({"ignoreDefaultVisibility":True}),
             "--json",json.dumps({"name":name,"mimeType":"application/vnd.google-apps.folder","parents":[parent]})])
    return out["id"]
def upload(path,parent):
    out=run(["+upload",str(path),"--parent",parent,"--name",path.name])
    fid=out.get("id") or (out.get("file") or {}).get("id")
    meta=run(["files","get","--params",json.dumps({"fileId":fid,"fields":"id,name,md5Checksum,size,parents"})])
    local=hashlib.md5(path.read_bytes()).hexdigest()
    ok=meta.get("md5Checksum")==local
    print(f"{'OK ' if ok else 'BAD'} {path.name} id={fid} md5={local}")
    return {"name":path.name,"id":fid,"md5":local,"drive_md5":meta.get("md5Checksum"),"match":ok,"size":path.stat().st_size}
def main():
    review=make_folder("final-review-r2",FOLDER)
    record={"folder_id":FOLDER,"review_r2_folder_id":review,"root":[],"review_r2":[]}
    for rel in ROOT_FILES: record["root"].append(upload(ROOT/rel,FOLDER))
    for name in REVIEW_FILES: record["review_r2"].append(upload(ROOT/"handoff"/"final-review-r2"/name,review))
    (ROOT/"drive"/"readback_r2.json").write_text(json.dumps(record,indent=1))
    bad=[e for e in record["root"]+record["review_r2"] if not e["match"]]
    print("review_r2 folder",review,"uploads",len(record["root"])+len(record["review_r2"]),"mismatches",len(bad))
    return 1 if bad else 0
if __name__=="__main__": raise SystemExit(main())
