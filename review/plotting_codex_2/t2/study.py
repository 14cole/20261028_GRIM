"""Reproduce T2 from the repository root. No GRIM source changes."""
import csv
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
from reference import AZ, F, SPOT, run, partitions
from chain import POL, SCALE, grid, RcsGrid, section, analytic, placement, cut, read
from efie import C, INCH

HERE = Path(__file__).resolve().parent


def db(x):
    return 20*np.log10(np.maximum(abs(x), 1.e-30))


def shift(distance):
    return np.exp(4j*np.pi*F*1e9/C*distance*np.cos(np.radians(AZ))[:, None])


def sub(full, clean):
    answer = grid(full).coherent_subtract(grid(clean))
    return np.moveaxis(answer.rcs[:, 0, :, :2], -1, 0)/SCALE


def summary(title, field, ref, ok):
    print(title)
    for name, row, use in zip(POL, db(field/ref), ok):
        e = abs(row[use])
        print(f"  {name} n={len(e)} ≤3={sum(e<=3)} ({100*np.mean(e<=3):.2f}%)"
              f" >1={sum(e>1)} >5={sum(e>5)} |dB| median/p90/max"
              f" {np.median(e):.3f} / {np.percentile(e,90):.3f} / {np.max(e):.3f}")


def write_grid(name, frequency, arrays):
    with (HERE/name).open("w", newline="") as dest:
        writer = csv.writer(dest, lineterminator="\n")
        writer.writerow(["pol", "az_deg", "f_GHz", *arrays])
        for p, a, i in np.ndindex((2, len(AZ), len(frequency))):
            writer.writerow([POL[p], int(AZ[a]), round(frequency[i], 3),
                             *[f"{float(value[p,a,i]):.8g}" for value in arrays.values()]])


def models(out):
    for density in (8, 16):
        b0, intact = section(out, 0, density=density)
        b1, gap = section(out, 1, density=density)
        np.save(out/f"delta{density}.npy", b1-b0)
    return intact, gap


def view(ref, line, whole, change, m1, ok):
    import matplotlib
    matplotlib.use('Agg')
    from matplotlib import pyplot as plt
    fig, axs = plt.subplots(2, 2, figsize=(12, 7.7), sharex=True, sharey='row')
    for n, name in enumerate(POL):
        top, bottom = axs[:, n]
        top.set_title(name+("   •   electric field along gap at broadside" if not n else
                            "   •   electric field across gap"), fontsize=11)
        for y, label, color in [(ref, "3-D difference", "#101f31"), (line, "2-D expansion", "#037478"),
                                (whole, "Full panel cut", "#c75528")]:
            top.plot(AZ, db(y[n, :, 10]*SCALE), label=label, color=color, lw=2)
        for y, label, color in [(line, "2-D expansion", "#037478"),
                                (whole, "Full panel cut", "#c75528"),
                                (change, "Difference cut", "#7d49a5"),
                                (m1, "Clean run +1 mm", "#9c7600")]:
            bottom.plot(AZ, db(y[n, :, 10]/ref[n, :, 10]), label=label, color=color, lw=1.6)
        bottom.axhspan(-3, 3, color='#cce4d1', zorder=-1)
        bottom.set_xlabel("Azimuth (degrees)")
        for ax in (top, bottom):
            ax.grid(alpha=.23)
            ax.spines[['top', 'right']].set_visible(False)
            ax.set_xlim(-30,30)
        for x in AZ[~ok[n, :, 10]]:
            bottom.axvspan(x-.46, x+.46, color='#8795a5', alpha=.17, zorder=-2)
    axs[0,0].set_ylabel("RCS (dBsm)")
    axs[1,0].set_ylabel("Signed error vs 3-D difference (dB)")
    axs[0,0].legend(loc='lower center', fontsize=9)
    axs[1,0].legend(loc='lower center', ncol=2, fontsize=9)
    fig.suptitle("24 × 1 in opening in a 24 × 6 in resistive sheet at 1.2 GHz", fontsize=16)
    fig.text(.5, .02, "Green band marks ±3 dB. Gray columns omit angles outside the screen from the scores. All samples shown.",
             ha="center", fontsize=10)
    fig.tight_layout(rect=[0,.04,1,.96])
    fig.savefig(HERE/"panel.png", dpi=150)
    plt.close(fig)


def screen(ref, previous, freq):
    amp = abs(ref)
    inner = ((abs(AZ[:, None]) <= 24) & (abs(freq-1.2) < .320001))
    bright = amp >= amp.max(axis=(1,2), keepdims=True)*10**(-30/20)
    settled = abs(ref-previous) < (1-10**(-.5/20))*amp
    print("Inner, above floor, then mesh-stable", int(inner.sum()),
          (inner & bright).sum(axis=(1,2)), (inner & bright & settled).sum(axis=(1,2)))
    return inner & bright & settled


