"""Child telemetry. Only sanitized, aggregate counters leave the private result directory."""

import faulthandler
import json
import sys
import threading
import weakref
from pathlib import Path
from time import perf_counter


def stacks():
    native = {t.ident: t.native_id for t in threading.enumerate()}
    records = []
    for ident, f in sys._current_frames().items():
        chain = []
        while f:
            chain.append([Path(f.f_code.co_filename).name, f.f_code.co_name, f.f_lineno])
            f = f.f_back
        records.append(dict(tid=native.get(ident), frames=chain))
    return records


class Watch:
    def __init__(self, out, proc):
        self.proc = proc
        self.out = out
        self.stop = threading.Event()
        self.current = lambda: None
        self.position = "startup"
        self.t = threading.Thread(target=self.loop, daemon=True, name="activity observer")

    def start(self):
        from ghost_backend.execution.metrics import SolveMetrics

        start = SolveMetrics.start

        def observe(obj, *args, **kw):
            self.current = weakref.ref(obj)
            return start(obj, *args, **kw)

        SolveMetrics.start = observe
        # Obtain frames synchronously under the GIL, never via a native periodic dump.
        faulthandler.enable()
        self.t.start()

    def finish(self):
        self.stop.set()
        self.t.join(3.0)

    def loop(self):
        cpu = self.proc.cpu_times()
        ref = (perf_counter(), cpu.user + cpu.system)
        threads = self.proc.threads()
        with (self.out / "stages.jsonl").open("w", encoding="utf-8", buffering=1) as fp:
            while not self.stop.wait(0.25):
                m = self.current()
                now = perf_counter()
                cpu = self.proc.cpu_times()
                total = cpu.user + cpu.system
                event = dict(t=now, cpu=total, position=self.position, stages=[], phase="")
                if m:
                    event.update(stages=[name for _, name in tuple(m._stages)], phase=m.phase)
                m = None
                if total - ref[1] > 0.03125:
                    ref = now, total
                event.update(low_cpu_s=now - ref[0])
                event["stacks"] = stacks()
                if now - ref[0] >= 0.65:
                    event.update(
                        native=[list(t) for t in self.proc.threads()],
                        previous_native=[list(t) for t in threads],
                        io=self.proc.io_counters()._asdict(),
                        memory=self.proc.memory_info()._asdict(),
                    )
                if now - ref[0] == 0:
                    threads = self.proc.threads()
                fp.write(json.dumps(event) + "\n")


def external_snapshot(pid, out, idx):
    """Read only the measured PID using .NET ThreadState/WaitReason through Windows PowerShell."""
    import subprocess

    command = r"""
    $ErrorActionPreference='Stop'
    $p=Get-Process -Id PID_VALUE
    $state=foreach ($t in $p.Threads) {
       $why=if ($t.ThreadState -eq 'Wait') { $t.WaitReason.ToString() } else { '' }
       [pscustomobject]@{tid=$t.Id;state=$t.ThreadState.ToString();wait=$why;priority=$t.CurrentPriority}
    }
    [pscustomobject]@{tick=[Diagnostics.Stopwatch]::GetTimestamp();freq=[Diagnostics.Stopwatch]::Frequency;threads=$state} | ConvertTo-Json -Depth 4 -Compress
    """
    process = subprocess.Popen(
        [
            "powershell.exe",
            "-NoProfile",
            "-NonInteractive",
            "-Command",
            command.replace("PID_VALUE", str(int(pid))),
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        creationflags=subprocess.CREATE_NO_WINDOW,
    )
    return process, out / f"wait-{idx}.json", perf_counter()


def finish_snapshots(jobs):
    for p, path, start in jobs:
        try:
            stdout, stderr = p.communicate(timeout=10)
        except __import__("subprocess").TimeoutExpired:
            p.kill()
            stdout, stderr = p.communicate()
        data = dict(request=start, returncode=p.returncode)
        if not p.returncode:
            data.update(json.loads(stdout))
        else:
            data.update(error=stderr.decode(errors="replace"))
        path.write_text(json.dumps(data), encoding="utf-8")
