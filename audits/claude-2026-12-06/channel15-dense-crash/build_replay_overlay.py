"""Prototype: do not replay a whole request in Dense when the replay cannot differ.
python build_replay_overlay.py <overlay root containing tools/GHOST>   (text patch on a disposable copy; CRLF kept)

Rule (execution/options.py, configured_execution.invoke): after a failed whole-request attempt, skip the remaining
attempt when ALL hold: the only remaining mode is 'dense'; the error is a HierarchicalProbeStall; the innermost
adaptive failure record is a 'numerical_failure' whose last step is a failed Compressed step that came after at least
two completed steps of that mesh family (so its backend came from that mesh's own forecast, not the request
preference); and the same-mesh Dense retry was priced and declined. The original exception is re-raised unchanged."""
import sys
from pathlib import Path
p = Path(sys.argv[1]) / "tools/GHOST/ghost_backend/execution/options.py"
t = p.read_bytes().decode()
old = ("                    if selection is None or index == len(modes)-1:\r\n"
       "                        raise\r\n")
new = old + (
       "                    if _dense_replay_cannot_differ(exc, modes[index+1:]):\r\n"
       "                        exc.whole_request_retry_skipped = dict(next_modes=modes[index+1:],\r\n"
       "                            reason='Same-mesh Dense was priced and declined on a refined mesh; '\r\n"
       "                                   'a whole-request Dense attempt selects Compressed on that mesh again.')\r\n"
       "                        raise\r\n")
assert t.count(old) == 1
t = t.replace(old, new)
anchor = "def configured_execution(function):\r\n"
helper = (
    "def _dense_replay_cannot_differ(exc, remaining):\r\n"
    "    \"\"\"True when a whole-request Dense attempt would repeat the same refused Compressed mesh.\"\"\"\r\n"
    "    from ghost_backend.linalg.hierarchical import HierarchicalProbeStall\r\n"
    "    if list(remaining) != ['dense'] or not isinstance(exc, HierarchicalProbeStall):\r\n"
    "        return False\r\n"
    "    records = (getattr(exc, 'solver_diagnostics', None) or {}).get('adaptive_failures') or []\r\n"
    "    if not records or records[-1].get('transition') != 'numerical_failure':\r\n"
    "        return False\r\n"
    "    steps = records[-1].get('steps') or []\r\n"
    "    if len(steps) < 3 or any(step.get('status') == 'failed' for step in steps[:-1]):\r\n"
    "        return False\r\n"
    "    last = steps[-1]\r\n"
    "    return (last.get('status') == 'failed' and last.get('backend') == 'compressed'\r\n"
    "            and last.get('error_type') == 'HierarchicalProbeStall'\r\n"
    "            and (last.get('dense_retry') or {}).get('status') == 'declined')\r\n"
    "\r\n\r\n")
assert t.count(anchor) == 1
p.write_bytes(t.replace(anchor, helper + anchor).encode())
print("patched", p)
