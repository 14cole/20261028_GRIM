"""Allowlisted, portable description of the environment and native solver."""

import sys
from pathlib import Path

from common import GEO, OUT, REVS, load, write


def main(dest):
    host = load(OUT / "host.json")
    ref = OUT / "diag-control"
    native = load(ref / "native.json")
    data = dict(
        main=REVS["A"],
        candidate=REVS["B"],
        previous_evidence="914625972ced7084a6b8a8b25bb34a8780bdacf0",
        airfoil_sha256=GEO,
        cpu=host["CPU"]["Name"].strip(),
        cores=host["CPU"]["NumberOfCores"],
        logical=host["CPU"]["NumberOfLogicalProcessors"],
        os=host["OS"]["Caption"],
        version=host["OS"]["Version"],
        build=host["Build"],
        installed_bytes=host["InstalledBytes"],
        visible_KiB=host["OS"]["TotalVisibleMemorySize"],
        scheme=host["Scheme"],
        observed=host["Time"],
        overlay=load(ref / "done.json")["power_overlay"],
    )
    for k in [
        "sha256",
        "symbols",
        "python",
        "numpy",
        "scipy",
        "psutil",
        "runner_sha256",
        "extended_cluster_limit",
        "projection",
        "sheet_pairing",
        "experiment",
        "env",
    ]:
        data["ghost_far_sha256" if k == "sha256" else k] = native[k]
    data["pools"] = [
        {
            k: r[k]
            for k in [
                "prefix",
                "num_threads",
                "internal_api",
                "version",
                "user_api",
                "threading_layer",
                "architecture",
            ]
            if k in r
        }
        for r in native["blas"]
    ]
    write(dest / "environment.json", data)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