def study(out, files):
    def pair(name):
        return np.load(out/(name+".npy"))

    half, quarter = pair("half"), pair("quarter")
    fine = np.zeros_like(quarter)
    fine[..., SPOT] = pair("sixth")
    fine[..., np.delete(np.arange(len(F)), SPOT)] = pair("extra")
    clean, full = fine
    delta, prev, coarse = [a[1]-a[0] for a in (fine, quarter, half)]
    ok = screen(delta, prev, F)
    summary("half vs quarter", coarse, prev, ok)
    summary("quarter vs sixth", prev, delta, ok)
    fine_spot = pair("eighth")
    summary("sixth vs eighth at 1.2 GHz", delta[..., [10]], fine_spot[1]-fine_spot[0],
            ok[..., [10]])
    quad = pair("quad")
    print("6→10 Gauss order max dB at 1.2", abs(db((quad[1]-quad[0])/prev[..., [10]])).max())
    base = grid(clean).save(out/"clean.grim")
    line = placement(out, base, *files)
    moved_base = grid(clean*shift(2*INCH)).save(out/"moved.grim")
    moved = placement(out, moved_base, *files, shift=2.)
    b = pair("delta16")
    print("GHOST 2-D 8→16 elements/in max dB", abs(db(pair("delta8")/b)).max())
    from local_check import check
    check(out, b[:,10])
    for density in (4,8):
        b0, b1 = [section(out, g, width=60, density=density, freq=[1.2])[0][:,0] for g in [0,1]]
        print("60 vs 6 in wide GHOST, 1.2 GHz HH VV, elements/in", density,
              "dB", db((b1-b0)/b[:,10]))
    for y, ideal in [(line, analytic(b)), (moved, analytic(b, shift=2.))]:
        print("headless vs analytic max |dB|, |deg|, absolute F error m",
              abs(db(y/ideal)).max(), abs(np.angle(y/ideal,deg=True)).max(), abs(y-ideal).max())
    print("absolute VH peak m", abs(RcsGrid.load(str(out/'panel0.0.grim')).rcs[...,2]).max()/SCALE)
    matched = sub(full, clean)
    displaced = sub(full, clean*shift(.001))
    print("coherent minus vs analytic max absolute field error m",
          abs(matched-delta).max(), abs(displaced-(full-clean*shift(.001))).max())
    levels = dict(line=line, subtract=matched, shifted1mm=displaced)
    for name, values, margin in [("full_cut", full, 4), ("delta_cut", matched, 4),
                                 ("model_cut", line, 4), ("wide_cut", full, 8),
                                 ("wide_delta_cut", matched, 8)]:
        levels[name], pixels, fit = cut(values, margin, verify_image=(margin == 4))
        print(name, "pixel |dB| max", [float(p) if p is not None else None for p in pixels],
              "fit residual fraction", fit)
    for name, values in levels.items():
        summary(name, values, delta, ok)
    summary("line vs whole-panel cut", line, levels["full_cut"], ok)
    summary("model cut vs line (processing alone)", levels["model_cut"], line, ok)
    summary("unmasked line, all samples", line, delta, np.ones_like(ok))
    main_lobe = (2*24*INCH*abs(np.sin(np.radians(AZ[:,None])))*F*1e9/C < .6)
    summary("line within 60% of first-null sine", line, delta, ok & main_lobe)
    summary("line outside that", line, delta, ok & ~main_lobe)
    for name, arr in [("line", line),("whole cut",levels["full_cut"]),("1 mm",displaced)]:
        error = db(arr/delta)
        print(name, "boresight dB range all frequencies", error[:,30].min(axis=1),
              error[:,30].max(axis=1), "at 1.2", error[:,30,10])
    print("boresight delta at 1.2 dBsm", db(delta[:,30,10]*SCALE))
    print("boresight clean/delta dB", db(clean[:,30,10]/delta[:,30,10]))
    arrays = dict(scored=ok, delta_dBsm=db(delta*SCALE), delta_deg=np.angle(delta,deg=True),
                  clean_dBsm=db(clean*SCALE), slotted_dBsm=db(full*SCALE),
                  quarter_minus_fine_dB=db(prev/delta), relative_mesh_change=abs(prev/delta-1),
                  half_minus_quarter_dB=db(coarse/prev), line_deg_error=np.angle(line/delta,deg=True),
                  line_minus_whole_cut_dB=db(line/levels["full_cut"]))
    for name, values in levels.items():
        arrays[name+"_dB_error"] = db(values/delta)
    write_grid("samples.csv", F, arrays)
    view(delta, line, levels["full_cut"], levels["delta_cut"], displaced, ok)

    framed, framed_half = [v[1]-v[0] for v in (pair("framed"), pair("framed_half"))]
    keep = screen(framed, framed_half, F[SPOT]) & ok[..., SPOT]
    summary("framed vs open effect", framed, delta[..., SPOT], keep)
    summary("line vs framed", line[..., SPOT], framed, keep)
    write_grid("framed.csv", F[SPOT], dict(scored=keep, framed_dBsm=db(SCALE*framed),
               framed_minus_open_dB=db(framed/delta[...,SPOT]),
               line_minus_framed_dB=db(line[...,SPOT]), half_minus_quarter_dB=db(framed_half/framed)))
    results = {}
    for length in (24,30):
        for pitch in (.5, .25):
            y, center, within, inner = pair(f"parts_{length}_{pitch}")
            line18 = analytic(b, length=18)[...,10]
            line24 = analytic(b)[...,10]
            for name, values in dict(omit_side=db(inner/y), omit_extension=db(within/y),
                                     center_line_error=db(line18/center),
                                     end_line_error=db((line24-line18)/(within-center)),
                                     whole_line_error=db(line24/y)).items():
                results[f"L{length}_h{pitch}_{name}_dB"] = values[..., None]
    write_grid("currents.csv", [1.2], results)


if __name__ == "__main__":
    with TemporaryDirectory() as work:
        root = Path(work)
        run(root)
        partitions(root)
        study(root, models(root))
