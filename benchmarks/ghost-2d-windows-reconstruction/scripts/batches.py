"""Per-batch time and RSS boundaries, including failed work, direct retry and selective repair."""

from fields import MiB
from telemetry import inside


def stats(run, case, pol, b, block):
    ev = b["events"]
    assert ev[0]["name"] == "start" and ev[-1]["name"] == "end"

    def event(key):
        return next(
            (r for r in ev if r["name"] == key and r.get("caller", "solve") == "solve"), None
        )

    def elapsed(a, z):
        return z["t"] - a["t"] if a and z else 0.0

    def high(a, z, private=False):
        if not a or not z:
            return None
        samples = [
            s["private_bytes" if private else "wset_bytes"] for s in inside(block, a["t"], z["t"])
        ]
        samples.extend(e["private" if private else "rss"] for e in ev if a["t"] <= e["t"] <= z["t"])
        return max(samples) / MiB

    def mb(e):
        return e["rss"] / MiB if e else None

    start, end = ev[0], ev[-1]
    s = event("solve")
    checked = event("checked")
    repair = event("repair")
    done = event("repaired")
    screen = event("screen")
    retry = next(
        (
            e
            for e in ev
            if e["name"] == "solve"
            and checked
            and e["t"] > checked["t"]
            and e["columns"] == b["count"]
        ),
        None,
    )
    direct = next((e for e in ev if e["name"] == "solve" and e["columns"] == b["count"]), None)
    broken = event("unrecovered")
    recovery_start = repair or retry
    verified = (done or broken) if repair else end if retry else None
    cut = event("diagnosed") or checked
    first_rank = s["columns"] if s and s["columns"] != b["count"] else 0
    assert b["angles"] == list(range(b["start"], b["start"] + b["count"]))
    fail = checked["bad"] if checked else []
    c = b["compression"]
    if retry:
        action = "retry"
    elif done:
        action = "refined"
    elif checked:
        action = "accepted"
    elif screen and screen["risk"]:
        action = "screened"
    elif c.get("auto_suspended") == "fallback" and not c.get("suspended_batches"):
        action = "declined"
    elif c.get("auto_suspended"):
        action = "suspended"
    elif c.get("requested") == "off":
        action = "off"
    else:
        action = "direct"
    if action == "accepted":
        assert checked["maximum"] <= 1e-12 and not fail
    if action == "refined":
        assert done["maximum"] <= 1e-12 and done["columns"] == len(fail) > 0
    if action in ("accepted", "refined"):
        assert b["before"] == b["after"]
    return dict(
        run=run,
        case=case,
        pol=pol,
        start=b["start"],
        columns=b["count"],
        n=b["n"],
        operator=b["operator"],
        action=action,
        rank=first_rank,
        retained_after=c.get("retained_basis_columns", 0),
        auto_suspension=c.get("auto_suspended"),
        rank_or_qr_declined_total=c.get("fallback_batches", 0)
        if not c.get("fallback_columns", 0)
        else None,
        sampled_qr_attempts_total=c.get("sampled_basis_attempts", 0),
        sampled_qr_accepts_total=c.get("sampled_basis_accepts", 0),
        reused_total=c.get("reused_basis_batches", 0),
        solved_total=c.get("solved_columns", 0),
        attempted_bad=len(fail),
        failed_angles=[b["angles"][j] for j in fail],
        attempted_max=checked["maximum"] if checked else None,
        checked_sampled=checked.get("sampled") if checked else None,
        full_retry=b["count"] if retry else 0,
        fixed=done["columns"] if done else 0,
        fix_max=done["corrected"] if done else None,
        after_max=done["maximum"]
        if done
        else (checked["maximum"] if checked and not retry else None),
        version_changed=b["before"] != b["after"],
        screen_risk=len(screen["risk"]) if screen else None,
        screen_max=screen["maximum"] if screen else None,
        probe_columns=screen.get("probe_columns") if screen else None,
        probe_angle=b["start"] + screen["probe_index"]
        if screen and "probe_index" in screen
        else None,
        probe_reason=screen.get("probe_reason") if screen else None,
        probe_leak=screen.get("probe_leak") if screen else None,
        wall_s=elapsed(start, end),
        attempt_s=elapsed(start, checked or screen),
        until_screen_s=elapsed(start, screen) if screen else None,
        pre_solve_s=elapsed(start, s),
        basis_s=elapsed(s, event("solved")) if first_rank else 0.0,
        check_s=elapsed(event("check"), checked),
        retry_s=elapsed(retry, end),
        repair_s=elapsed(repair, done or broken),
        direct_s=elapsed(direct, end),
        diagnostic_s=elapsed(checked, cut),
        start_MiB=mb(start),
        attempt_peak_MiB=high(start, checked or screen),
        check_MiB=mb(checked),
        recovery_start_MiB=mb(repair or retry),
        recovery_peak_MiB=high(recovery_start, end),
        verified_peak_MiB=high(recovery_start, verified),
        attempt_private_MiB=high(start, checked or screen, True),
        verified_private_MiB=high(recovery_start, verified, True),
        verified_end_MiB=mb(verified),
        verified_high_water_gain_MiB=(verified["peak"] - recovery_start["peak"]) / MiB
        if verified
        else None,
        peak_MiB=high(start, end),
        end_MiB=mb(end),
        os_high_water_MiB=end["peak"] / MiB,
    )


def rechecks(run, case, pol, b):
    """Resolve local correction-chunk indices to the original azimuths.

    The first diagnostic build predates explicit caller names. In that build
    only repair calls reconstruction_errors between repair and repaired.
    """
    ev = b["events"]
    begin = next((e for e in ev if e["name"] == "repair"), None)
    if begin is None:
        return None
    idx = begin["bad"]
    end = next(e for e in ev if e["name"] in ("unrecovered", "repaired"))
    checks = [
        e
        for e in ev[ev.index(begin) + 1 : ev.index(end)]
        if e["name"] == "checked" and e.get("caller", "repair") == "repair"
    ]
    count = 0
    failed = []
    for e in checks:
        failed.extend(idx[count + j] for j in e["bad"])
        count += e["columns"]
    assert count <= len(idx)
    extra = [e for e in ev if e["name"] == "second-begin"]
    finished = [e for e in ev if e["name"] == "second-checked"]
    extra_indices = [j for e in extra for j in e["indices"]]
    assert set(extra_indices) <= set(failed)
    if end["name"] == "repaired":
        assert count == len(idx) and failed == extra_indices and len(extra) == len(finished)
        assert not any(e["failed"] for e in finished)

    def angles(indices):
        return [b["angles"][j] for j in indices]

    def highest(records, k):
        return max((e[k] for e in records), default=None)

    return dict(
        run=run,
        case=case,
        pol=pol,
        start=b["start"],
        initial=len(idx),
        first_chunks=len(checks),
        first_columns=count,
        first_failed=len(failed),
        first_failed_angles=angles(failed),
        first_max=highest(checks, "maximum"),
        first_sample=highest(checks, "sampled"),
        unattempted=len(idx) - count,
        unattempted_angles=angles(idx[count:]),
        extra_columns=len(extra_indices),
        extra_angles=angles(extra_indices),
        extra_max=highest(finished, "maximum"),
        extra_sample=highest(finished, "sampled"),
        extra_failed=sum(q["failed"] for q in finished),
        extra_s=sum(z["t"] - a["t"] for a, z in zip(extra, finished)),
        disposition=end["name"],
        refusal=end.get("reason"),
        elapsed_s=end["t"] - begin["t"],
    )
