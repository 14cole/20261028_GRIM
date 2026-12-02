"""Keep only the scalar measurements from the main and candidate workflow logs."""
import argparse
import json
from pathlib import Path
import re


def collect(path):
    result = {}
    for line in path.read_text(encoding="utf-8-sig", errors="replace").splitlines():
        match = re.match(r"(numerical(?: \([^)]*\))?)\s+.*?Z (HOST|MEASUREMENT|SOLVER|FIELD_ERRORS|CERTIFIED_OUTCOME|DISPATCH_OUTCOME) (.+)$", line)
        if not match:
            continue
        label, kind, payload = match.groups()
        report = result.setdefault(label, {"methods": {}, "errors": {}, "outcomes": []})
        if kind == "HOST":
            report["host"] = json.loads(payload)
        elif kind == "MEASUREMENT":
            data = json.loads(payload)
            report["methods"].setdefault(data["label"], {})["process"] = data
        elif kind == "SOLVER":
            method, record = payload.split(" ", 1)
            report["methods"].setdefault(method, {})["solver"] = json.loads(record)
        elif kind == "FIELD_ERRORS":
            comparison, record = payload.split(" ", 1)
            report["errors"][comparison] = json.loads(record)
        else:
            report["outcomes"].append(payload)
    assert result
    for case, data in result.items():
        assert data.get("host") and len(data["methods"]) == 2, case
        print(case, [(name, run["process"]["fresh_wall_s"], run.get("solver", {}).get("status"),
                      run.get("solver", {}).get("backend"), run.get("solver", {}).get("panels"))
                     for name, run in data["methods"].items()], data["errors"])
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("main_log", type=Path)
    parser.add_argument("candidate_log", type=Path)
    parser.add_argument("final_log", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--strips-log", type=Path, help="complete Actions log for the disconnected strips")
    args = parser.parse_args()
    report = {
        "main_product": "043e9c8ad97cc63ad45bbcf2dc9612b05ff69bd0",
        "main_workflow_id": 46975796204,
        "main": collect(args.main_log),
        "candidate_product": "004da15efba178cacf3f1f9a0f9e076476109e88",
        "candidate_workflow_id": 46977101282,
        "candidate": collect(args.candidate_log),
        "final_product": "ca0efd96b43e724b633ad1d363b55e269fa03cfd",
        "final_workflow_id": 46977999570,
        "final": collect(args.final_log),
    }
    if args.strips_log:
        report["strips_workflow_id"] = 46978953163
        report["strips"] = collect(args.strips_log)
    args.output.write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
