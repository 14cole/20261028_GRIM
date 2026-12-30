"""Run all external PO checks. Exit 0 requires passing the selected mode."""
import argparse
import csv
import json
import sys
import time
import unittest
from pathlib import Path
import regressions as checks


EXPECTED = {
    "Geometry.test_outline", "Geometry.test_edge", "Frequency.test_joint", "Metal.test_mixed",
    "Transform.test_turn", "Transform.test_mirror", "Transform.test_diagonals", "Transfer.test_transfer",
}


class Results(unittest.TestResult):
    def __init__(self):
        super().__init__()
        self.status = {}

    def record(self, test, status, detail=""):
        key = test.id().removeprefix("regressions.")
        self.status[key] = status
        print(f"{status:11} {key} {detail}".rstrip(), flush=True)

    def addSuccess(self,test):
        super().addSuccess(test)
        self.record(test,"PASS")

    def addFailure(self,test,err):
        super().addFailure(test,err)
        if isinstance(err[1],checks.Violation):
            self.record(test,"FAIL",str(err[1]))
        else:
            self.record(test,"BAD CONTROL",self.failures[-1][1])

    def addError(self,test,err):
        super().addError(test,err)
        self.record(test,"ERROR",self.errors[-1][1])


def status(result, baseline):
    defects = {k for k,v in result.status.items() if v=="FAIL"}
    if (result.errors or result.skipped or len(result.status)!=15 or
            any(v not in {"PASS","FAIL"} for v in result.status.values())):
        return 2, "INVALID RUN. A control, prerequisite or test failed unexpectedly."
    if baseline:
        if defects != EXPECTED:
            return 1, "BASELINE DIFFERENCE. Review " + ", ".join(sorted(defects ^ EXPECTED))
        return 0, "BASELINE MATCH. Eight known failures reproduced. Seven controls passed."
    if defects:
        return 1, f"ACCEPTANCE FAILED. {len(defects)} of {result.testsRun} tests failed."
    return 0, "ACCEPTANCE PASSED."


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline",action="store_true",help="require the known c7edff98 failure set")
    parser.add_argument("--write",type=Path,metavar="DIRECTORY",help="write observations, CSVs and figures")
    args = parser.parse_args()
    print("Application",checks.ROOT)
    start = time.perf_counter()
    result = Results()
    suite = unittest.defaultTestLoader.loadTestsFromModule(checks)
    suite.run(result)
    rc, summary = status(result,args.baseline)
    for name,module in list(sys.modules.items()):
        path = getattr(module,"__file__",None)
        if name.split(".")[0] in ("GRIM_Backend","ghost_backend") and path:
            if not Path(path).resolve().is_relative_to(checks.ROOT):
                print("Wrong application module",name,path)
                return 2
    print(f"Elapsed {time.perf_counter()-start:.2f} s")
    if args.write and rc!=2:
        args.write.mkdir(exist_ok=True,parents=True)
        report = dict(status=result.status, details=checks.OBS)
        (args.write/"observations.json").write_text(json.dumps(report,indent=2)+"\n")
        with (args.write/"levels.csv").open("w",newline="") as fp:
            w = csv.writer(fp,lineterminator="\n")
            w.writerow(["test","triangles","az_deg","el_deg","GHz","pol","base_dBsm","test_dBsm",
                        "difference_dB","below_peak_dB"])
            w.writerows(checks.LEVELS)
        from charts import render
        render(args.write)
    print(summary)
    return rc


if __name__ == "__main__":
    sys.exit(main())
