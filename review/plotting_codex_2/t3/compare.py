"""Run from the repository root with QT_QPA_PLATFORM=offscreen PYTHONPATH=."""
import csv
import gzip
import io
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

OUT = Path(__file__).resolve().parent
STEP = 0.025
AZ = np.arange(14400) * STEP
TOL = 1e-9  # dB, only for floating-point ties
K = 4 * np.pi * 10e9 / 299792458


def body(seed, az=AZ):
    rng = np.random.default_rng(seed)
    r = 2 * np.sqrt(rng.random(25))
    phase = 2 * np.pi * rng.random(25)
    return np.exp(-1j * K * r * np.sin(np.deg2rad(az[:, None]) + phase)).sum(axis=1) / 5


def db(field):
    with np.errstate(divide="ignore"):
        return 20 * np.log10(np.abs(field))


def angle_weight(az):
    """Periodic midpoint cells for sorted, complete turns with a single seam."""
    step = np.diff(np.r_[az, az[0] + 360])
    assert step.min() > 0
    return (step + np.roll(step, 1)) / 720


def grade(a, b, floor=-np.inf):
    """A, B in dBsm. Nonpositive physical sigma at zero level gives -inf.
    With no supplied floor an exact zero is treated as known zero here.
    """
    good = (np.isfinite(a) | np.isneginf(a)) & (np.isfinite(b) | np.isneginf(b))
    seen = good & (a > floor) & (b > floor)
    upper = good & ((a > floor) ^ (b > floor))
    delta = np.full_like(a, np.nan)
    delta[seen] = b[seen] - a[seen]
    # A lower bound on absolute error when exactly one return is censored.
    bound = np.where(upper, np.maximum(a, b) - floor, np.abs(delta))
    state = np.where(seen & (bound <= 3 + TOL), "pass",
                     np.where(bound > 3 + TOL, "fail", "unknown"))
    return delta, state, bound >= 5 - TOL


def warping(a, b, radius=12):
    """Band-limited DTW. Unit horizontal, vertical or diagonal move.
    Anchored endpoints, absolute dB cost divided by input length, no gain fit.
    """
    prev = np.full(len(a) + 1, np.inf)
    prev[0] = 0
    curr = prev.copy()
    for i, value in enumerate(a, 1):
        lo, hi = max(1, i - radius), min(len(a), i + radius)
        curr[lo - 1] = np.inf
        for j in range(lo, hi + 1):
            curr[j] = abs(value - b[j-1]) + min(prev[j], prev[j-1], curr[j-1])
        curr, prev = prev, curr
    return prev[-1] / len(a)


def shift_diagnostic(a, b, method="pearson"):
    """Fit on first 90 degrees, test only 91 to 179 degrees, avoiding
    wrap and the repeated magnitude pattern of real point coefficients.
    """
    train, test = AZ < 90, (AZ >= 91) & (AZ < 179)
    candidates = np.arange(-12, 13)
    if method == "pearson":
        p, q = 10**(a/10), 10**(b/10)
        if not p[train].std() or not q[train].std():
            return np.nan, np.nan, np.nan
        losses = np.array([1-np.corrcoef(p[train],np.roll(q,-i)[train])[0,1]
                           for i in candidates])
    else:
        losses = np.array([np.median(np.abs(a[train] - np.roll(b, -i)[train]))
                           for i in candidates])
    # Do not pick an arbitrary shift on a flat or ambiguous loss.
    choices = np.flatnonzero(losses < losses.min() + TOL)
    if len(choices) != 1:
        return np.nan, np.nan, np.nan
    i = candidates[choices[0]]
    before = np.abs(a[test] - b[test]) <= 3 + TOL
    after = np.abs(a[test] - np.roll(b, -i)[test]) <= 3 + TOL
    return i * STEP, 100 * before.mean(), 100 * after.mean()


