"""Offline projection of discarded airfoil trials.

No solve or operator is built, and no tested batch is accepted or changed.
Rebuild the mesh, loading and observation maps separately for each archive.
"""

import argparse
import math
import msvcrt
import subprocess
import sys
from pathlib import Path

from config import (
    FIELD,
    LIB,
    RAW,
    check,
    dump,
    environment,
    read,
    setup,
    setup_job,
    sha,
)
from tables import write

ARCHIVE = RAW / "attempts"
DEST = RAW / "discarded-fields"
LABELS = [f"air{i}t4-{mode}-auto" for i in (9, 8, 10) for mode in ("s", "w")]


def one(label):
    origin = ARCHIVE / label
    recorded = read(origin / "worker.json")
    job = recorded["job"]
    assert job["label"] == label and job["profile"] == "capture" and job["path"] == "auto"
    attempts = read(origin / "summary.json")
    [trial] = [b for b in attempts["batches"] if b["miss"]]
    assert trial["pol"] == "HH" and trial["batch"] == 2 and trial["columns"] == 256
    batch = recorded["batches"][trial["batch"]]
    assert batch["fallback_columns"] == 256 and trial["tolerance"] == batch["before"] == batch["after"]
    target = setup(check(setup_job(job)))
    import numpy as np
    from common import verify_native
    from ghost_backend.execution.options import execution_scope
    from ghost_backend.twod import solver as model
    from ghost_backend.twod.assembly.kernels import _cached_loads, directions, farfield
    from ghost_backend.twod.assembly.session import _SESSION, AssemblySession
    from ghost_backend.twod.formulations.combined_regions import exterior_double_density
    from ghost_backend.twod.formulations.regions import (
        build_layout,
        exterior_projection,
        rhs_many,
    )
    from ghost_backend.twod.polynomial_quadrature import moment_cache_scope

    from cases import definition
    from extract import fields
    from metrics import fetch, fingerprint, mesh_hash

    assert verify_native(target)["sha256"] == LIB
    snapshot, base, options, desc = definition(job)
    assert desc == read(origin / "input.json") == read(RAW / label / "input.json")
    assert options == read(origin / "options.json")
    freq = desc["frequency_GHz"]
    assert freq in (8, 9, 10) and desc["degree"] == 1 and desc["angles"] == list(range(361))
    ref = job["key"] + "-lu"
    assert read(RAW / ref / "input.json") == desc
    pol = "TM"
    assert read(origin / "meta.json")["polarization_mapping"]["HH"] == pol
    session = AssemblySession()
    session.n_rhs = len(desc["angles"])
    session.plane_wave_loads["monostatic"] = True
    with execution_scope(options, limit_blas=True), _SESSION.override(session), moment_cache_scope():
        units = desc["units"]
        scale = model._unit_scale_to_meters(units)
        _, _, materials, _ = model.prepare_geometry(snapshot, base, units)
        k0 = 2.0 * math.pi * (freq * 1.0e9) / model.C0
        wave = model._mesh_wavelength_for_snapshot(snapshot, materials, freq)[0]
        panels = model._build_panels(
            snapshot,
            scale,
            wave,
            max_panels=100000,
            segment_wavelengths=model.segment_wavelengths(snapshot, materials, [freq], scale, wave),
            materials=materials,
            frequencies_ghz=[freq],
            **model._panel_notice_kwargs(model._SolveNotices(materials)),
        )
        pre = model._build_coupled_panel_info(panels, materials, freq, pol, k0)
        mesh, _ = model._build_linear_mesh_interface_aware(panels, pre, polarization=pol)
        assert mesh_hash(mesh) == batch["mesh"]
        infos = model._build_linear_coupled_infos(mesh, materials, freq, pol, k0)
        layout = build_layout(mesh, infos, pol)
        mask, density = exterior_projection(mesh, layout)
        double = exterior_double_density(mesh, layout)
        obs = np.asarray(desc["angles"][:256], dtype=float)
        rhs = rhs_many(mesh, layout, k0, obs)
        saved = fetch(origin, batch, "b")
        assert np.array_equal(rhs, saved)
        del rhs, saved

        # The live P1 route calls kernels.farfield under an active solver state.
        # Outside a solve the wrapper uses a separate Gauss quadrature instead.
        def project(x, transform=farfield):
            def value(y, kind):
                return transform(
                    mesh,
                    y,
                    k0,
                    obs,
                    kind,
                    element_mask=mask,
                    projection="matched",
                    order=8,
                    prepared_projection=None,
                )

            field = value(density(x), "SLP")
            if double is not None:
                field += value(double(x), "DLP")
            assert field.shape == (256,) and np.isfinite(field).all()
            return field

        final = fields(label)[:256, 1]
        # Match the live monostatic route, which reuses nodal RHS loads.
        # Record a second projection using fresh quadrature to expose rounding.
        cached = _cached_loads(mesh, k0, directions(obs), mask)
        assert cached is not None and "u" in cached
        xout = fetch(origin, batch, "x")
        reconstructed = project(xout)
        assert np.array_equal(final, reconstructed), max(abs(final - reconstructed))
        rejected = np.load(origin / "discarded-2-x.npy", allow_pickle=False, mmap_mode="r")
        assert fingerprint(rejected) == trial["attempt_x"]
        projected = project(rejected)
        with _SESSION.override(None):
            uncached = project(xout)
            fresh_trial = project(rejected)
            gauss = project(xout, model._farfield_linear_density_many)
        assert fingerprint(rejected) == trial["attempt_x"]
        assert batch["solution"] == read(RAW / label / "worker.json")["batches"][2]["solution"]
    reference = fields(ref)[:, 1]
    peak = max(abs(reference))
    assert len(reference) == 361 and peak > 0
    values = []
    for i, x in enumerate(projected):
        y = reference[i]
        values.append(
            dict(
                run=label,
                reference=ref,
                batch=2,
                pol="HH",
                angle=i,
                real=x.real,
                imag=x.imag,
                field=abs(x - y) / peak,
                miss=int(abs(x - y) / peak > FIELD),
                retry_field=abs(final[i] - y) / peak,
                change=abs(x - final[i]) / peak,
                gauss_retry_re=gauss[i].real,
                gauss_retry_im=gauss[i].imag,
                fresh_retry_re=uncached[i].real,
                fresh_retry_im=uncached[i].imag,
                fresh_trial_re=fresh_trial[i].real,
                fresh_trial_im=fresh_trial[i].imag,
            )
        )
    top = max(values, key=lambda r: r["field"])
    summary = dict(
        run=label,
        reference=ref,
        mesh=batch["mesh"],
        rhs=batch["rhs"],
        trial=trial["attempt_x"],
        delivered=batch["solution"],
        dofs=batch["n"],
        snapshot=desc["snapshot_sha256"],
        panel_count=len(panels),
        columns=len(obs),
        source=sha(origin / "summary.json"),
        verified_projection=True,
        cached_loads=" ".join(sorted(cached)),
        gauss_retry_gap=max(abs(gauss - final)) / peak,
        fresh_retry_gap=max(abs(uncached - final)) / peak,
        fresh_trial_gap=max(abs(fresh_trial - projected)) / peak,
        second_potential=double is not None,
        reference_peak=peak,
        max_trial=top["field"],
        peak_angle=top["angle"],
        trial_misses=sum(v["miss"] for v in values),
        max_retry=max(v["retry_field"] for v in values),
        max_change=max(v["change"] for v in values),
    )
    dump(DEST / (label + ".json"), dict(summary=summary, columns=values))
    print(label, top["angle"], top["field"], summary["trial_misses"], flush=True)


def run(names):
    DEST.mkdir(exist_ok=True)
    reports = []
    columns = []
    for name in names:
        job = read(RAW / name / "worker.json")["job"]
        path = DEST / (name + ".json")
        if not path.exists():
            env = environment(job["threads"], job["mode"], job["path"])
            env.update(TMP=str(DEST), TEMP=str(DEST), TMPDIR=str(DEST))
            subprocess.run(
                [sys.executable, "-B", str(Path(__file__).resolve()), "--one", name],
                env=env,
                cwd=setup_job(job) / "tools" / "GHOST" / "ghost_backend",
                check=True,
            )
        record = read(path)
        assert record["summary"]["source"] == sha(ARCHIVE / name / "summary.json")
        reports.append(record["summary"])
        columns.extend(record["columns"])
    if names == LABELS:
        write("attempts/projection", reports)
        write("attempts/projected_fields", columns, zipped=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--one", choices=LABELS)
    p.add_argument("--pilot", action="store_true")
    args = p.parse_args()
    if args.one:
        one(args.one)
    else:
        with (RAW / "campaign.lock").open("a+b") as lock:
            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
            run(LABELS[:1] if args.pilot else LABELS)
