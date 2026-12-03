"""Retain the original score.py table and the fresh scalar assertions from completed Actions logs."""
import argparse
import json
from pathlib import Path
import re


def collect(path):
    jobs = {}
    for line in path.read_text(encoding="utf-8-sig", errors="replace").splitlines():
        match = re.match(r"(\S+ \([^)]*\))\s+(.*?)\s+(?:\d{4}-\d{2}-\d{2}T\S+Z) (.*)", line)
        if not match:
            continue
        job, step, msg = match.groups()
        d = jobs.setdefault(job, {"native": {}, "fresh": {}, "original_score_rows": [], "windows_workers": []})
        if msg.startswith("HOST {"):
            d["host"] = json.loads(msg[5:])
        elif msg.startswith("NATIVE "):
            _, filename, checksum = msg.split()
            d["native"][filename] = checksum
        elif msg.startswith("SCORED "):
            _, name, payload = msg.split(" ", 2)
            d["fresh"][name] = json.loads(payload)
        elif re.match(r"^(?:control|ring|spiral)_[a-z\d_]+\s+(?:sequential|parallel/\d+)", msg):
            d["original_score_rows"].append(msg)
        elif msg.startswith("WINDOWS_REPLAY {"):
            d["windows_workers"].append(json.loads(msg.split(" ",1)[1]))
        elif msg.startswith("FRESH_WINDOWS_MATCH "):
            d["windows_fields_change"] = json.loads(msg.split(" ",1)[1])
        elif step.startswith("Run unmodified published witness") and '"outcome":' in msg:
            d.setdefault("literal_windows_outcomes",[]).append(json.loads("{"+msg.strip().rstrip(",")+"}")["outcome"])
        elif re.match(r"^Ran \d+ tests in ", msg):
            d["full_suite"] = msg
    return jobs


if __name__=="__main__":
    p = argparse.ArgumentParser()
    p.add_argument("linux_log",type=Path); p.add_argument("windows_log",type=Path)
    p.add_argument("output",type=Path)
    args = p.parse_args()
    linux, windows = collect(args.linux_log), collect(args.windows_log)
    assert len(linux)==3 and len(windows)==2
    assert [len(linux["sweeps ("+g+")"]["fresh"]) for g in ("ring","spiral","control2")]==[6,5,5]
    assert all(r["original_score_rows"] and r["host"] and len(r["native"])==3 for r in linux.values())
    assert len(windows["windows (control2)"]["fresh"])==5 and len(windows["windows (ring)"]["windows_workers"])==2
    args.output.write_text(json.dumps(dict(linux_run=47027389308, windows_run=47028736400,
        linux=linux, windows=windows),indent=2)+"\n")
