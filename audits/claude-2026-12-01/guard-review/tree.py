"""Run a command; report wall time and the peak resident memory of its whole process tree (parent and all
descendants summed, sampled from /proc every 20 ms).   python tree.py <record.json> <command ...>"""
import json, os, subprocess, sys, time


def tree_rss(root):
    kids = {}
    for p in os.listdir("/proc"):
        if p.isdigit():
            try:
                with open(f"/proc/{p}/stat") as f: s = f.read()
                kids.setdefault(int(s[s.rindex(")") + 2:].split()[1]), []).append(int(p))
            except OSError: pass
    todo, total = [root], 0
    while todo:
        pid = todo.pop(); todo += kids.get(pid, [])
        try:
            with open(f"/proc/{pid}/statm") as f: total += int(f.read().split()[1]) * os.sysconf("SC_PAGE_SIZE")
        except OSError: pass
    return total


if __name__ == "__main__":
    t0 = time.perf_counter(); proc = subprocess.Popen(sys.argv[2:]); peak = 0
    while proc.poll() is None:
        peak = max(peak, tree_rss(proc.pid)); time.sleep(0.02)
    rec = dict(command=sys.argv[2:], wall_s=time.perf_counter() - t0, tree_peak_mib=peak / 2**20, exit=proc.returncode)
    json.dump(rec, open(sys.argv[1], "w"), indent=1); print("tree: %.2f s, %.0f MiB, exit %d" % (rec["wall_s"], rec["tree_peak_mib"], proc.returncode))