def save(file, rows):
    with (OUT/file).open("w", newline="") as f:
        writer = csv.DictWriter(f, rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({k: f"{v:.8g}" if isinstance(v, float) else v for k,v in row.items()})


def scenarios(seed):
    a = body(seed)
    yield "copy", a, a
    yield "phase90", a, 1j * a
    for g in (3, -3, 3.01, -3.01, 5, -5):
        yield f"gain{g:+}", a, a * 10**(g / 20)
    yield "local5", a, a * 10**(0.25 * ((AZ >= 80) & (AZ < 98)))
    shift = np.roll(a, 10)
    yield "turn", a, shift
    yield "half_step", a, body(seed, AZ - .2625)
    yield "turn_noise", a, shift * 10**(np.random.default_rng(seed+10000).normal(0,2,len(AZ))/20)
    yield "turn_gain5", a, shift * 10**0.25
    yield "opposite", a, np.where((AZ % 180) < 90, shift, np.roll(a, -10))
    yield "different", a, body(seed + 5000)
    # Synthetic stress patterns, not claims of physically realizable targets.
    flat = np.ones_like(AZ)
    yield "wider_null", np.where((AZ >= 87) & (AZ < 87.25), .01, flat), \
                        np.where((AZ >= 87) & (AZ < 87.50), .01, flat)
    yield "zero", flat, np.where((AZ >= 80) & (AZ < 98), 0., flat)
    yield "missing", flat, np.where((AZ >= 80) & (AZ < 98), np.nan, flat)


def checks():
    a = body(81)
    np.testing.assert_allclose(body(81, AZ - .25), np.roll(a, 10), atol=2e-12)
    for name, x, y in scenarios(81):
        delta, state, large = grade(db(x), db(y))
        if name.startswith("gain"):
            g = float(name[4:])
            np.testing.assert_allclose(delta, g, atol=1e-10)
            assert np.all((state == "pass") == (abs(g) <= 3))
        if name == "local5":
            np.testing.assert_allclose(np.sqrt(np.mean(delta**2)), 5/np.sqrt(20))
            assert large.sum() == 720
        if name in ("turn", "turn_gain5"):
            np.testing.assert_allclose(shift_diagnostic(db(x), db(y))[::2],
                                       [.25, 100 if name == "turn" else 0])
        if name == "zero":
            assert large.sum() == 720
    assert warping([0,0,-40,0], [0,-40,-40,0]) == 0
    assert warping([0,2,3], [1,2,6], radius=0) == 4/3
    _, state, _ = grade(np.array([-25., -30., -22., -21., -28.]),
                        np.array([-25., -19., -25., -25., np.nan]), -24)
    assert list(state) == ["unknown", "fail", "unknown", "unknown", "unknown"]


def measure(rf, name, az, x, y, details=None):
    a, b = db(x), db(y)
    w = angle_weight(az)
    error, state, large = grade(a, b)
    # GRIM plots first minus second, put candidate first.
    p, q = np.abs(x)**2, np.abs(y)**2
    stats = rf(az, q, p, period=360)
    valid = np.isfinite(error)
    np.testing.assert_allclose(stats.mae_db, np.mean(abs(error[valid])), atol=TOL)
    np.testing.assert_allclose(stats.median_db_delta, np.median(error[valid]), atol=TOL)
    np.testing.assert_allclose(stats.p95_db, np.quantile(abs(error[valid]), .95,
                                                        method="inverted_cdf"), atol=TOL)
    regular = np.array_equal(az, AZ) and valid.all()
    lag, raw, aligned = shift_diagnostic(a,b) if regular else (np.nan,)*3
    pearson = np.corrcoef(p,q)[0,1] if p.std() and q.std() else np.nan
    median_lag = shift_diagnostic(a,b,"median")[0] if regular else np.nan
    cost = warping(a,b) if regular and details is not None else np.nan
    if details is not None:
        _, limited, _ = grade(a,b,-20)
        aligned_error = np.roll(b, -round(lag/STEP))-a if np.isfinite(lag) else np.full_like(a,np.nan)
        for line in zip(az,a,b,error,state,limited,aligned_error):
            details.write("%s,%.5f,%.8f,%.8f,%.8f,%s,%s,%.8f\n" % ((name,) + line))
    return dict(case=name, n=len(az), rf_score=stats.score, rf_p95_db=stats.p95_db,
                rf_med_db=stats.median_db_delta, rf_mae_db=stats.mae_db,
                pearson_power=pearson, rmse_m2=np.sqrt(np.mean((p-q)**2)),
                rmse_db=np.sqrt(np.mean(error**2)), dtw_db=cost,
                pass_deg_pct=100*w[state=="pass"].sum(), fail_deg_pct=100*w[state=="fail"].sum(),
                unknown_deg_pct=100*w[state=="unknown"].sum(), ge5_deg_pct=100*w[large].sum(),
                pass_rows_pct=100*np.mean(state=="pass"), lag_deg=lag, median_fit_lag_deg=median_lag, test_raw_pct=raw,
                test_aligned_pct=aligned)


def run():
    checks()
    from GRIM_Backend.plotting.modes.compare_mode import rf_agreement_statistics as rf
    table = []
    with gzip.GzipFile(OUT/"looks.csv.gz", "wb", mtime=0) as stream, \
            io.TextIOWrapper(stream, newline="") as details:
        details.write("case,az_deg,reference_dbsm,candidate_dbsm,B_minus_A_db,raw,upper_limit_minus20,registered_db\n")
        for name, x, y in scenarios(81):
            table.append(measure(rf,name,AZ,x,y,details))
        for name, region in [("dense_good", (0,60)), ("dense_bad", (80,98))]:
            left,right = region
            extra = AZ[(AZ >= left) & (AZ < right)] + STEP / 2
            az = np.sort(np.r_[AZ,extra])
            x = body(81, az)
            y = x*10**(.25*((az >= 80) & (az < 98)))
            table.append(measure(rf,name,az,x,y,details))
    save("summary.csv", table)
    trials = []
    for seed in range(81,113):
        for name, a, b in scenarios(seed):
            if name in ("turn","turn_gain5","gain+5","different","opposite","local5","half_step","turn_noise"):
                row = measure(rf,name,AZ,a,b)
                row.pop("dtw_db")
                trials.append(dict(seed=seed,**row))
    save("trials.csv", trials)
    floors = []
    for name, x, y in scenarios(81):
        for floor in (-np.inf,-30,-20,-10):
            _, state, large = grade(db(x),db(y),floor)
            floors.append(dict(case=name,upper_limit_dbsm=floor,pass_pct=100*np.mean(state=="pass"),
                               fail_pct=100*np.mean(state=="fail"),unknown_pct=100*np.mean(state=="unknown"),
                               ge5_pct=100*large.mean()))
    save("limits.csv",floors)
    plot(table)


def plot(table):
    fig,(top,bot) = plt.subplots(2,1,figsize=(10,6),layout="constrained")
    data = {r["case"]:r for r in table}
    order = ["copy","local5","gain+5","turn","turn_gain5","opposite","different"]
    xx = np.arange(len(order))
    top.bar(xx-.19,[data[n]["rf_score"] for n in order],width=.38,color="#607383",label="RF score / 100")
    top.bar(xx+.19,[data[n]["pass_deg_pct"] for n in order],width=.38,color="#157863",label="Within ±3 dB (%)")
    top.set_xticks(xx, ["Same","Local +5","All +5","Turn 0.25°","Turn & +5","Split turns","Other body"])
    top.set_ylim(0,125)
    top.set_yticks([0,25,50,75,100])
    top.legend(ncol=2,frameon=False,loc="upper center")
    top.set_title("Same looks, different questions   •   10 GHz, 25 points in a 4 m disk",loc="left")
    a = body(81)
    mask = (AZ>=90)&(AZ<=96)
    bot.axhspan(-3,3,color="#c7ecdf",label="±3 dB")
    bot.plot(AZ[mask], (db(np.roll(a,10))-db(a))[mask],color="#a54115",label="Turn 0.25°")
    bot.axhline(0,color="#157863",lw=1.5,ls="--",label="After known correction")
    bot.legend(frameon=False,ncol=3,loc="upper center")
    bot.set(xlim=(90,96),ylim=(-35,43),xlabel="Azimuth (degrees)",ylabel="Candidate − reference (dB)")
    bot.set_title("Signed difference for the turned copy   •   six-degree detail",loc="left")
    for ax in (top,bot):
        ax.spines[['top','right']].set_visible(False)
    fig.savefig(OUT/"comparison.png",dpi=150)


if __name__ == "__main__":
    run()
