"""Desktop controls, background workers, and result export for RCS solves."""

import copy
import hashlib
import json
import logging
import math
import os
import re
import threading
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

try:
    from PySide6.QtCore import QObject, QStandardPaths, QThread, QTimer, Qt, Signal, Slot
    from PySide6.QtGui import QColor
    from PySide6.QtWidgets import (
        QFileDialog, QFormLayout, QGridLayout, QGroupBox, QHBoxLayout, QLabel,
        QLineEdit, QMessageBox, QPushButton, QSplitter,
        QVBoxLayout, QWidget, QCheckBox,
        QProgressBar, QSizePolicy, QToolButton, QScrollArea, QFrame,
    )
except ImportError:
    from PySide2.QtCore import (  # type: ignore
        QObject, QStandardPaths, QThread, QTimer, Qt, Signal, Slot,
    )
    from PySide2.QtGui import QColor  # type: ignore
    from PySide2.QtWidgets import (  # type: ignore
        QFileDialog, QFormLayout, QGridLayout, QGroupBox, QHBoxLayout, QLabel,
        QLineEdit, QMessageBox, QPushButton, QSplitter,
        QVBoxLayout, QWidget, QCheckBox,
        QProgressBar, QSizePolicy, QToolButton, QScrollArea, QFrame,
    )

try:
    from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
    from matplotlib.backends.backend_qtagg import NavigationToolbar2QT as NavigationToolbar
except ImportError:
    from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
    from matplotlib.backends.backend_qt5agg import NavigationToolbar2QT as NavigationToolbar
from matplotlib.figure import Figure
from matplotlib.collections import LineCollection
from matplotlib.lines import Line2D
from matplotlib.ticker import MaxNLocator

from ghost_backend.geometry.io import (
    build_geometry_snapshot,
    material_filename_from_row,
    parse_geometry,
)
from ghost_backend.io.grim import (
    _ensure_grim_ext,
    incidence_suffixes,
)
from ghost_backend.twod.solver import (
    solve_monostatic_rcs_2d_certified,
    solve_monostatic_rcs_2d_survey,
    solve_bistatic_rcs_2d_certified,
    solve_bistatic_rcs_2d_survey,
    compute_boundary_densities,
)
from ghost_backend.bor.dispatch import (
    solve_monostatic_rcs_bor_certified,
    solve_monostatic_rcs_bor_survey,
)
from ghost_backend.runs.quality import (
    accuracy_target_policy,
    solver_report_text,
    specified_mesh_lines,
)
from ghost_backend.ui.result_curves import LINE_STYLES, CurveColors, frequency_curves, result_plot_data
from ghost_backend.ui.table_editors import ScrollSafeComboBox as QComboBox

_LOGGER = logging.getLogger(__name__)


# As in the run scripts. Whether a solve fits this computer is up to the memory check.
_MAX_PANELS_2D = 100_000


def _result_kind(result: 'Dict[str, Any]') -> 'str':
    """Return the physical result class used by labels and unit conversion."""

    if (
        str(result.get("solver", "")).strip().lower() == "bor_mom_rcs"
        or str(result.get("rcs_linear_quantity", "")).strip().lower()
        == "sigma_3d"
    ):
        return "bor"
    if str(result.get("scattering_mode", "")).strip().lower() == "bistatic":
        return "2d_bistatic"
    return "2d_monostatic"


def _planned_export_paths(
    result: 'Dict[str, Any]',
    output_path: 'str',
    axes=None,
) -> 'List[str]':
    """Return every path a solver result will publish before writing it."""

    root = os.path.abspath(_ensure_grim_ext(output_path))
    mode = str(result.get("scattering_mode", "monostatic")).strip().lower()
    if mode != "bistatic":
        return [root]
    if axes is None:
        _, axes = result_plot_data(result, _result_kind(result), include_curves=False)
    incidence_values = sorted(axes["theta_inc_deg"])
    if not incidence_values:
        raise ValueError("The bistatic result has no finite incidence angles.")
    root_no_ext = root[:-5]
    return [f"{root_no_ext}_{suffix}.grim" for suffix in incidence_suffixes(incidence_values).values()]


def _result_sample_counts(result: 'Dict[str, Any]', axes=None) -> 'Dict[str, int]':
    """Count the axes actually represented by the returned samples."""

    if axes is None:
        _, axes = result_plot_data(result, _result_kind(result), include_curves=False)
    metadata = result.get("metadata", {}) or {}

    def count_or_metadata(sample_key: 'str', metadata_key: 'str') -> 'int':
        count = len(axes[sample_key])
        if count:
            return count
        try:
            fallback = int(metadata.get(metadata_key, 0))
        except (TypeError, ValueError):
            return 0
        return max(fallback, 0)

    return {
        "frequency_count": count_or_metadata(
            "frequency_ghz", "frequency_count"
        ),
        "incidence_count": count_or_metadata(
            "theta_inc_deg", "incidence_count"
        ),
        "observation_count": count_or_metadata(
            "theta_scat_deg", "observation_count"
        ),
        "aspect_count": count_or_metadata(
            "theta_inc_deg", "output_aspect_count"
        ),
    }


def _result_summary(result: 'Dict[str, Any]', axes=None) -> 'str':
    kind = _result_kind(result)
    counts = _result_sample_counts(result, axes)
    if kind == "bor":
        return (
            "Solved BoR monostatic RCS with "
            f"{counts['frequency_count']} frequency(ies) and "
            f"{counts['aspect_count']} aspect angle(s)."
        )
    if kind == "2d_bistatic":
        return (
            "Solved 2-D bistatic scattering width with "
            f"{counts['frequency_count']} frequency(ies), "
            f"{counts['incidence_count']} incidence angle(s), and "
            f"{counts['observation_count']} observation angle(s)."
        )
    return (
        "Solved 2-D monostatic scattering width with "
        f"{counts['frequency_count']} frequency(ies) and "
        f"{counts['observation_count']} cut angle(s)."
    )


def _files_in_words(paths) -> 'str':
    """The names of a few files, or how many there are and where."""
    if len(paths) <= 3:
        return ", ".join(os.path.basename(path) for path in paths)
    return f"{len(paths)} files in {os.path.basename(os.path.dirname(paths[0])) or os.path.dirname(paths[0])}"


def _quality_gate_suffix(metadata: 'Dict[str, Any]') -> 'str':
    """Render PASS only for an explicit, boolean pass attestation."""

    qg = metadata.get("quality_gate")
    if not isinstance(qg, dict) or qg.get("passed") is not True:
        if not isinstance(qg, dict) or "passed" not in qg:
            return " Quality gate: NOT REPORTED."
        violations = qg.get("violations", []) or []
        joined = "; ".join(str(v) for v in violations[:2])
        if len(violations) > 2:
            joined += f" (+{len(violations) - 2} more)"
        reason = joined or str(
            qg.get("reason", "") or "criteria not met"
        )
        return f" Quality gate: FAIL ({reason})."
    return " Quality gate: PASS."


def _result_history(
    result: 'Dict[str, Any]',
    *,
    units: 'str',
    manual_export: 'bool' = False,
    axes=None,
) -> 'str':
    kind = _result_kind(result)
    counts = _result_sample_counts(result, axes)
    fields = [
        f"solver={result.get('solver', 'unknown')}",
        f"result_kind={kind}",
        f"scattering_mode={result.get('scattering_mode', 'monostatic')}",
        f"freq_count={counts['frequency_count']}",
    ]
    if kind == "bor":
        fields.append(f"aspect_count={counts['aspect_count']}")
    elif kind == "2d_bistatic":
        fields.extend(
            [
                f"inc_count={counts['incidence_count']}",
                f"obs_count={counts['observation_count']}",
            ]
        )
    else:
        fields.append(f"cut_count={counts['observation_count']}")
    fields.extend([f"units={units}", "pols=VV,HH"])
    fields.extend(specified_mesh_lines(result.get("metadata", {})))
    if manual_export:
        fields.extend(
            [
                "manual_export=1",
                "plot_source=linear_physical_quantity",
            ]
        )
    return " ".join(fields)


def _rcs_curve_data(result):
    """Only plot coordinates cross the thread boundary for a completed frequency."""
    return frequency_curves(result, _result_kind(result))


def _stable_sha256(path: 'str') -> 'str':
    """Hash one regular file and reject an ordinary concurrent rewrite."""

    source = Path(path)
    before = source.stat()
    digest = hashlib.sha256()
    with source.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    after = source.stat()
    before_key = (
        int(before.st_size),
        int(before.st_mtime_ns),
        int(before.st_ctime_ns),
    )
    after_key = (
        int(after.st_size),
        int(after.st_mtime_ns),
        int(after.st_ctime_ns),
    )
    if before_key != after_key:
        raise RuntimeError(
            f"{source} changed while it was being read. Wait for the write to "
            "finish, then retry."
        )
    return digest.hexdigest()


def _snapshot_sha256(snapshot: 'Dict[str, Any]') -> 'str':
    """Return a deterministic identity for the immutable geometry payload."""

    payload = json.dumps(
        snapshot,
        allow_nan=False,
        ensure_ascii=False,
        separators=(",", ":"),
        sort_keys=True,
    ).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def _material_input_sha256(
    snapshot: 'Dict[str, Any]', base_dir: 'str'
) -> 'Dict[str, str]':
    """Seal every material sidecar read by a background density solve."""

    identities: 'Dict[str, str]' = {}
    for table_name in ("ibcs", "dielectrics"):
        for row in snapshot.get(table_name, []) or []:
            filename = material_filename_from_row(list(row))
            if not filename:
                continue
            path = os.path.abspath(os.path.join(base_dir, filename))
            identities[path] = _stable_sha256(path)
    return identities


def _verify_input_sha256(identities: 'Dict[str, str]') -> 'None':
    """Fail closed when a geometry/material input changed during a job."""

    for path, expected in identities.items():
        try:
            observed = _stable_sha256(path)
        except (OSError, RuntimeError) as exc:
            raise RuntimeError(
                f"Input changed during the boundary-density calculation: {path}. "
                "The result was not displayed."
            ) from exc
        if observed != expected:
            raise RuntimeError(
                f"Input changed during the boundary-density calculation: {path}. "
                "The result was not displayed."
            )


def _boundary_density_plot_data(result):
    """Prepare separate element segments; never join disconnected contours."""
    units = result.get("geometry_units_in", "inches")
    if units not in ("inches", "meters"):
        raise ValueError(f"Unsupported density display units: {units!r}.")
    scale, unit_label = (0.0254, "in") if units == "inches" else (1.0, "m")
    channels = []
    for label in ("VV", "HH"):
        channel = result["channels"][label]
        if channel.get("coordinate_units", "meters") != "meters":
            raise ValueError("Boundary-density coordinates must be in meters.")
        names = ("centers_x", "centers_y", "normals_x", "normals_y",
                 "lengths", "density_real", "density_imag")
        arrays = [np.asarray(channel[name], dtype=float) for name in names]
        count = int(channel["element_count"])
        if count < 1 or any(a.shape != (count,) or not np.all(np.isfinite(a)) for a in arrays):
            raise ValueError(f"{label} boundary-density samples are incomplete or nonfinite.")
        x, y, nx, ny, lengths, real, imag = arrays
        normal_lengths = np.hypot(nx, ny)
        if np.any(lengths <= 0) or np.any(normal_lengths <= 0):
            raise ValueError(f"{label} boundary elements need positive lengths and valid normals.")
        centers = np.column_stack((x, y)) / scale
        tangents = np.column_stack((-ny, nx)) / normal_lengths[:, None]
        half_edges = tangents * lengths[:, None] / (2 * scale)
        density = real + 1j * imag
        magnitude = np.abs(density)
        phase = np.where(magnitude > 0, np.degrees(np.angle(density)), np.nan)
        channels.append(dict(label=label,
                             segments=np.stack((centers - half_edges, centers + half_edges), axis=1),
                             magnitude=magnitude, phase=phase))
    return unit_label, channels


class MplCanvas(FigureCanvas):
    def __init__(self, parent=None, width=6, height=5, dpi=100):
        self.fig = Figure(figsize=(width, height), dpi=dpi, layout="constrained")
        self.ax = self.fig.add_subplot(111)
        super().__init__(self.fig)
        self.setParent(parent)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.updateGeometry()


class _SolveWorker(QObject):
    frequency_completed = Signal(int, float, object, object)
    telemetry = Signal(object)
    progress = Signal(int, str)
    finished = Signal(object, str)
    canceled = Signal(str)
    error = Signal(str)

    def __init__(
        self,
        snapshot: 'Dict[str, Any]',
        source_path: 'str',
        base_dir: 'str',
        frequencies: 'List[float]',
        elevations: 'List[float]',
        units: 'str',
        quality_thresholds: 'Dict[str, float | int]',
        mesh_certification: 'bool' = True,
        cfie_alpha: 'float' = 0.0,
        abort_event: 'Optional[Any]' = None,
        scattering_mode: 'str' = "monostatic",
        observation_angles: 'Optional[List[float]]' = None,
        solver_kind: 'str' = "2d",
        accuracy_target: 'str' = "standard",
        lu_precision: 'str' = "double",
        solver_method: 'str' = "direct",
        preflight_setup=None,
        execution_options=None,
        bor_options=None,
        checkpoint_directory=None,
        recovery_root=None,
        recovery_context=None,
        run_id=0,
    ):
        super().__init__()
        self.run_id = run_id
        self.solver_kind = str(solver_kind)
        from ghost_backend.bor.options import validate_options as validate_bor_options
        self.bor_options = validate_bor_options(bor_options or {})
        from ghost_backend.runs.controls import specified_mesh_snapshot
        snapshot = specified_mesh_snapshot(snapshot, preflight_setup or {})
        self.snapshot = snapshot
        self.source_path = source_path
        self.base_dir = base_dir
        self.frequencies = frequencies
        self.elevations = elevations
        self.units = units
        self.quality_thresholds = dict(quality_thresholds)
        self.mesh_certification = bool(mesh_certification)
        self.mesh_policy = accuracy_target_policy(accuracy_target)
        self.lu_precision = lu_precision
        self.solver_method = solver_method
        from ghost_backend.execution.options import validate_options, from_environment
        self.execution_options = (validate_options(execution_options if execution_options is not None else from_environment())
                                  if self.solver_kind == '2d' else None)
        # Accepted for older callers only. Desktop runs always compute fresh;
        # a supplied legacy cache directory must never enable persistence.
        self.checkpoint_directory = None
        self.recovery_root = recovery_root
        self.recovery_context = copy.deepcopy(recovery_context or {})
        self.recovery = None
        self.preflight_setup = preflight_setup
        self.cfie_alpha = float(cfie_alpha)
        self.abort_event = abort_event
        self.scattering_mode = str(scattering_mode)
        self.observation_angles = observation_angles

    def _on_progress(self, done_steps: 'int', total_steps: 'int', message: 'str') -> 'None':
        if total_steps <= 0:
            pct = -1  # Unknown work: the desktop uses an activity indicator.
        else:
            pct = int(round(100.0 * float(done_steps) / float(total_steps)))
            pct = max(0, min(100, pct))
        self.progress.emit(pct, message)

    def _on_frequency_complete(self, frequency, result):
        # Only display arrays and short mesh notices cross the Qt thread boundary. A parallel
        # worker saved the complete fields in this run's own recovery folder.
        mesh_lines = []
        try:
            if result is None:
                result = self.recovery.load(frequency)
            mesh_lines = specified_mesh_lines(result.get("metadata", {}))
            curves = _rcs_curve_data(result)
        except Exception:
            _LOGGER.exception("Could not prepare the live plot at %g GHz", frequency)
            curves = {}
        self.frequency_completed.emit(self.run_id, frequency, curves, mesh_lines)

    def _run_bor(self):
        from ghost_backend.twod.samples import compact_samples
        with compact_samples():
            return self._run_bor_compact()

    def _run_bor_compact(self):
        """BoR (axisymmetric) route: elevations are ASPECT angles from the +z
        rotation axis. The displayed BoR CFIE value is passed unchanged."""

        if self.scattering_mode == "bistatic":
            raise ValueError("Bistatic sweeps are not supported by the BoR "
                             "solver yet; use Monostatic.")
        kwargs = self._bor_arguments()
        solve = (solve_monostatic_rcs_bor_certified if self.mesh_certification
                 else solve_monostatic_rcs_bor_survey)
        from ghost_backend.execution.fresh_sweep import run_fresh
        return run_fresh(solve, kwargs, self.bor_options, 'double', self.mesh_certification,
                         solver_kind='bor', frequency_workers='auto', recovery=self.recovery,
                         on_frequency_complete=self._on_frequency_complete)

    def _bor_arguments(self):
        """One request definition for input capture and actual execution."""
        kwargs = dict(
            geometry_snapshot=self.snapshot,
            frequencies_ghz=self.frequencies,
            elevations_deg=self.elevations,
            geometry_units=self.units,
            material_base_dir=self.base_dir,
            cfie_alpha=self.cfie_alpha,
            abort_event=self.abort_event,
            bor_options=self.bor_options,
            progress_callback=self._on_progress,
        )
        if self.mesh_certification:
            kwargs['mesh_convergence_policy'] = self.mesh_policy
        return kwargs

    def _run_2d(self, snapshot, progress_callback):
        from ghost_backend.linalg.refined_lu import linear_precision
        from ghost_backend.twod.samples import compact_samples
        with linear_precision(self.lu_precision), compact_samples():
            return self._run_2d_with_precision(snapshot, progress_callback)

    def _run_2d_with_precision(self, snapshot, progress_callback):
        """Run the selected 2-D mode with optional mesh certification."""

        mesh_policy = self.mesh_policy
        if self.solver_method == "experimental_cpu" and self.scattering_mode != "monostatic":
            raise ValueError("Experimental CPU requires 2D monostatic scattering.")
        if self.scattering_mode == "bistatic":
            if not self.observation_angles:
                raise ValueError(
                    "Bistatic mode requires at least one observation angle."
                )
            solve_bistatic = (
                solve_bistatic_rcs_2d_certified
                if self.mesh_certification
                else solve_bistatic_rcs_2d_survey
            )
            bistatic_kwargs = dict(
                max_panels=_MAX_PANELS_2D,
                geometry_snapshot=snapshot,
                frequencies_ghz=self.frequencies,
                incidence_angles_deg=self.elevations,
                observation_angles_deg=self.observation_angles,
                geometry_units=self.units,
                material_base_dir=self.base_dir,
                progress_callback=progress_callback,
                quality_thresholds=self.quality_thresholds,
                abort_event=self.abort_event,
            )
            if self.mesh_certification:
                bistatic_kwargs["mesh_convergence_policy"] = mesh_policy
            from ghost_backend.execution.fresh_sweep import run_fresh
            return run_fresh(solve_bistatic, bistatic_kwargs, self.execution_options, self.lu_precision,
                             self.mesh_certification, frequency_workers='auto', recovery=self.recovery,
                             on_frequency_complete=self._on_frequency_complete)
        if self.scattering_mode != "monostatic":
            raise ValueError(
                f"Unsupported 2-D scattering mode {self.scattering_mode!r}."
            )
        solve_monostatic = (
            solve_monostatic_rcs_2d_certified
            if self.mesh_certification
            else solve_monostatic_rcs_2d_survey
        )
        monostatic_kwargs = self._monostatic_2d_arguments(snapshot, progress_callback)
        from ghost_backend.execution.fresh_sweep import run_fresh
        return run_fresh(solve_monostatic, monostatic_kwargs, self.execution_options,
                         self.lu_precision, self.mesh_certification, frequency_workers='auto', recovery=self.recovery,
                         on_frequency_complete=self._on_frequency_complete)

    def _monostatic_2d_arguments(self, snapshot, progress_callback):
        """Capture the full numerical request for a fresh run."""
        monostatic_kwargs = dict(
            max_panels=_MAX_PANELS_2D,
            solver_method=self.solver_method,
            geometry_snapshot=snapshot,
            frequencies_ghz=self.frequencies,
            elevations_deg=self.elevations,
            geometry_units=self.units,
            material_base_dir=self.base_dir,
            progress_callback=progress_callback,
            quality_thresholds=self.quality_thresholds,
            abort_event=self.abort_event,
        )
        if self.mesh_certification:
            monostatic_kwargs["mesh_convergence_policy"] = self.mesh_policy
        return monostatic_kwargs

    @Slot()
    def run(self):
        from ghost_backend.execution.options import (
            cpu_allocation_scope, execution_scope, fresh_cpu_budget, validate_for_run,
        )
        try:
            with cpu_allocation_scope(fresh_cpu_budget(interactive=True)):
                if self.solver_kind == '2d':
                    validate_for_run(self.execution_options, self.solver_method, self.lu_precision, self.scattering_mode)
                    with execution_scope(self.execution_options, limit_blas=True):
                        return self._execute_run()
                return self._execute_run()
        except Exception as exc:
            self.error.emit(self._recovery_message(str(exc)))

    def _recovery_message(self, message):
        if self.recovery is not None:
            if self.recovery.manifest['state'] == 'running':
                try:
                    self.recovery.status('interrupted' if self.abort_event is not None and self.abort_event.is_set()
                                         else 'failed', message)
                except OSError:
                    pass
            if self.recovery.completed():
                return str(message) + '\nCompleted frequencies are available in: ' + str(self.recovery.directory)
        return str(message)

    def _execute_run(self):
        from ghost_backend.execution.metrics import progress_listener
        from ghost_backend.twod.preparation import preparation_scope, sweep_mesh_scope
        if self.recovery_root:
            from ghost_backend.execution.recovery import RecoveryRun
            arguments = self._bor_arguments() if self.solver_kind=='bor' else self._monostatic_2d_arguments(self.snapshot, self._on_progress)
            if self.scattering_mode=='bistatic':
                arguments['incidence_angles_deg'] = arguments.pop('elevations_deg')
                arguments['observation_angles_deg'] = self.observation_angles
                arguments.pop('solver_method', None)
            self.recovery = RecoveryRun.create(self.recovery_root, arguments,
                self.bor_options if self.solver_kind=='bor' else self.execution_options,
                self.lu_precision, self.mesh_certification, solver_kind=self.solver_kind,
                source_path=self.source_path, context=self.recovery_context)
            captured = self.recovery.arguments({})
            self.snapshot, self.base_dir = captured['geometry_snapshot'], captured['material_base_dir']
            self.progress.emit(0, 'Recovery folder: ' + str(self.recovery.directory))
        with preparation_scope(), sweep_mesh_scope(self.frequencies), progress_listener(self.telemetry.emit):
            return self._execute_profiled_run()

    def _execute_profiled_run(self):
        try:
            if self.preflight_setup is not None:
                self.progress.emit(0, 'Checking geometry, dimensions, and material coverage\u2026')
                def checkpoint():
                    if self.abort_event is not None and self.abort_event.is_set():
                        raise InterruptedError('Setup check canceled.')
                check_run_setup(self.snapshot, self.base_dir, self.preflight_setup, checkpoint,
                                output_frequency_count=1 if self.recovery is not None else None)
                checkpoint()
            if self.solver_kind == "bor":
                result = self._run_bor()
            else:
                result = self._run_2d(self.snapshot, self._on_progress)
            if self.abort_event is not None and self.abort_event.is_set():
                raise InterruptedError("Solve canceled by user.")
        except InterruptedError as exc:
            self.canceled.emit(self._recovery_message(str(exc) or "Solve canceled by user."))
            return
        except Exception as exc:
            if self.abort_event is not None and self.abort_event.is_set():
                self.canceled.emit(self._recovery_message("Solve canceled by user."))
                return
            from ghost_backend.execution.failure import dense_rejection_lines
            details = dense_rejection_lines(getattr(exc, 'dense_mesh_rejections', ()))
            message = str(exc)
            setup = self.preflight_setup or {}
            if (self.solver_kind == '2d' and not self.mesh_certification
                    and (not self.execution_options['enforce_mesh_density'] or 'panels_per_primitive' in setup
                         or 'panels_per_wavelength' in setup)
                    and 'Polynomial near quadrature did not converge; refine the mesh' in message):
                setting = 'panels per wavelength' if 'panels_per_wavelength' in setup else 'N'
                message = f'Mesh too coarse. Increase {setting} and solve again.\n' + message
            self.error.emit(self._recovery_message('\n'.join([message, *details])))
            return
        metadata = dict(result.get("metadata", {}) or {})
        metadata.setdefault("geometry_units_in", self.units)
        result["metadata"] = metadata
        self.finished.emit(result, self.source_path)


class _BoundaryDensityWorker(QObject):
    """Compute one captured VV/HH density diagnostic off the GUI thread."""

    progress = Signal(int, str)
    finished = Signal(int, object)
    canceled = Signal(int, str)
    error = Signal(int, str)

    def __init__(
        self, *, run_id: int, snapshot: Dict[str, Any], source_path: str,
        base_dir: str, frequency_ghz: float, elevation_deg: float, units: str,
        snapshot_sha256: str, input_sha256: Dict[str, str],
        abort_event: threading.Event,
    ) -> None:
        super().__init__()
        self.run_id = int(run_id)
        self.snapshot = snapshot
        self.source_path = str(source_path)
        self.base_dir = str(base_dir)
        self.frequency_ghz = float(frequency_ghz)
        self.elevation_deg = float(elevation_deg)
        self.units = str(units)
        self.snapshot_sha256 = str(snapshot_sha256)
        self.input_sha256 = dict(input_sha256)
        self.abort_event = abort_event

    def _check_canceled(self) -> None:
        if self.abort_event.is_set():
            raise InterruptedError("Boundary-density calculation canceled by user.")

    @Slot()
    def run(self) -> None:
        try:
            channels = {}
            for index, (label, polarization) in enumerate((("VV", "TE"), ("HH", "TM"))):
                self._check_canceled()
                self.progress.emit(index * 45, f"Computing {label} boundary-integral density...")
                channels[label] = compute_boundary_densities(
                    max_panels=_MAX_PANELS_2D,
                    geometry_snapshot=self.snapshot,
                    frequency_ghz=self.frequency_ghz,
                    elevation_deg=self.elevation_deg,
                    polarization=polarization,
                    geometry_units=self.units,
                    material_base_dir=self.base_dir,
                    cfie_alpha=0.0,
                    abort_event=self.abort_event,
                )
            self._check_canceled()
            _verify_input_sha256(self.input_sha256)
            result = {
                "polarizations": ["VV", "HH"],
                "frequency_ghz": self.frequency_ghz,
                "cut_angle_deg": self.elevation_deg,
                "geometry_units_in": self.units,
                "density_coordinate_units": "meters",
                "geometry_source_path": self.source_path,
                "geometry_snapshot_sha256": self.snapshot_sha256,
                "input_files_sha256": dict(self.input_sha256),
                "channels": channels,
            }
            self.progress.emit(95, "Preparing boundary-density plots...")
        except InterruptedError as exc:
            self.canceled.emit(self.run_id, str(exc) or "Boundary-density calculation canceled by user.")
            return
        except Exception as exc:
            if self.abort_event.is_set():
                self.canceled.emit(self.run_id, "Boundary-density calculation canceled by user.")
            else:
                self.error.emit(self.run_id, str(exc))
            return
        self.finished.emit(self.run_id, result)


from ghost_backend.runs.setup import (
    DEFAULT_QUALITY, HALF_OUTLINE, RunSetupMixin, check_run_setup, looks_like_half_outline,
)


class SolverTab(RunSetupMixin, QWidget):


    files_exported = Signal(list, str)

    def __init__(self, geometry_tab=None, parent=None):
        super().__init__(parent)
        self.setObjectName("ghostSolverTab")
        self.geometry_tab = geometry_tab
        self._mesh_workflow_kind = '2d_monostatic'
        self._mesh_workflow_by_kind = {
            '2d_monostatic': 'automatic', '2d_bistatic': 'check', 'bor': 'check',
        }
        self.last_result: 'Optional[Dict[str, Any]]' = None
        self._plot_source = None
        self._result_curves = {}
        self._result_axes = {}
        self.last_source_path: 'str' = ""
        self.last_solve_context: 'Optional[Dict[str, Any]]' = None
        self._pending_solve_context: 'Optional[Dict[str, Any]]' = None
        self._solve_thread: 'Optional[QThread]' = None
        self._solve_worker: 'Optional[_SolveWorker]' = None
        self._solve_run_serial: 'int' = 0
        self._active_solve_run_id: 'Optional[int]' = None
        self._is_solving: 'bool' = False
        self._solver_progress_percent = 0
        self._solver_progress_indeterminate = False
        self._solver_finishing = False
        self._remaining_frequencies = Counter()
        self._completed_frequency_count = 0
        self._requested_frequency_count = 0
        self._abort_event: 'Optional[threading.Event]' = None
        self._pending_density_context: 'Optional[Dict[str, Any]]' = None
        self._density_thread: 'Optional[QThread]' = None
        self._density_worker: 'Optional[_BoundaryDensityWorker]' = None
        self._density_abort_event: 'Optional[threading.Event]' = None
        self._density_run_serial: 'int' = 0
        self._active_density_run_id: 'Optional[int]' = None
        self._is_computing_density: 'bool' = False
        self.last_density_result: 'Optional[Dict[str, Any]]' = None
        self.last_density_context: 'Optional[Dict[str, Any]]' = None
        self._last_density_stale = False
        self._preview_kind = None
        self._preview_uses_geometry_tab = False
        self._preview_geometry_stale = False
        self._preview_curves = {}
        self._preview_mesh_lines = []
        self._preview_frequencies = []
        self._curve_colors = None
        self._preview_outcome = ""
        self._preview_draw = QTimer(self)
        self._preview_draw.setSingleShot(True)
        self._preview_draw.setInterval(120)
        self._preview_draw.timeout.connect(self._refresh_preview_chart)
        self._plot_theme: 'Optional[Dict[str, str]]' = None
        self._last_result_stale: 'bool' = False

        splitter = QSplitter(Qt.Horizontal)
        splitter.addWidget(self._build_left_panel())
        splitter.addWidget(self._build_right_panel())
        splitter.setSizes([400, 700])
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)

        root = QHBoxLayout(self)
        root.addWidget(splitter)

        self._update_mode_enables()
        self._select_result_view("rcs")
        self._on_solver_kind_changed()
        dirty_signal = getattr(self.geometry_tab, "dirty_changed", None)
        if dirty_signal is not None:
            dirty_signal.connect(self._on_geometry_dirty_changed)
        geometry_signal = getattr(self.geometry_tab, "geometry_changed", None)
        if geometry_signal is not None:
            geometry_signal.connect(self._on_geometry_changed)

    @Slot()
    def _on_geometry_changed(self) -> 'None':
        self._mark_geometry_dependent_results_stale()
        self._sync_geometry_source()
        self._update_run_output_note()
        self._update_run_dimensions()

    @Slot(bool)
    def _on_geometry_dirty_changed(self, dirty: 'bool') -> 'None':
        if not dirty:
            return


        self._mark_geometry_dependent_results_stale()

    def _mark_geometry_dependent_results_stale(self) -> 'None':
        pending = self._pending_solve_context
        if pending is not None and bool(pending.get("uses_geometry_tab", False)):
            pending["geometry_stale"] = True
        if self._preview_uses_geometry_tab:
            self._preview_geometry_stale = True
            if self.cmb_result_view.currentData() == "preview":
                self._set_preview_details()
        density = self._pending_density_context
        if density is not None and bool(density.get("uses_geometry_tab", False)):
            density["geometry_stale"] = True
        if self.last_density_result is not None and (self.last_density_context or {}).get("uses_geometry_tab"):
            self._last_density_stale = True
            if self.cmb_result_view.currentData() in ("density_abs", "density_phase"):
                self.lbl_result_details.setText(self._density_result_text())
        if (
            self.last_result is not None
            and self.last_solve_context is not None
            and bool(self.last_solve_context.get("uses_geometry_tab", False))
        ):
            self._last_result_stale = True
            self._sync_export_state()
            self.lbl_status.setText(
                "Geometry changed after the last solve. Run the solver again before export."
            )

    def _sync_export_state(self) -> 'None':
        stale = bool(self._last_result_stale)
        self.btn_export.setText(
            "Export Last Result (Stale)" if stale else "Export Last Result"
        )
        self.btn_export.setEnabled(
            not self._job_is_active()
            and self.last_result is not None
            and self.cmb_result_view.currentData() != "preview"
            and not stale
        )

    @staticmethod
    def _thread_is_running(thread: 'Optional[QThread]') -> 'bool':
        if thread is None:
            return False
        try:
            probe = getattr(thread, "isRunning", None)
            return bool(callable(probe) and probe())
        except RuntimeError:

            return False

    def _job_is_active(self) -> 'bool':
        """Include terminal QThread teardown before controls may re-enable."""

        return bool(
            self._is_solving
            or self._is_computing_density
            or self._thread_is_running(self._solve_thread)
            or self._thread_is_running(self._density_thread)
        )

    def job_is_running(self) -> 'bool':
        """Include worker shutdown windows so a host cannot destroy QThreads."""

        return self._job_is_active()

    def _result_is_current_for_export(
        self,
        result: 'Dict[str, Any]',
        solve_context: 'Optional[Dict[str, Any]]',
    ) -> 'bool':
        """Return whether a confirmed export still targets the active result."""

        return bool(
            not self._last_result_stale
            and self.last_result is result
            and self.last_solve_context is solve_context
        )

    def apply_plot_theme(
        self, *, background: 'str', text: 'str', grid: 'str'
    ) -> 'None':
        """Apply embedding-shell colors while preserving standalone defaults."""

        was_dark = self._plot_is_dark()
        self._plot_theme = {
            "background": str(background),
            "text": str(text),
            "grid": str(grid),
        }
        # Matplotlib tints its navigation icons from the toolbar palette when
        # it creates them. GRIM can apply or switch its theme after that.
        toolbar = self.toolbar
        palette = toolbar.palette()
        palette.setColor(toolbar.backgroundRole(), QColor(background))
        palette.setColor(toolbar.foregroundRole(), QColor(text))
        toolbar.setPalette(palette)
        for _, _, image_name, callback in toolbar.toolitems:
            if image_name is not None:
                toolbar._actions[callback].setIcon(toolbar._icon(image_name + ".png"))
        if self._curve_colors is not None and self._plot_is_dark() != was_dark:
            self._show_result_view()        # in the colors for the other background
        self._apply_plot_theme_to_axes()
        self.canvas.draw_idle()

    def _plot_is_dark(self):
        return self._plot_theme is not None and QColor(self._plot_theme["background"]).lightnessF() < 0.5

    def _apply_plot_theme_to_axes(self) -> None:
        if self._plot_theme is None:
            return
        background = self._plot_theme["background"]
        text = self._plot_theme["text"]
        grid = self._plot_theme["grid"]
        self.canvas.fig.patch.set_facecolor(background)
        for ax in self.canvas.fig.axes:
            ax.set_facecolor(background)
            ax.title.set_color(text)
            ax.xaxis.label.set_color(text)
            ax.yaxis.label.set_color(text)
            if not ax.axison:
                for note in ax.texts:
                    note.set_color(text)
            ax.tick_params(axis="both", colors=text)
            for spine in ax.spines.values():
                spine.set_color(grid)
            if ax.get_label() != "<colorbar>":
                ax.grid(True, color=grid, alpha=0.45)
            legend = ax.get_legend()
            if legend is not None:
                legend.get_frame().set_facecolor(background)
                legend.get_frame().set_edgecolor(grid)
                for legend_text in legend.get_texts():
                    legend_text.set_color(text)

    def _build_left_panel(self) -> 'QWidget':
        panel = QWidget()
        outer = QVBoxLayout(panel)
        outer.setContentsMargins(0, 0, 0, 0)
        self.controls_scroll = QScrollArea(panel)
        self.controls_scroll.setObjectName("ghostSolverControlsScroll")
        self.controls_scroll.setWidgetResizable(True)
        self.controls_scroll.setFrameShape(QFrame.NoFrame)
        self.controls_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.controls_scroll.setMinimumHeight(160)
        controls = QWidget()
        controls.setObjectName("ghostSolverControlsContent")
        layout = QVBoxLayout(controls)
        self.controls_scroll.setWidget(controls)
        outer.addWidget(self.controls_scroll, 1)

        geometry_group = QGroupBox("Model")
        geometry_form = QFormLayout(geometry_group)
        geometry_form.setFieldGrowthPolicy(QFormLayout.AllNonFixedFieldsGrow)
        geometry_row = QWidget()
        geometry_row_layout = QHBoxLayout(geometry_row)
        geometry_row_layout.setContentsMargins(0, 0, 0, 0)
        self.edit_geo_path = QLineEdit()
        self.edit_geo_path.setAccessibleName("Geometry file")
        self.edit_geo_path.setToolTip("Choose a .geo file or leave the path empty to use the Geometry tab.")
        self.btn_browse_geo = QPushButton("Browse…")
        self.btn_browse_geo.setAccessibleName("Browse for a geometry file")
        geometry_row_layout.addWidget(self.edit_geo_path, 1)
        geometry_row_layout.addWidget(self.btn_browse_geo)
        geometry_form.addRow("Geometry", geometry_row)
        self.btn_use_tab = QPushButton("Use Geometry tab")
        geometry_form.addRow(self.btn_use_tab)
        layout.addWidget(geometry_group)

        sweep_group = QGroupBox("Sweep")
        sweep_form = QFormLayout(sweep_group)
        sweep_form.setFieldGrowthPolicy(QFormLayout.AllNonFixedFieldsGrow)

        self.cmb_solver_kind = QComboBox()
        self.cmb_solver_kind.addItem("2D (cylindrical, dBke)", userData="2d")
        self.cmb_solver_kind.addItem("BoR (axisymmetric, dBsm)", userData="bor")
        self.cmb_solver_kind.setToolTip(
            "2D: azimuth cut in the geometry plane (2D width).\n"
            "BoR: true 3-D RCS of a body of revolution. The drawing is the\n"
            "(rho, z) half-profile: x = radius >= 0, y = rotation axis, drawn\n"
            "from the +z axis end to the -z axis end. Enter radar azimuths\n"
            "and elevations; the body axis is horizontal toward azimuth 0.\n\n"
            "2D runs produce both VV (TE) and HH (TM). A zero-thickness sheet "
            "attached to a PEC body is unsupported for TE and prevents the "
            "combined run, even when TM alone is valid. Model an attached fin "
            "as a closed finite-thickness PEC contour."
        )
        self.cmb_solver_kind.currentIndexChanged.connect(self._on_solver_kind_changed)

        self.cmb_units = QComboBox()
        self.cmb_units.addItems(["inches", "meters"])
        self.cmb_units.setCurrentText("inches")

        self.mesh_workflow_widget = QWidget()
        mesh_form = QFormLayout(self.mesh_workflow_widget)
        mesh_form.setContentsMargins(0, 0, 0, 0)
        mesh_form.setFieldGrowthPolicy(QFormLayout.AllNonFixedFieldsGrow)
        mesh_form.setRowWrapPolicy(QFormLayout.WrapLongRows)
        self.cmb_mesh_workflow = QComboBox()
        self.cmb_mesh_workflow.setAccessibleName('Mesh workflow')
        mesh_form.addRow('Mesh workflow', self.cmb_mesh_workflow)
        self.cmb_mesh_workflow.addItem('Solve specified mesh', 'single')
        self.cmb_mesh_workflow.addItem('Check specified mesh', 'check')
        self.cmb_mesh_workflow.addItem('Find converged mesh automatically', 'automatic')
        # Preserve the previous checked/adaptive startup policy, now explicit.
        self.cmb_mesh_workflow.setCurrentIndex(2)
        self.cmb_mesh_workflow.setToolTip(
            'A mesh comparison checks numerical agreement, not correctness of the physical model. '
            'All workflows retain algebraic quality checks. Changing this choice preserves '
            'the selected linear solver, specified-mesh order, and corner grading.')
        self.lbl_mesh_workflow = QLabel()
        self.lbl_mesh_workflow.setWordWrap(True)
        self.lbl_linear_solver = QLabel()
        self.lbl_linear_solver.setWordWrap(True)

        self.btn_tools = QToolButton()
        self.btn_tools.setText("Advanced")
        self.btn_tools.setCheckable(True)
        self.btn_tools.setChecked(False)
        self.btn_tools.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
        self.btn_tools.setArrowType(Qt.RightArrow)

        self.tools_widget = QWidget()
        tools_form = QFormLayout(self.tools_widget)
        tools_form.setContentsMargins(0, 0, 0, 0)
        tools_form.setFieldGrowthPolicy(QFormLayout.AllNonFixedFieldsGrow)
        tools_form.setRowWrapPolicy(QFormLayout.WrapLongRows)
        self.advanced_form = tools_form
        self.tools_widget.setVisible(False)

        self.lbl_cfie_alpha = QLabel("BoR CFIE alpha")
        self.edit_cfie_alpha = QLineEdit("0.0")
        self.edit_cfie_alpha.setEnabled(False)
        self.edit_cfie_alpha.setToolTip(
            "BoR closed-PEC CFIE coupling, strictly between 0 and 1 "
            "(0.5 recommended). Use the explicit solver API when pure EFIE "
            "is intended."
        )

        self.cmb_freq_mode = QComboBox()
        self.cmb_freq_mode.addItems(["List", "Range"])
        self.cmb_freq_mode.setCurrentIndex(1)
        self.edit_freq_list = QLineEdit("1.0, 3.0, 10.0")
        self.edit_freq_start = QLineEdit("1.0")
        self.edit_freq_stop = QLineEdit("10.0")
        self.edit_freq_step = QLineEdit("1.0")

        self.cmb_elev_mode = QComboBox()
        self.cmb_elev_mode.addItems(["List", "Range"])
        self.cmb_elev_mode.setCurrentIndex(1)
        self.edit_elev_list = QLineEdit("0, 30, 60, 90, 120, 150, 180")
        self.edit_elev_start = QLineEdit("0")
        self.edit_elev_stop = QLineEdit("360")
        self.edit_elev_step = QLineEdit("1")

        # The legacy elev controls above specify incident azimuths in 2D.
        # BoR uses them as radar azimuths and adds a separate elevation axis.
        self.cmb_bor_elev_mode = QComboBox()
        self.cmb_bor_elev_mode.addItems(["List", "Range"])
        self.edit_bor_elev_list = QLineEdit("0")
        self.edit_bor_elev_start = QLineEdit("-90")
        self.edit_bor_elev_stop = QLineEdit("90")
        self.edit_bor_elev_step = QLineEdit("5")
        self.edit_bor_elev_list.setToolTip(
            "Radar elevations in degrees, from -90 to 90. "
            "Use commas or spaces between discrete values."
        )

        self.cmb_scatter_mode = QComboBox()
        self.cmb_scatter_mode.addItem("Monostatic", userData="monostatic")
        self.cmb_scatter_mode.addItem("Bistatic", userData="bistatic")
        self.cmb_scatter_mode.setToolTip(
            "Monostatic: backscatter (obs = inc). "
            "Bistatic: specify separate observation angles."
        )

        self.cmb_obs_mode = QComboBox()
        self.cmb_obs_mode.addItems(["List", "Range"])
        self.edit_obs_angles = QLineEdit("0, 30, 60, 90, 120, 150, 180")
        self.edit_obs_start = QLineEdit("0")
        self.edit_obs_stop = QLineEdit("180")
        self.edit_obs_step = QLineEdit("1")
        self.cmb_obs_mode.setToolTip(
            "Observation angles in degrees. The incident angle gives backscatter. "
            "Adding 180° gives forward scatter."
        )
        self.edit_obs_angles.setToolTip("Enter observation angles in degrees, separated by commas or spaces.")
        self.edit_obs_angles.setAccessibleName("Observation azimuth list in degrees")
        self.lbl_obs_angles = QLabel("Observation azimuth (°)")
        self.lbl_obs_angles.setBuddy(self.cmb_obs_mode)
        # The azimuths are looks in a monostatic run and transmitters in a bistatic one. Each keeps its own.
        self._azimuths_of = "monostatic"
        self._azimuth_entries = {"bistatic": (0, "0", "0", "360", "1")}
        self.cmb_scatter_mode.currentIndexChanged.connect(self._on_scatter_mode_changed)

        def sweep_range(quantity, start, stop, step):
            row = QWidget()
            fields = QHBoxLayout(row)
            fields.setContentsMargins(0, 0, 0, 0)
            for name, editor in (("Start", start), ("Stop", stop), ("Step", step)):
                label = QLabel(name)
                label.setBuddy(editor)
                editor.setAccessibleName(f"{quantity} {name.lower()}")
                fields.addWidget(label)
                fields.addWidget(editor, 1)
            return row

        self.freq_sweep_row = sweep_range("Frequency in GHz", self.edit_freq_start, self.edit_freq_stop, self.edit_freq_step)
        self.elev_sweep_row = sweep_range("Azimuth in degrees", self.edit_elev_start, self.edit_elev_stop, self.edit_elev_step)
        self.bor_elev_sweep_row = sweep_range("Elevation in degrees", self.edit_bor_elev_start, self.edit_bor_elev_stop, self.edit_bor_elev_step)
        self.obs_sweep_row = sweep_range("Observation azimuth in degrees", self.edit_obs_start, self.edit_obs_stop, self.edit_obs_step)
        self.lbl_run_dimensions = QLabel()
        self.lbl_run_dimensions.setAccessibleName("Size of the geometry")
        units_row = QWidget()
        units_layout = QHBoxLayout(units_row)
        units_layout.setContentsMargins(0, 0, 0, 0)
        units_layout.addWidget(self.cmb_units)
        units_layout.addWidget(self.lbl_run_dimensions, 1)
        geometry_form.addRow("Geometry units", units_row)
        geometry_form.addRow("Solver", self.cmb_solver_kind)
        geometry_form.addRow("Scattering", self.cmb_scatter_mode)
        self.cmb_accuracy_target = QComboBox()
        self.cmb_accuracy_target.addItem("Standard", "standard")
        self.cmb_accuracy_target.addItem("Tight (1% maximum complex change)", "tight")
        self.cmb_accuracy_target.setToolTip(
            "Sets the base/fine mesh comparison tolerances for both channels. "
            "These are numerical tolerances, not a guarantee about a reduced "
            "material model."
        )
        from ghost_backend.ui.bor_options import BorOptionsWidget
        self.bor_options_widget = BorOptionsWidget()
        self.bor_options_widget.setVisible(False)
        from ghost_backend.ui.twod_options import TwoDOptionsWidget
        self.twod_options_widget = TwoDOptionsWidget(mesh_form=mesh_form)
        self.twod_options_widget.changed.connect(self._update_run_policy)
        self.bistatic_options_widget = TwoDOptionsWidget(mesh_form=mesh_form, bistatic=True)
        self.bistatic_options_widget.changed.connect(self._update_run_policy)
        self.cmb_mesh_workflow.currentIndexChanged.connect(self._on_mesh_workflow_changed)
        self.btn_solver_report = QPushButton("Accuracy and performance report…")
        self.btn_solver_report.clicked.connect(self._show_solver_report)
        self.edit_freq_list.setAccessibleName("Frequency list in GHz")
        self.edit_elev_list.setAccessibleName("Azimuth list in degrees")
        self.edit_bor_elev_list.setAccessibleName("Elevation list in degrees")
        sweep_form.addRow("Frequency (GHz)", self.cmb_freq_mode)
        sweep_form.addRow(self.edit_freq_list)
        sweep_form.addRow(self.freq_sweep_row)
        self.lbl_angle_mode = QLabel("Azimuth (°)")
        sweep_form.addRow(self.lbl_angle_mode, self.cmb_elev_mode)
        sweep_form.addRow(self.edit_elev_list)
        sweep_form.addRow(self.elev_sweep_row)
        self.lbl_bor_elev_mode = QLabel("Elevation (°)")
        sweep_form.addRow(self.lbl_bor_elev_mode, self.cmb_bor_elev_mode)
        sweep_form.addRow(self.edit_bor_elev_list)
        sweep_form.addRow(self.bor_elev_sweep_row)
        self.lbl_bor_radar_frame = QLabel("The BoR axis is horizontal, with the nose toward azimuth 0°.")
        self.lbl_bor_radar_frame.setWordWrap(True)
        sweep_form.addRow(self.lbl_bor_radar_frame)
        sweep_form.addRow(self.lbl_obs_angles, self.cmb_obs_mode)
        sweep_form.addRow(self.edit_obs_angles)
        sweep_form.addRow(self.obs_sweep_row)
        mesh_form.addRow(self.lbl_mesh_workflow)
        tools_form.addRow("Comparison target", self.cmb_accuracy_target)
        tools_form.addRow(self.twod_options_widget)
        tools_form.addRow(self.bistatic_options_widget)
        tools_form.addRow(self.lbl_cfie_alpha, self.edit_cfie_alpha)
        tools_form.addRow(self.bor_options_widget)
        tools_form.addRow(self.lbl_linear_solver)
        tools_form.addRow(self.btn_solver_report)
        self.run_output_notice = QLabel()
        self.run_output_notice.setWordWrap(True)
        self.cmb_units.currentTextChanged.connect(self._update_run_dimensions)
        self.cmb_solver_kind.currentIndexChanged.connect(self._update_run_dimensions)
        self.edit_geo_path.textChanged.connect(self._update_run_dimensions)
        self.edit_geo_path.textChanged.connect(self._sync_geometry_source)
        self._sync_geometry_source()
        layout.addWidget(sweep_group)

        output_group = QGroupBox("Output")
        output_grid = QGridLayout(output_group)
        self.edit_output = QLineEdit()
        self.edit_output.setPlaceholderText("Automatic output path")
        self.edit_output.setToolTip("Leave empty for a unique .grim file beside the geometry or in Documents/GRIM Outputs.")
        self.btn_browse_output = QPushButton("Browse...")
        self.chk_export_after_solve = QCheckBox("Save .grim after solving")
        self.chk_export_after_solve.setChecked(True)
        self.edit_output.setAccessibleName("GRIM output path")
        self.btn_browse_output.setAccessibleName("Browse for an output file")
        output_grid.addWidget(self.chk_export_after_solve, 0, 0, 1, 2)
        output_grid.addWidget(self.edit_output, 1, 0)
        output_grid.addWidget(self.btn_browse_output, 1, 1)
        self.run_output_notice.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Maximum)
        output_grid.addWidget(self.run_output_notice, 2, 0, 1, 2)
        output_grid.setColumnStretch(0, 1)
        layout.addWidget(output_group)
        self.edit_output.textChanged.connect(self._update_run_output_note)
        self.edit_geo_path.textChanged.connect(self._update_run_output_note)
        self.chk_export_after_solve.toggled.connect(self._update_run_output_note)
        for combo in (self.cmb_scatter_mode, self.cmb_elev_mode):
            combo.currentIndexChanged.connect(self._update_run_output_note)
        for entry in (self.edit_elev_list, self.edit_elev_start, self.edit_elev_stop, self.edit_elev_step):
            entry.textChanged.connect(self._update_run_output_note)
        self._update_run_output_note()
        layout.addWidget(self.btn_tools)
        layout.addWidget(self.tools_widget)
        layout.addStretch(1)

        btn_row = QHBoxLayout()
        self.btn_run = QPushButton("Run Solver")
        self.btn_run.setObjectName("ghostRunSolver")
        self.btn_cancel = QPushButton("Cancel")
        self.btn_cancel.setEnabled(False)
        self.btn_export = QPushButton("Export Last Result")
        self.btn_recover = QPushButton("Recover Completed Run")
        self.btn_recover.setToolTip('Open completed frequencies from an interrupted run. This does not resume a solve.')
        self.btn_currents = QPushButton("Boundary Densities")
        self.btn_currents.setToolTip(
            "Plot VV/HH boundary-integral density magnitude and phase on the "
            "geometry at the first frequency and incidence angle. "
            "These are formulation-specific layer densities, not surface currents."
        )
        btn_row.addWidget(self.btn_run, 1)
        btn_row.addWidget(self.btn_cancel)
        tools_form.addRow(self.btn_recover)
        tools_form.addRow(self.btn_currents)
        outer.addWidget(self.mesh_workflow_widget)
        outer.addLayout(btn_row)

        self.lbl_progress = QLabel()
        self.lbl_progress.setWordWrap(True)
        self.lbl_progress.hide()
        outer.addWidget(self.lbl_progress)

        progress_row = QHBoxLayout()
        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        progress_row.addWidget(self.progress, 1)
        self.lbl_frequency_count = QLabel()
        self.lbl_frequency_count.hide()
        progress_row.addWidget(self.lbl_frequency_count)
        outer.addLayout(progress_row)

        self.lbl_status = QLabel("Ready.")
        self.lbl_status.setWordWrap(True)
        outer.addWidget(self.lbl_status)

        self.btn_browse_geo.clicked.connect(self._browse_geo)
        self.btn_use_tab.clicked.connect(self._use_geometry_tab)
        self.btn_browse_output.clicked.connect(self._browse_output)
        self.btn_run.clicked.connect(self._run_solver)
        self.btn_cancel.clicked.connect(self._cancel_solver)
        self.btn_export.clicked.connect(self._export_last_result)
        self.btn_recover.clicked.connect(self._recover_completed_run)
        self.btn_currents.clicked.connect(self._compute_currents)
        self.btn_tools.toggled.connect(self._toggle_tools)
        self.cmb_freq_mode.currentIndexChanged.connect(self._update_mode_enables)
        self.cmb_elev_mode.currentIndexChanged.connect(self._update_mode_enables)
        self.cmb_bor_elev_mode.currentIndexChanged.connect(self._update_mode_enables)
        self.cmb_obs_mode.currentIndexChanged.connect(self._update_mode_enables)

        return panel

    def _build_right_panel(self) -> 'QWidget':
        panel = QWidget()
        layout = QVBoxLayout(panel)

        view_row = QHBoxLayout()
        self.lbl_result_view = QLabel("Results")
        view_row.addWidget(self.lbl_result_view)
        self.cmb_result_view = QComboBox()
        self.cmb_result_view.addItem("RCS", "rcs")
        self.cmb_result_view.addItem("Boundary density magnitude", "density_abs")
        self.cmb_result_view.addItem("Boundary density phase", "density_phase")
        self.cmb_result_view.setEnabled(False)
        self.cmb_result_view.currentIndexChanged.connect(self._show_result_view)
        view_row.addWidget(self.cmb_result_view)
        view_row.addStretch(1)
        view_row.addWidget(self.btn_export)
        layout.addLayout(view_row)
        self.lbl_result_details = QLabel()
        self.lbl_result_details.setWordWrap(True)
        layout.addWidget(self.lbl_result_details)
        self.canvas = MplCanvas(panel)
        self.toolbar = NavigationToolbar(self.canvas, panel)
        layout.addWidget(self.toolbar)
        layout.addWidget(self.canvas, stretch=1)
        return panel

    def _browse_geo(self):
        fname, _ = QFileDialog.getOpenFileName(
            self, "Select Geometry File", "", "Geometry Files (*.geo);;All Files (*)"
        )
        if not fname:
            return
        self.edit_geo_path.setText(fname)

    def _sync_geometry_source(self):
        has_override = bool(self.edit_geo_path.text().strip())
        self.btn_use_tab.setVisible(has_override and self.geometry_tab is not None)
        source = getattr(self.geometry_tab, "loaded_path", None)
        if self.geometry_tab is None:
            placeholder = "Choose a .geo file"
        elif source:
            placeholder = f"Geometry tab · {Path(source).name}"
        else:
            placeholder = "Current Geometry tab"
        self.edit_geo_path.setPlaceholderText(placeholder)

    def _use_geometry_tab(self):
        self.edit_geo_path.clear()

    def _browse_output(self):
        suggested = self.edit_output.text().strip()
        if not suggested:
            suggested = self._resolve_output_path("", self.last_source_path)
        fname, _ = QFileDialog.getSaveFileName(
            self, "Select Output .grim", suggested, "GRIM Files (*.grim);;All Files (*)"
        )
        if not fname:
            return
        self.edit_output.setText(fname)

    @staticmethod
    def _documents_output_dir() -> 'Path':
        locations = getattr(QStandardPaths, "StandardLocation", QStandardPaths)
        documents = str(
            QStandardPaths.writableLocation(locations.DocumentsLocation) or ""
        ).strip()
        base = Path(documents).expanduser() if documents else Path.home() / "Documents"
        return base / "GRIM Outputs"

    def _default_output_dir(self, source_path):
        if str(source_path or "").strip():
            return Path(source_path).expanduser().resolve().parent
        return self._documents_output_dir()

    def _resolve_output_path(self, requested: 'str', source_path: 'str') -> 'str':
        """Resolve an explicit path or create a collision-free desktop default."""

        source = Path(str(source_path or "")).expanduser()
        default_dir = self._default_output_dir(source_path)
        text = str(requested or "").strip()
        if text:
            candidate = Path(text).expanduser()
            if not candidate.is_absolute():
                candidate = default_dir / candidate
            return os.path.abspath(_ensure_grim_ext(str(candidate)))

        default_dir.mkdir(parents=True, exist_ok=True)
        stem = source.stem if str(source_path or "").strip() else "rcs"
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        candidate = default_dir / f"{stem}_rcs_{timestamp}.grim"
        suffix = 2
        while candidate.exists():
            candidate = default_dir / f"{stem}_rcs_{timestamp}_{suffix}.grim"
            suffix += 1
        return str(candidate.resolve())

    def _confirm_export_replacements(self, paths: 'List[str]') -> 'bool':
        existing = [path for path in paths if os.path.exists(path)]
        if not existing:
            return True
        shown = "\n".join(f"  {path}" for path in existing[:8])
        if len(existing) > 8:
            shown += f"\n  ... and {len(existing) - 8} more"
        buttons = getattr(QMessageBox, "StandardButton", QMessageBox)
        answer = QMessageBox.question(
            self,
            "Replace Existing GRIM Output?",
            "The following output already exists:\n\n"
            + shown
            + "\n\nReplace it? The previous file cannot be recovered from GRIM.",
            buttons.Yes | buttons.No,
            buttons.No,
        )
        return answer == buttons.Yes

    def _toggle_tools(self, checked: 'bool'):
        self.tools_widget.setVisible(bool(checked))
        self.btn_tools.setArrowType(Qt.DownArrow if checked else Qt.RightArrow)

    def _show_solver_report(self):
        if self.cmb_result_view.currentData() == "preview":
            QMessageBox.information(self, "Solve report", "Open a completed result to view its solve report.")
            return
        if self.last_result is None:
            QMessageBox.information(self, "Solve report", "Run a solve to see its accuracy and performance evidence.")
            return
        metadata = self.last_result.get("metadata", {})
        dialog = QMessageBox(self)
        dialog.setWindowTitle("Accuracy and performance")
        dialog.setText(solver_report_text(metadata))
        dialog.setDetailedText(json.dumps(metadata, indent=2, default=str))
        dialog.exec()

    def _update_mode_enables(self):
        busy = self._job_is_active()
        is_bor = self.cmb_solver_kind.currentData() == "bor"
        freq_discrete = self.cmb_freq_mode.currentIndex() == 0
        elev_discrete = self.cmb_elev_mode.currentIndex() == 0
        bor_elev_discrete = self.cmb_bor_elev_mode.currentIndex() == 0
        is_bistatic = not is_bor and self.cmb_scatter_mode.currentData() == "bistatic"
        obs_discrete = self.cmb_obs_mode.currentIndex() == 0
        self.lbl_obs_angles.setVisible(is_bistatic)
        self.cmb_obs_mode.setVisible(is_bistatic)
        self.cmb_obs_mode.setEnabled(is_bistatic and not busy)
        self.edit_obs_angles.setVisible(is_bistatic and obs_discrete)
        self.edit_obs_angles.setEnabled(is_bistatic and obs_discrete and not busy)
        self.obs_sweep_row.setVisible(is_bistatic and not obs_discrete)
        self.obs_sweep_row.setEnabled(is_bistatic and not obs_discrete and not busy)

        self.edit_freq_list.setVisible(freq_discrete)
        self.freq_sweep_row.setVisible(not freq_discrete)
        self.edit_elev_list.setVisible(elev_discrete)
        self.elev_sweep_row.setVisible(not elev_discrete)

        self.edit_freq_list.setEnabled(not busy and freq_discrete)
        self.edit_freq_start.setEnabled(not busy and not freq_discrete)
        self.edit_freq_stop.setEnabled(not busy and not freq_discrete)
        self.edit_freq_step.setEnabled(not busy and not freq_discrete)

        self.edit_elev_list.setEnabled(not busy and elev_discrete)
        self.edit_elev_start.setEnabled(not busy and not elev_discrete)
        self.edit_elev_stop.setEnabled(not busy and not elev_discrete)
        self.edit_elev_step.setEnabled(not busy and not elev_discrete)

        for widget in (self.lbl_bor_elev_mode, self.cmb_bor_elev_mode,
                       self.lbl_bor_radar_frame):
            widget.setVisible(is_bor)
        self.edit_bor_elev_list.setVisible(is_bor and bor_elev_discrete)
        self.bor_elev_sweep_row.setVisible(is_bor and not bor_elev_discrete)
        self.cmb_bor_elev_mode.setEnabled(not busy and is_bor)
        self.edit_bor_elev_list.setEnabled(not busy and is_bor and bor_elev_discrete)
        for widget in (self.edit_bor_elev_start, self.edit_bor_elev_stop,
                       self.edit_bor_elev_step):
            widget.setEnabled(not busy and is_bor and not bor_elev_discrete)

    def _parse_list(self, text: 'str', field_name: 'str') -> 'List[float]':
        tokens = [tok for tok in re.split(r"[,\s]+", text.strip()) if tok]
        if not tokens:
            raise ValueError(f"{field_name}: no values were provided.")
        values: 'List[float]' = []
        for tok in tokens:
            try:
                v = float(tok)
            except ValueError:
                raise ValueError(f"{field_name}: invalid numeric token '{tok}'.")
            if not math.isfinite(v):
                raise ValueError(f"{field_name}: non-finite value '{tok}' (NaN/Inf not allowed).")
            values.append(v)
        return values

    @staticmethod
    def _sweep_values(start_s: 'str', stop_s: 'str', step_s: 'str', field_name: 'str') -> 'Tuple[List[float], List[str]]':
        """Values start + i*step through stop, the last snapped to stop, and notes.

        Accumulating ``current += step`` drifted (8-12 GHz in 0.001 GHz steps
        ended at 11.999999999998). A step that does not divide the range still
        ends on stop, with a note.
        """
        try:
            start = float(start_s)
            stop = float(stop_s)
            step = abs(float(step_s))
        except ValueError:
            raise ValueError(f"{field_name}: start, stop, and step must be numeric.")
        if not (math.isfinite(start) and math.isfinite(stop) and math.isfinite(step)):
            raise ValueError(f"{field_name}: start, stop, and step must be finite (NaN/Inf not allowed).")
        if step <= 0.0:
            raise ValueError(f"{field_name}: step must be > 0.")

        signed_step = step if stop >= start else -step
        intervals = abs(stop - start) / step
        if not math.isfinite(intervals):
            raise ValueError(f"{field_name}: too many samples for the requested step.")
        # A step that divides the range to round-off (1e-9 of a step) does.
        count = int(math.floor(intervals + 1e-9))
        if count + 2 > 5000:
            raise ValueError(f"{field_name}: too many samples ({count + 1}).")
        values = [start + index * signed_step for index in range(count + 1)]
        notes: 'List[str]' = []
        snap_tol = 1e-9 * max(abs(step), abs(stop), abs(start), 1e-300)
        if abs(values[-1] - stop) <= snap_tol:
            values[-1] = stop
        else:
            notes.append(
                f"{field_name}: step {step:g} does not divide {start:g}..{stop:g}; "
                f"the last interval is {abs(stop - values[-1]):.12g} (stop {stop:g} was included)."
            )
            values.append(stop)
        # Twelve decimals remove the float noise of start + i*step without
        # moving any value a user could type.
        return [round(value, 12) + 0.0 for value in values], notes

    def _parse_sweep(self, start_s: 'str', stop_s: 'str', step_s: 'str', field_name: 'str') -> 'List[float]':
        """The values of a sweep. Notes are logged and kept for the status line."""
        values, notes = self._sweep_values(start_s, stop_s, step_s, field_name)
        for note in notes:
            _LOGGER.warning(note)
        self._sweep_notes = list(dict.fromkeys([*getattr(self, "_sweep_notes", []), *notes]))
        return values

    def _incident_azimuth_count(self) -> 'Optional[int]':
        """The number of incident azimuths, or None as long as the entries are not complete."""
        try:
            if self.cmb_elev_mode.currentIndex() == 0:
                values = self._parse_list(self.edit_elev_list.text(), "Azimuths")
            else:
                values, _ = self._sweep_values(self.edit_elev_start.text(), self.edit_elev_stop.text(),
                                               self.edit_elev_step.text(), "Azimuths")
        except ValueError:
            return None
        return len(set(values))

    def _collect_frequency_values(self) -> 'List[float]':
        if self.cmb_freq_mode.currentIndex() == 0:
            freqs = self._parse_list(self.edit_freq_list.text(), "Frequencies")
        else:
            freqs = self._parse_sweep(
                self.edit_freq_start.text(),
                self.edit_freq_stop.text(),
                self.edit_freq_step.text(),
                "Frequencies",
            )
        if any(f <= 0 for f in freqs):
            raise ValueError("Frequencies must be positive values in GHz.")
        return freqs

    def _collect_elevation_values(self) -> 'List[float]':
        # Retain the historical method name used by the 2D solver route.
        label = 'Azimuths'
        if self.cmb_elev_mode.currentIndex() == 0:
            return self._parse_list(self.edit_elev_list.text(), label)
        return self._parse_sweep(
            self.edit_elev_start.text(),
            self.edit_elev_stop.text(),
            self.edit_elev_step.text(),
            label,
        )

    def _collect_observation_values(self) -> 'List[float]':
        if self.cmb_obs_mode.currentIndex() == 0:
            return self._parse_list(self.edit_obs_angles.text(), "Observation angles")
        return self._parse_sweep(
            self.edit_obs_start.text(),
            self.edit_obs_stop.text(),
            self.edit_obs_step.text(),
            "Observation angles",
        )

    def _collect_bor_radar_grid(self) -> 'Dict[str, Any]':
        from ghost_backend.assembly.fields import validate_radar_grid

        if self.cmb_bor_elev_mode.currentIndex() == 0:
            elevations = self._parse_list(self.edit_bor_elev_list.text(), "Elevations")
        else:
            elevations = self._parse_sweep(
                self.edit_bor_elev_start.text(),
                self.edit_bor_elev_stop.text(),
                self.edit_bor_elev_step.text(),
                "Elevations",
            )
        azimuths = self._collect_elevation_values()
        # A full-circle sweep includes its closing look in 2D. BoR stores
        # unique directions, so omit that repeated endpoint for sweeps only.
        if (self.cmb_elev_mode.currentIndex() == 1 and len(azimuths) > 1
                and math.isclose(azimuths[-1] - azimuths[0], 360.0, abs_tol=1e-9)):
            azimuths = azimuths[:-1]
        try:
            azimuths, elevations = validate_radar_grid(azimuths, elevations)
        except ValueError as exc:
            message = str(exc).replace("AZIMUTHS_DEG", "Azimuths").replace("ELEVATIONS_DEG", "Elevations")
            raise ValueError(message) from exc
        if len(azimuths) * len(elevations) > 100000:
            raise ValueError("BoR radar grids support at most 100,000 azimuth/elevation looks.")
        return dict(azimuths_deg=azimuths, elevations_deg=elevations,
                    axis_az_deg=0.0, axis_el_deg=0.0, roll_deg=0.0)

    @staticmethod
    def _load_geometry_file_for_solver(
        path: 'str',
    ) -> 'Tuple[Dict[str, Any], str, str, str]':
        """Parse and identify the same stable bytes from an explicit .geo."""

        source_path = os.path.abspath(path)
        source = Path(source_path)
        before = source.stat()
        raw = source.read_bytes()
        after = source.stat()
        before_key = (
            int(before.st_size),
            int(before.st_mtime_ns),
            int(before.st_ctime_ns),
        )
        after_key = (
            int(after.st_size),
            int(after.st_mtime_ns),
            int(after.st_ctime_ns),
        )
        if before_key != after_key:
            raise RuntimeError(
                f"{source_path} changed while it was being read. Wait for the "
                "write to finish, then retry."
            )
        try:
            text = raw.decode("utf-8-sig")
        except UnicodeDecodeError as exc:
            raise UnicodeError(
                f"Geometry file is not valid UTF-8: {source_path}"
            ) from exc
        title, segments, ibcs_entries, dielectric_entries = parse_geometry(text)
        snapshot = build_geometry_snapshot(
            title, segments, ibcs_entries, dielectric_entries
        )
        return (
            snapshot,
            source_path,
            os.path.dirname(source_path),
            hashlib.sha256(raw).hexdigest(),
        )

    def _load_geometry_for_solver(self) -> 'Tuple[Dict[str, Any], str, str]':
        path = self.edit_geo_path.text().strip()
        if path:
            snapshot, source_path, base_dir, _source_sha256 = (
                self._load_geometry_file_for_solver(path)
            )
            return snapshot, source_path, base_dir

        if self.geometry_tab is None:
            raise ValueError("No geometry file selected and Geometry tab is unavailable.")

        snapshot = self.geometry_tab.get_geometry_snapshot()
        segment_count = int(snapshot.get("segment_count", 0))
        if segment_count <= 0:
            raise ValueError("No geometry loaded. Load a .geo file or use the Geometry tab first.")

        source_path = str(snapshot.get("source_path", "") or "")
        if not source_path:
            source_path = str(getattr(self.geometry_tab, "loaded_path", "") or "")
        base_dir = os.path.dirname(source_path) if source_path else os.getcwd()
        return snapshot, source_path, base_dir

    def _apply_job_state(self) -> 'None':
        busy = self._job_is_active()
        is_bor = (self.cmb_solver_kind.currentData() == "bor")
        is_bistatic = not is_bor and self.cmb_scatter_mode.currentData() == 'bistatic'
        self.lbl_angle_mode.setText("Incident azimuth (°)" if is_bistatic else "Azimuth (°)")
        self.btn_run.setEnabled(not busy)
        self.btn_recover.setEnabled(not busy)
        self._sync_export_state()
        self.btn_currents.setEnabled(not busy and not is_bor)
        self.btn_browse_geo.setEnabled(not busy)
        self.btn_use_tab.setEnabled(not busy)
        self.btn_browse_output.setEnabled(not busy)
        self.edit_geo_path.setEnabled(not busy)
        self.edit_output.setEnabled(not busy)
        self.cmb_solver_kind.setEnabled(not busy)
        self.cmb_units.setEnabled(not busy)
        self.cmb_scatter_mode.setEnabled(not busy and not is_bor)
        self.edit_cfie_alpha.setEnabled(not busy and is_bor)
        self.cmb_freq_mode.setEnabled(not busy)
        self.cmb_elev_mode.setEnabled(not busy)
        self._update_mode_enables()
        self.chk_export_after_solve.setEnabled(not busy)
        self.mesh_workflow_widget.setEnabled(not busy)
        self._sync_mesh_workflow()
        self.cmb_accuracy_target.setEnabled(not busy and self._mesh_check_enabled())
        self.bor_options_widget.setEnabled(not busy and is_bor)
        self.twod_options_widget.setVisible(not is_bor and not is_bistatic)
        self.twod_options_widget.setEnabled(not busy and not is_bor and not is_bistatic)
        self.bistatic_options_widget.setEnabled(not busy and is_bistatic)
        self._update_run_policy()
        self.btn_tools.setEnabled(not busy)
        self.btn_run.setText("Solving..." if self._is_solving else "Run Solver")
        self.btn_currents.setText(
            "Computing..."
            if self._is_computing_density
            else "Boundary Densities"
        )
        active_abort = None
        if self._is_solving:
            active_abort = self._abort_event
        elif self._is_computing_density:
            active_abort = self._density_abort_event
        self.btn_cancel.setEnabled(
            active_abort is not None and not active_abort.is_set()
        )

    def _set_solving_state(self, solving: 'bool') -> 'None':
        self._is_solving = bool(solving)
        self._apply_job_state()

    def _set_density_state(self, computing: 'bool') -> 'None':
        self._is_computing_density = bool(computing)
        self._apply_job_state()

    def _mesh_check_enabled(self):
        return self.cmb_mesh_workflow.currentData() != 'single'

    def _sync_mesh_workflow(self):
        kind = ('bor' if self.cmb_solver_kind.currentData() == 'bor' else
                '2d_' + str(self.cmb_scatter_mode.currentData()))
        if kind != self._mesh_workflow_kind:
            self._mesh_workflow_by_kind[self._mesh_workflow_kind] = self.cmb_mesh_workflow.currentData()
            self._mesh_workflow_kind = kind
            blocked = self.cmb_mesh_workflow.blockSignals(True)
            self.cmb_mesh_workflow.setCurrentIndex(self.cmb_mesh_workflow.findData(
                self._mesh_workflow_by_kind[kind]))
            self.cmb_mesh_workflow.blockSignals(blocked)
        available = kind == '2d_monostatic'
        self.cmb_mesh_workflow.model().item(self.cmb_mesh_workflow.findData('automatic')).setEnabled(available)
        workflow = self.cmb_mesh_workflow.currentData()
        self.twod_options_widget.set_mesh_workflow(workflow if available else None)
        single_bistatic = kind == '2d_bistatic' and workflow == 'single'
        self.bistatic_options_widget.set_mesh_workflow('single' if single_bistatic else None)
        self.bistatic_options_widget.setVisible(single_bistatic)

    def _on_mesh_workflow_changed(self, *_):
        if (self._mesh_workflow_kind != '2d_monostatic'
                and self.cmb_mesh_workflow.currentData() == 'automatic'):
            self.cmb_mesh_workflow.setCurrentIndex(self.cmb_mesh_workflow.findData('check'))
            return
        self._mesh_workflow_by_kind[self._mesh_workflow_kind] = self.cmb_mesh_workflow.currentData()
        self._sync_mesh_workflow()
        self._update_run_policy()

    def _update_run_policy(self, *_):
        is_bor = self.cmb_solver_kind.currentData() == 'bor'
        scattering = self.cmb_scatter_mode.currentData()
        self.cmb_accuracy_target.setEnabled(not self._job_is_active() and self._mesh_check_enabled())
        self.advanced_form.setRowVisible(self.cmb_accuracy_target, self._mesh_check_enabled())
        workflow = self.cmb_mesh_workflow.currentData()
        if workflow == 'single':
            message = 'One mesh per frequency, without a convergence check.'
        elif workflow == 'check':
            message = 'Compare with a finer mesh before publishing the result.'
        else:
            message = 'GHOST selects and checks the mesh.'
        if is_bor and workflow == 'single':
            message += ' Fourier-mode convergence is still checked.'
        self.lbl_mesh_workflow.setText(message)
        if is_bor:
            backend = 'BoR modal solver'
        elif scattering == 'bistatic':
            backend = self.bistatic_options_widget.factorization.currentText() if workflow == 'single' else 'Dense (2D bistatic)'
        else:
            backend = self.twod_options_widget.factorization.currentText()
        self.lbl_linear_solver.setVisible(is_bor or (scattering == 'bistatic' and workflow != 'single'))
        self.lbl_linear_solver.setText('Linear solver: ' + backend)

    def _on_scatter_mode_changed(self, _index: 'int' = 0) -> 'None':
        scattering = self.cmb_scatter_mode.currentData()
        if scattering != self._azimuths_of:
            texts = (self.edit_elev_list, self.edit_elev_start, self.edit_elev_stop, self.edit_elev_step)
            self._azimuth_entries[self._azimuths_of] = (
                self.cmb_elev_mode.currentIndex(), *(entry.text() for entry in texts))
            self._azimuths_of = scattering
            mode, *values = self._azimuth_entries[scattering]
            self.cmb_elev_mode.setCurrentIndex(mode)
            for entry, value in zip(texts, values):
                entry.setText(value)
        if hasattr(self, "btn_tools"):
            self._apply_job_state()

    def _on_solver_kind_changed(self, _index: 'int' = 0) -> 'None':
        is_bor = (self.cmb_solver_kind.currentData() == "bor")
        self.bor_options_widget.setVisible(is_bor)
        self.lbl_cfie_alpha.setVisible(is_bor)
        self.edit_cfie_alpha.setVisible(is_bor)
        if is_bor:

            self.cmb_scatter_mode.setCurrentIndex(0)
            try:
                current_alpha = float(self.edit_cfie_alpha.text().strip())
            except ValueError:
                current_alpha = 0.0
            if current_alpha == 0.0:
                self.edit_cfie_alpha.setText("0.5")
        else:


            self.edit_cfie_alpha.setText("0.0")
        self._apply_job_state()

    def _compute_currents(self) -> 'None':
        """Compute boundary-integral densities at first freq/elev for plotting."""
        if self._job_is_active():
            QMessageBox.information(
                self,
                "Boundary Densities",
                "A solver task is already running. Please wait or cancel it.",
            )
            return

        try:
            explicit_path = self.edit_geo_path.text().strip()
            if explicit_path:
                snapshot, source_path, base_dir, source_sha256 = (
                    self._load_geometry_file_for_solver(explicit_path)
                )
            else:
                snapshot, source_path, base_dir = self._load_geometry_for_solver()
                source_sha256 = None
            snapshot = copy.deepcopy(snapshot)
            frequencies = self._collect_frequency_values()
            elevations = self._collect_elevation_values()
            if not frequencies:
                raise ValueError("Need at least one frequency.")
            if not elevations:
                raise ValueError("Need at least one elevation.")
            units = str(self.cmb_units.currentText() or "inches")
            if str(self.cmb_solver_kind.currentData() or "2d") != "2d":
                raise ValueError(
                    "Boundary densities are currently available for the 2-D "
                    "solver only."
                )
            snapshot_digest = _snapshot_sha256(snapshot)
            input_sha256 = _material_input_sha256(snapshot, base_dir)
            uses_geometry_tab = not bool(explicit_path)
            if not uses_geometry_tab and source_path and source_sha256:
                input_sha256[os.path.abspath(source_path)] = source_sha256
        except Exception as exc:
            QMessageBox.critical(self, "Boundary Density Error", str(exc))
            return

        abort_event = threading.Event()
        self._density_abort_event = abort_event
        self._density_run_serial += 1
        run_id = self._density_run_serial
        self._active_density_run_id = run_id
        self._pending_density_context = {
            "uses_geometry_tab": uses_geometry_tab,
            "geometry_stale": False,
            "input_sha256": dict(input_sha256),
        }

        thread = QThread(self)
        worker = _BoundaryDensityWorker(
            run_id=run_id,
            snapshot=snapshot,
            source_path=source_path,
            base_dir=base_dir,
            frequency_ghz=float(frequencies[0]),
            elevation_deg=float(elevations[0]),
            units=units,
            snapshot_sha256=snapshot_digest,
            input_sha256=input_sha256,
            abort_event=abort_event,
        )
        worker.moveToThread(thread)
        thread.started.connect(worker.run)
        worker.progress.connect(self._on_density_progress)
        worker.finished.connect(self._on_density_finished)
        worker.canceled.connect(self._on_density_canceled)
        worker.error.connect(self._on_density_error)
        worker.finished.connect(thread.quit)
        worker.canceled.connect(thread.quit)
        worker.error.connect(thread.quit)
        # _on_density_thread_finished drops the worker, so the window deletes it.
        # A worker that deletes itself in its own thread can deadlock both.
        thread.finished.connect(thread.deleteLater)
        thread.finished.connect(
            lambda completed_run_id=run_id: self._on_density_thread_finished(
                completed_run_id
            )
        )

        self._density_thread = thread
        self._density_worker = worker
        self._set_frequency_count(0, 0)
        self._stop_solver_progress(0)
        self.lbl_status.setText(
            "Starting boundary-density calculation in the background..."
        )
        self._set_density_state(True)
        thread.start()


    def _cancel_solver(self):
        """Signal the active solver-tab calculation to abort."""
        if self._is_computing_density and self._density_abort_event is not None:
            self._density_abort_event.set()
            self.lbl_status.setText(
                "Canceling boundary-density calculation... The current dense "
                "linear-algebra step must finish before cancellation completes."
            )
            self.btn_cancel.setEnabled(False)
        elif self._is_solving and self._abort_event is not None:
            self._abort_event.set()
            self.lbl_status.setText("Canceling solve...")
            self.btn_cancel.setEnabled(False)

    @Slot(int, str)
    def _on_density_progress(self, pct: 'int', message: 'str') -> 'None':
        self.progress.setValue(max(0, min(100, int(pct))))
        if message:
            self.lbl_status.setText(message)

    @Slot(int, object)
    def _on_density_finished(self, run_id: int, result: Dict[str, Any]) -> None:
        if self._active_density_run_id != int(run_id):
            return
        try:
            context = self._pending_density_context
            if context is None:
                raise RuntimeError("Boundary-density job context was lost; run the calculation again.")
            if self._density_abort_event is not None and self._density_abort_event.is_set():
                self._on_density_canceled(run_id, "Boundary-density calculation canceled by user.")
                return
            if context.get("geometry_stale", False):
                self.progress.setValue(0)
                self.lbl_status.setText("Geometry changed during the boundary-density calculation; stale results were not plotted.")
                QMessageBox.warning(self, "Boundary Densities Out of Date",
                                    "Geometry changed during calculation. Run Boundary Densities again for the current geometry.")
                return
            _verify_input_sha256(dict(context.get("input_sha256", {})))
            _boundary_density_plot_data(result)
            self.last_density_result = result
            self.last_density_context = dict(context)
            self._last_density_stale = False
            self._select_result_view("density_abs")
            self.progress.setValue(100)
            self.lbl_status.setText(
                f"Boundary densities plotted at {result['frequency_ghz']:g} GHz, "
                f"{result['cut_angle_deg']:g} deg incidence. Choose magnitude or phase above the plot."
            )
        except Exception as exc:
            self.progress.setValue(0)
            self.lbl_status.setText(f"Boundary densities not plotted: {exc}")
            QMessageBox.warning(self, "Boundary Density Plot Error", str(exc))
        finally:
            self._pending_density_context = None
            self._set_density_state(False)

    @Slot(int, str)
    def _on_density_canceled(self, run_id: 'int', _message: 'str') -> 'None':
        if self._active_density_run_id != int(run_id):
            return
        self._pending_density_context = None
        self.progress.setValue(0)
        self.lbl_status.setText(
            "Boundary-density calculation canceled; previous results kept."
        )
        self._set_density_state(False)

    @Slot(int, str)
    def _on_density_error(self, run_id: 'int', message: 'str') -> 'None':
        if self._active_density_run_id != int(run_id):
            return
        if (
            self._density_abort_event is not None
            and self._density_abort_event.is_set()
        ):
            self._on_density_canceled(
                int(run_id), "Boundary-density calculation canceled by user."
            )
            return
        self._pending_density_context = None
        self.progress.setValue(0)
        self.lbl_status.setText(f"Boundary-density calculation failed: {message}")
        QMessageBox.critical(self, "Boundary Density Error", message)
        self._set_density_state(False)

    @Slot(int)
    def _on_density_thread_finished(self, run_id: 'int') -> 'None':
        if self._active_density_run_id != int(run_id):
            return
        self._density_worker = None
        self._density_thread = None
        self._density_abort_event = None
        self._active_density_run_id = None
        self._apply_job_state()

    def _set_frequency_count(self, completed, requested):
        self._completed_frequency_count = completed
        self._requested_frequency_count = requested
        noun = "frequency" if requested == 1 else "frequencies"
        self.lbl_frequency_count.setText(f"{completed}/{requested} {noun} complete")
        self.lbl_frequency_count.setVisible(requested > 0)

    def _record_completed_frequency(self, frequency):
        # BoR may request the same frequency more than once. Its single solved
        # record supplies each of those output positions.
        count = self._remaining_frequencies.pop(frequency, 0)
        if not count:
            return False
        completed = self._completed_frequency_count + count
        total = self._requested_frequency_count
        self._set_frequency_count(completed, total)
        if total > 1:
            self._solver_progress_percent = min(99, 100 * completed // total)
            self.progress.setValue(self._solver_progress_percent)
        return True

    def _start_solver_progress(self, mesh_certification, solver_kind, frequencies):
        self._remaining_frequencies = Counter(frequencies)
        self._set_frequency_count(0, len(frequencies))
        self._solver_progress_percent = 0
        self._solver_finishing = False
        self._solver_progress_indeterminate = (len(frequencies) == 1 and
                                               (mesh_certification or solver_kind == 'bor'))
        self.progress.setFormat('%p%')
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        if self._solver_progress_indeterminate:
            label = ('Checking mesh and mode convergence' if mesh_certification else
                     'Checking mode convergence') if solver_kind == 'bor' else 'Checking mesh convergence'
            self._show_progress_activity(label + ' — additional passes may be needed.')
        else:
            self.lbl_progress.hide()
            self.progress.setToolTip(
                'Completed frequencies. The current solver stage is shown below.'
                if len(frequencies) > 1 else 'Completed solve work.')

    def _show_progress_activity(self, message):
        # Adaptive passes and retries have no reliable total-work denominator.
        self._solver_progress_indeterminate = True
        self.progress.setRange(0, 0)
        self.progress.setToolTip('The amount of remaining work is not yet known. See the current stage below.')
        self.lbl_progress.setText(message)
        self.lbl_progress.show()

    def _stop_solver_progress(self, value, text='%p%'):
        self._solver_finishing = True
        self.progress.setRange(0, 100)
        self.progress.setValue(max(0, min(100, int(value))))
        self.progress.setFormat(text)
        self.progress.setToolTip('')
        self.lbl_progress.hide()

    def _solver_progress_is_active(self):
        return (self._is_solving and not self._solver_finishing and
                not (self._abort_event is not None and self._abort_event.is_set()))

    @Slot(object)
    def _on_execution_progress(self, event):
        if not self._solver_progress_is_active():
            return
        elapsed = float(event.get('elapsed_seconds', 0))
        minutes, seconds = divmod(int(elapsed), 60)
        phase = event.get('phase', '')
        title = (phase + ': ' if phase else '') + event.get('stage', 'Solving')
        rss = event.get('process_rss_bytes')
        memory = ' | process RAM {:.2f} GiB'.format(rss / 1024**3) if rss is not None else ''
        tree_rss = event.get('process_tree_rss_bytes')
        if tree_rss is not None:
            memory = ' | RAM including workers ~{:.2f} GiB'.format(tree_rss / 1024**3)
        self.lbl_status.setToolTip(
            'RAM is sampled. Worker totals may count shared pages more than once and include other jobs.')
        self.lbl_status.setText('{} | {}m {:02d}s{}'.format(title, minutes, seconds, memory))

    def _on_solver_progress(self, pct: 'int', message: 'str'):
        if not self._solver_progress_is_active():
            return
        if self._requested_frequency_count == 1 and not self._solver_progress_indeterminate:
            if pct < 0:
                self._show_progress_activity('Solving — remaining work is not yet known.')
            else:
                # A refinement pass may restart at zero or reach 100 before final checks.
                self._solver_progress_percent = max(self._solver_progress_percent, min(99, int(pct)))
                self.progress.setValue(self._solver_progress_percent)
        if message:
            self.lbl_status.setText(f"Solving... {message}")

    @Slot(object, str)
    def _on_solver_finished(self, result: 'Dict[str, Any]', source_path: 'str'):


        if self._abort_event is not None and self._abort_event.is_set():
            self._on_solver_canceled("Solve canceled by user.")
            return
        self._solver_finishing = True
        self.lbl_progress.setText('Preparing results and exports…')
        self.lbl_progress.show()
        try:
            self._prepare_result_plot(result)
        except (OSError, ValueError, KeyError, TypeError) as exc:
            self._on_solver_error(f"Cannot display the completed result: {exc}")
            return
        self._discard_rcs_preview()
        self.last_result = result
        self.last_source_path = source_path
        self.last_solve_context = self._pending_solve_context
        completed_context = self.last_solve_context
        self._last_result_stale = bool(
            (self.last_solve_context or {}).get("geometry_stale", False)
        )
        self._pending_solve_context = None
        self._sync_export_state()
        self._select_result_view("rcs")

        metadata = result.get("metadata", {}) or {}
        partial = bool(metadata.get('partial_result'))
        units = str(metadata.get("geometry_units_in", self.cmb_units.currentText()))
        write_summary = _result_summary(result, self._result_axes)
        quality_suffix = _quality_gate_suffix(metadata)
        mesh_suffix = ""
        mesh = metadata.get("mesh_convergence", {}) or {}
        if bool(metadata.get("mesh_convergence_certified", False)):
            if bool(mesh.get("passed", False)):
                if "rms_db" in mesh and "max_abs_db" in mesh:
                    mesh_suffix = (
                        " Mesh convergence: PASS "
                        f"(rms={float(mesh['rms_db']):.3g} dB, "
                        f"max={float(mesh['max_abs_db']):.3g} dB)."
                    )
                else:
                    mesh_suffix = " Mesh convergence: PASS."
            else:
                reason = str(mesh.get("reason", "") or "criteria not met")
                mesh_suffix = f" Mesh convergence: FAIL ({reason})."
        elif bool(metadata.get("survey_mode", False)):
            mesh_suffix = " Specified mesh solved; mesh convergence not checked."
        if metadata.get('frequency_checkpoints', {}).get('write_warnings') and not partial:
            mesh_suffix += ' Checkpoint storage warning: computed samples are available, but some frequencies cannot be resumed.'
        for note in list(getattr(self, "_sweep_notes", []) or []):
            mesh_suffix += f" Note: {note}"

        if partial:
            recovery = metadata.get('run_recovery', {})
            checkpoints = metadata.get('frequency_checkpoints', {})
            completed = recovery.get('completed', checkpoints.get('completed', 0))
            requested = max(recovery.get('requested', metadata.get('requested_frequency_count', 1)), 1)
            write_summary = 'PARTIAL RESULT ({}/{} frequencies). '.format(completed, requested) + write_summary
            mesh_suffix += ' Data for the remaining frequencies are unavailable in this result.'
            if not self._last_result_stale:
                mesh_suffix += ' Use Export Last Result to save the available data.'
            self._set_frequency_count(completed, requested)
            completed_progress = min(99, int(100 * completed / requested))
        else:
            self._set_frequency_count(self._requested_frequency_count, self._requested_frequency_count)
            completed_progress = 100
        self.lbl_status.setText(write_summary + quality_suffix + mesh_suffix)
        if self._last_result_stale:
            self.lbl_status.setText(
                write_summary
                + quality_suffix
                + mesh_suffix
                + " Geometry changed during the solve; result is stale and was not exported."
            )

        if self.chk_export_after_solve.isChecked() and not self._last_result_stale and not partial:
            try:
                requested_output = self.edit_output.text()
                out_text = self._resolve_output_path(
                    requested_output,
                    source_path,
                )
                if requested_output.strip():
                    self.edit_output.setText(out_text)
                if not self._confirm_export_replacements(
                    _planned_export_paths(result, out_text, self._result_axes)
                ):
                    self.lbl_status.setText(
                        write_summary
                        + quality_suffix
                        + mesh_suffix
                        + " Automatic export was canceled; the result remains available."
                    )
                    self._stop_solver_progress(100)
                    self._set_solving_state(False)
                    return


                if not self._result_is_current_for_export(
                    result, completed_context
                ):
                    self.lbl_status.setText(
                        write_summary
                        + quality_suffix
                        + mesh_suffix
                        + " Automatic export skipped because geometry or the "
                        "active solver result changed during export confirmation."
                    )
                    self._stop_solver_progress(100)
                    self._set_solving_state(False)
                    return
                files = self._export_result_files(
                    result,
                    out_text,
                    source_path=source_path,
                    history=_result_history(
                        result,
                        units=units,
                        axes=self._result_axes,
                    ),
                )
                self.lbl_status.setText(
                    write_summary
                    + quality_suffix
                    + mesh_suffix
                    + " Exported "
                    + _files_in_words(files)
                )
                self.files_exported.emit(
                    [str(path) for path in files],
                    "bor" if _result_kind(result) == "bor" else "2d",
                )
            except Exception as exc:
                QMessageBox.warning(self, "Export Warning", f"Solve completed, but export failed:\n{exc}")

        self._stop_solver_progress(completed_progress, 'Partial — %p%' if partial else '%p%')
        self._set_solving_state(False)

    @Slot(str)
    def _on_solver_error(self, message: 'str'):
        if self._abort_event is not None and self._abort_event.is_set():
            # An error queued after the operator canceled is the cancellation's
            # outcome; report it as such and keep the worker's text as detail.
            detail = f" ({message})" if message else ""
            self._on_solver_canceled(f"Solve canceled; no result was published.{detail}")
            return
        self._end_rcs_preview("Failed")
        context, self._pending_solve_context = self._pending_solve_context or {}, None
        self._stop_solver_progress(self._solver_progress_percent, 'Failed')
        half = context.get("solver_kind") == "2d" and looks_like_half_outline(context["snapshot"])
        self.lbl_status.setText(f"Solve failed: {HALF_OUTLINE if half else message}")
        QMessageBox.critical(self, "Solver Error", f"{HALF_OUTLINE}\n\nThe 2D solver says: {message}" if half else message)
        self._set_solving_state(False)

    @Slot(str)
    def _on_solver_canceled(self, _message: 'str') -> 'None':
        """Treat an operator cancellation as a normal terminal state."""

        self._end_rcs_preview("Canceled")
        self._pending_solve_context = None
        self._stop_solver_progress(self._solver_progress_percent, 'Canceled')
        self.lbl_status.setText(_message or "Solve canceled; no result was published.")
        self._set_solving_state(False)

    @Slot(int)
    def _on_solver_thread_finished(self, run_id: 'int'):


        if self._active_solve_run_id != int(run_id):
            return
        self._solve_worker = None
        self._solve_thread = None
        self._abort_event = None
        self._active_solve_run_id = None
        self._apply_job_state()

    def _run_solver(self):
        if self._job_is_active():
            return
        self._sweep_notes = []
        try:
            preflight_setup = self._capture_run_setup()
            snapshot, source_path, base_dir = self._load_geometry_for_solver()
            solver_kind = str(self.cmb_solver_kind.currentData() or "2d")
            elevations = preflight_setup["aspects_deg" if solver_kind == "bor" else "angles_deg"]
            units = preflight_setup["units"]
            mesh_certification = preflight_setup["mesh_certification"]
            output_dir = self._default_output_dir(source_path)
            self._update_run_output_note(folder=output_dir)
        except Exception as exc:
            self._set_frequency_count(0, 0)
            self._stop_solver_progress(0, 'Failed')
            QMessageBox.critical(self, "Solver Error", str(exc))
            self.lbl_status.setText(f"Solve failed: {exc}")
            return

        self._start_solver_progress(mesh_certification, solver_kind, preflight_setup['frequencies_ghz'])
        sweep_notes = list(getattr(self, "_sweep_notes", []) or [])
        self.lbl_status.setText(
            "Starting solver thread..." + "".join(f" Note: {note}" for note in sweep_notes))
        abort_event = threading.Event()
        self._abort_event = abort_event
        # Button state needs the new cancellation event before the job starts.
        self._set_solving_state(True)
        self._solve_run_serial += 1
        run_id = self._solve_run_serial
        self._active_solve_run_id = run_id
        self._pending_solve_context = {
            "snapshot": snapshot,
            "solver_kind": solver_kind,
            "units": str(units),
            "aspects_deg": list(elevations),
            "radar_grid": copy.deepcopy(preflight_setup.get("radar_grid")),
            "uses_geometry_tab": not bool(self.edit_geo_path.text().strip()),
            "geometry_stale": False,
        }

        kind = "bor" if solver_kind == "bor" else "2d_" + preflight_setup.get("scattering", "monostatic")
        self._start_rcs_preview(kind, preflight_setup["frequencies_ghz"])

        thread = QThread(self)
        worker = _SolveWorker(
            run_id=run_id,
            snapshot=snapshot,
            source_path=source_path,
            base_dir=base_dir,
            frequencies=preflight_setup["frequencies_ghz"],
            elevations=elevations,
            units=units,
            quality_thresholds=DEFAULT_QUALITY if solver_kind == "2d" else {},
            mesh_certification=mesh_certification,
            cfie_alpha=preflight_setup.get("cfie_alpha", 0.0),
            abort_event=abort_event,
            scattering_mode=preflight_setup.get("scattering", "monostatic"),
            observation_angles=preflight_setup.get("observation_angles_deg") or None,
            solver_kind=solver_kind,
            accuracy_target=preflight_setup["accuracy"],
            lu_precision=preflight_setup.get("lu_precision", "double"),
            solver_method=preflight_setup.get("solver_method", "direct"),
            execution_options=preflight_setup.get("execution_options"),
            preflight_setup=preflight_setup,
            bor_options=preflight_setup.get("bor_options"),
            recovery_root=str(output_dir / 'Run_Recovery'),
            recovery_context=copy.deepcopy(self._pending_solve_context),
        )
        worker.moveToThread(thread)

        thread.started.connect(worker.run)
        worker.progress.connect(self._on_solver_progress)
        worker.telemetry.connect(self._on_execution_progress)
        worker.frequency_completed.connect(self._on_frequency_completed)
        worker.finished.connect(self._on_solver_finished)
        worker.canceled.connect(self._on_solver_canceled)
        worker.error.connect(self._on_solver_error)
        worker.finished.connect(thread.quit)
        worker.canceled.connect(thread.quit)
        worker.error.connect(thread.quit)
        # _on_solver_thread_finished drops the worker, so the window deletes it.
        # A worker that deletes itself in its own thread can deadlock both.
        thread.finished.connect(thread.deleteLater)
        thread.finished.connect(
            lambda completed_run_id=run_id: self._on_solver_thread_finished(
                completed_run_id
            )
        )

        self._solve_thread = thread
        self._solve_worker = worker
        thread.start()

    def _export_result_files(
        self,
        result: 'Dict[str, Any]',
        output_path: 'str',
        *,
        source_path: 'str',
        history: 'str',
    ) -> 'List[str]':
        """Publish a generic 2-D field or a feature-ready BoR body file."""

        if result.get('_recovery_run'):
            from ghost_backend.execution.recovery_export import export_run
            paths = _planned_export_paths(result, output_path, self._result_axes)
            return export_run(result, paths, source_path=source_path, history=history,
                              context=self.last_solve_context)

        from ghost_backend.io.solver_export import export_solver_result
        return export_solver_result(result, output_path, source_path=source_path,
                                    history=history, context=self.last_solve_context)

    def _recover_completed_run(self):
        if self._job_is_active():
            return
        path, _ = QFileDialog.getOpenFileName(self, 'Recover Completed Run',
            str(self._documents_output_dir()), 'Recovery manifest (run.json)')
        if not path:
            return
        try:
            from ghost_backend.execution.recovery import RecoveryRun
            run = RecoveryRun.open(Path(path).parent)
            result = run.result()
            request = run.request()
            self._prepare_result_plot(result)
            self._discard_rcs_preview()
            self.last_result = result
            self.last_source_path = run.manifest['source_path']
            self.last_solve_context = dict(request['context'], uses_geometry_tab=False, geometry_stale=False)
            self._last_result_stale = False
            self._sync_export_state()
            self._select_result_view('rcs')
            info = result['metadata']['run_recovery']
            completed, requested = info['completed'], info['requested']
            self._set_frequency_count(completed, requested)
            self._stop_solver_progress(100 * completed // requested,
                                       'Partial — %p%' if completed < requested else '%p%')
            self.lbl_status.setText('Recovered {} of {} frequencies. Missing frequencies were not filled or solved. '
                'Use Export Last Result to export the completed data. Folder: {}'.format(
                    info['completed'], info['requested'], run.directory))
        except Exception as exc:
            QMessageBox.warning(self, 'Recovery Error', str(exc))

    def _export_last_result(self):
        if self._job_is_active():
            QMessageBox.information(
                self,
                "Export",
                "A solver task is currently running. Please wait for completion.",
            )
            return
        if self.cmb_result_view.currentData() == "preview":
            QMessageBox.information(self, "Export", "Open a completed result before exporting.")
            return
        if not self.last_result:
            QMessageBox.information(self, "Export", "No solver result exists yet. Run the solver first.")
            return
        if self._last_result_stale:
            QMessageBox.warning(
                self,
                "Stale Solver Result",
                "Geometry changed after this result was computed. Run the solver "
                "again before exporting.",
            )
            return
        result = self.last_result
        solve_context = self.last_solve_context
        source_path = self.last_source_path
        out_text = self._resolve_output_path(
            self.edit_output.text(),
            source_path,
        )
        self.edit_output.setText(out_text)
        try:
            planned = _planned_export_paths(result, out_text, self._result_axes)
        except Exception as exc:
            QMessageBox.critical(self, "Export Error", str(exc))
            return
        if not self._confirm_export_replacements(planned):
            self.lbl_status.setText(
                "Export canceled; the solver result remains available."
            )
            return


        if not self._result_is_current_for_export(result, solve_context):
            self._sync_export_state()
            self.lbl_status.setText(
                "Export skipped because geometry or the active solver result "
                "changed during export confirmation. No files were written."
            )
            QMessageBox.warning(
                self,
                "Solver Result Changed",
                "Geometry or the active solver result changed while export "
                "confirmation was open. No files were written. Review the "
                "current result and export again.",
            )
            return
        try:
            files = self._export_result_files(
                result,
                out_text,
                source_path=source_path,
                history=_result_history(
                    result,
                    units=str(
                        (result.get("metadata", {}) or {}).get(
                            "geometry_units_in",
                            self.cmb_units.currentText(),
                        )
                    ),
                    manual_export=True,
                    axes=self._result_axes,
                ),
            )
        except Exception as exc:
            QMessageBox.critical(self, "Export Error", str(exc))
            return
        QMessageBox.information(self, "Exported", files[0] if len(files) == 1 else _files_in_words(files))
        self.lbl_status.setText("Exported: " + _files_in_words(files))
        self.files_exported.emit(
            [str(path) for path in files],
            "bor" if _result_kind(result) == "bor" else "2d",
        )

    def _start_rcs_preview(self, kind, frequencies):
        self._discard_rcs_preview()
        self._preview_kind = kind
        self._preview_uses_geometry_tab = bool((self._pending_solve_context or {}).get("uses_geometry_tab"))
        self._preview_frequencies = sorted(set(frequencies))
        self.cmb_result_view.addItem("Current sweep", "preview")
        if self.last_result is not None:
            self.cmb_result_view.setItemText(self.cmb_result_view.findData("rcs"), "Previous result")
        self._select_result_view("preview")

    @Slot(int, float, object, object)
    def _on_frequency_completed(self, run_id, frequency, curves, mesh_lines=()):
        if (run_id != self._active_solve_run_id or not self._is_solving
                or self._solver_finishing or self._preview_kind is None):
            return
        if not self._record_completed_frequency(frequency):
            return
        # The preview owns its mapping; once a series is plotted it shares
        # Matplotlib's data instead of retaining a second pair of angle/dB arrays.
        self._preview_curves[frequency] = dict(curves)
        # Keep a warning visible if a later frequency has no overlong panels.
        if len(mesh_lines) >= len(self._preview_mesh_lines):
            self._preview_mesh_lines = mesh_lines
        if self.cmb_result_view.currentData() == "preview":
            self._append_rcs_lines(self._preview_curves[frequency], self._preview_frequencies)
            self._set_preview_details()
            # Collapse bursts of completions into one figure draw. No progress
            # message or later frequency rebuilds the previously plotted lines.
            if len(self._preview_curves) == 1:
                self._refresh_preview_chart()
            elif not self._preview_draw.isActive():
                self._preview_draw.start()

    def _set_preview_details(self):
        if self.cmb_result_view.isHidden():
            self.lbl_result_view.setText(self.cmb_result_view.currentText())
        if self._preview_outcome:
            message = f"{self._preview_outcome} sweep. Recover the completed frequencies to export them."
        elif self._preview_curves:
            message = "Showing completed frequencies."
        else:
            message = "Waiting for the first completed frequency…"
        if self._preview_geometry_stale:
            message += " These curves use the geometry before your edits."
        if self._preview_mesh_lines:
            message += "\n" + " ".join(self._preview_mesh_lines)
        self.lbl_result_details.setText(message)
        self.lbl_result_details.show()

    def _refresh_preview_chart(self):
        if self.cmb_result_view.currentData() == "preview":
            self._update_rcs_legend()
            self.canvas.draw_idle()

    def _end_rcs_preview(self, outcome):
        if self._preview_kind is None:
            return
        self._preview_draw.stop()
        if self._preview_curves:
            self._preview_outcome = outcome
            self.cmb_result_view.setItemText(self.cmb_result_view.findData("preview"), f"{outcome} sweep")
            if self.cmb_result_view.currentData() == "preview":
                self._set_preview_details()
                self._refresh_preview_chart()
        else:
            self._discard_rcs_preview()
            self._select_result_view("rcs" if self.last_result is not None or self.last_density_result is None
                                     else "density_abs")

    def _discard_rcs_preview(self):
        self._preview_draw.stop()
        self._preview_kind = None
        self._preview_uses_geometry_tab = False
        self._preview_geometry_stale = False
        self._preview_curves.clear()
        self._preview_mesh_lines = []
        self._preview_frequencies = []
        self._preview_outcome = ""
        index = self.cmb_result_view.findData("preview")
        if index >= 0:
            blocked = self.cmb_result_view.blockSignals(True)
            self.cmb_result_view.removeItem(index)
            self.cmb_result_view.setItemText(self.cmb_result_view.findData("rcs"), "RCS")
            self.cmb_result_view.blockSignals(blocked)

    def _select_result_view(self, view):
        available = {"rcs": self.last_result is not None,
                     "density_abs": self.last_density_result is not None,
                     "density_phase": self.last_density_result is not None,
                     "preview": self._preview_kind is not None}
        for index in range(self.cmb_result_view.count()):
            self.cmb_result_view.model().item(index).setEnabled(available[self.cmb_result_view.itemData(index)])
        has_choice = sum(available.values()) > 1
        self.cmb_result_view.setEnabled(any(available.values()))
        self.cmb_result_view.setVisible(has_choice)
        partial = ((self.last_result or {}).get("metadata") or {}).get("partial_result")
        self.lbl_result_view.setText("Result view" if has_choice else "Partial results" if partial else "Results")
        blocked = self.cmb_result_view.blockSignals(True)
        self.cmb_result_view.setCurrentIndex(self.cmb_result_view.findData(view))
        self.cmb_result_view.blockSignals(blocked)
        self._show_result_view()

    def _show_result_view(self, _index=0):
        view = self.cmb_result_view.currentData()
        self.toolbar.show()
        self.lbl_result_details.show()
        self._sync_export_state()
        if view == "preview" and self._preview_kind is not None:
            self._reset_rcs_axes(self._preview_kind)
            for curves in self._preview_curves.values():
                self._append_rcs_lines(curves, self._preview_frequencies)
            if not self.canvas.ax.lines:
                self.canvas.ax.set_axis_off()
                self.toolbar.hide()
            self._set_preview_details()
            self._refresh_preview_chart()
        elif view == "rcs" and self.last_result is not None:
            details = specified_mesh_lines(self.last_result.get("metadata", {}))
            if self._preview_kind is not None:
                details.insert(0, "Previous result.")
            self.lbl_result_details.setText("\n".join(details))
            self.lbl_result_details.setVisible(bool(self.lbl_result_details.text()))
            self._plot_results(self.last_result)
        elif view in ("density_abs", "density_phase") and self.last_density_result is not None:
            self._plot_boundary_densities(self.last_density_result, phase=view == "density_phase")
        else:
            self.lbl_result_details.hide()
            self.toolbar.hide()
            self._curve_colors = None
            self.canvas.fig.clear()
            self.canvas.ax = self.canvas.fig.add_subplot(111)
            self.canvas.ax.set_axis_off()
            self.canvas.ax.text(0.5, 0.5, "Run a solve to see scattering curves.",
                                ha="center", va="center", transform=self.canvas.ax.transAxes)
            self._apply_plot_theme_to_axes()
            self.toolbar.update()
            self.canvas.draw_idle()

    def _density_result_text(self):
        result = self.last_density_result
        if result is None:
            return ""
        stale = "Geometry changed; rerun Boundary Densities.\n" if self._last_density_stale else ""
        forms = "\n".join(f"{label}: {result['channels'][label]['formulation']}" for label in ("VV", "HH"))
        return (f"{stale}{result['frequency_ghz']:g} GHz | {result['cut_angle_deg']:g} deg incidence\n"
                f"{forms}\nSLP/DLP representation densities; magnitude units depend on the formulation. "
                "Phase is undefined at zero magnitude.")

    def _plot_boundary_densities(self, result, *, phase=False):
        unit_label, channels = _boundary_density_plot_data(result)
        self._curve_colors = None
        figure = self.canvas.fig
        figure.clear()
        axes = figure.subplots(1, 2, sharex=True, sharey=True)
        self.canvas.ax = axes[0]
        for ax, channel in zip(axes, channels):
            segments = channel["segments"]
            ax.add_collection(LineCollection(segments, colors="0.55", linewidths=1))
            values = channel["phase"] if phase else channel["magnitude"]
            colored = LineCollection(segments, cmap="twilight" if phase else "viridis", linewidths=3)
            colored.set_array(np.ma.masked_invalid(values))
            colored.set_clim(-180 if phase else 0, 180 if phase else max(float(np.max(values)), 1e-30))
            ax.add_collection(colored)
            ax.autoscale_view()
            ax.margins(0.1)
            ax.set_aspect("equal", adjustable="box")
            ax.xaxis.set_major_locator(MaxNLocator(nbins=3))
            ax.yaxis.set_major_locator(MaxNLocator(nbins=4))
            pol = "TE" if channel["label"] == "VV" else "TM"
            ax.set(title=f"{channel['label']} ({pol})", xlabel=f"X ({unit_label})", ylabel=f"Y ({unit_label})")
            ax.grid(True, alpha=0.3)
            bar = figure.colorbar(colored, ax=ax, shrink=0.8, pad=0.04)
            bar.set_label("Density phase (deg)" if phase else "Density magnitude")
        self.lbl_result_details.setText(self._density_result_text())
        self._apply_plot_theme_to_axes()
        self.toolbar.update()
        self.canvas.draw_idle()

    def _prepare_result_plot(self, result):
        if self._plot_source is not result:
            self._result_curves, self._result_axes = result_plot_data(result, _result_kind(result))
            self._plot_source = result

    def _plot_results(self, result: 'Dict[str, Any]'):
        self._prepare_result_plot(result)
        self._reset_rcs_axes(_result_kind(result))
        for frequency in sorted(self._result_curves):
            self._append_rcs_lines(self._result_curves[frequency], self._result_curves)
        self._update_rcs_legend()
        self.canvas.draw_idle()

    def _append_rcs_lines(self, curves, frequencies):
        """Add the curves of one frequency. All ``frequencies`` of the plot decide on the colors."""
        ax = self.canvas.ax
        if curves and not ax.axison:
            ax.set_axis_on()
            self.toolbar.show()
        if curves and self._curve_colors is None:
            incidences = [incidence for _, incidence, _ in curves]
            self._curve_colors = CurveColors(frequencies, incidences, dark=self._plot_is_dark())
            if len(set(incidences)) == 1 and incidences[0] is not None:
                ax.set_title(f"{ax.get_title()}, incident azimuth {incidences[0]:g}\u00b0")
        for key, (x, y) in curves.items():
            frequency, incidence, polarization = key
            label = f"{frequency:g} GHz, {polarization}"
            if incidence is not None:
                label += f", incident {incidence:g}\u00b0"
            group = self._curve_colors.group(frequency, incidence)
            line, = ax.plot(x, y, linewidth=1.8, label=label, color=self._curve_colors[group],
                            linestyle=LINE_STYLES.get(polarization, "-."),
                            marker=("o" if polarization == "VV" else "s") if len(x) == 1 else None)
            line.set_gid(repr(group))
            curves[key] = (line.get_xdata(), line.get_ydata())
            self._plotted_polarizations[polarization] = line

    def _update_rcs_legend(self):
        """Name each color and line style beside the plot, or show the colors of many as a bar."""
        ax, colors = self.canvas.ax, self._curve_colors
        if colors is None or not ax.lines:
            return
        styles = {pol: dict(linestyle=line.get_linestyle(), marker=line.get_marker(), linewidth=1.8)
                  for pol, line in sorted(self._plotted_polarizations.items(), reverse=True)}
        plotted = {line.get_gid() for line in ax.lines}
        rows = [(name, colors[group]) for group, name in colors.names.items() if repr(group) in plotted]
        if len(rows) == 1:
            (name, color), = rows
            handles = [Line2D([], [], color=color, label=f"{name}, {pol}", **style) for pol, style in styles.items()]
        else:
            text = self._plot_theme["text"] if self._plot_theme else "black"
            handles = [Line2D([], [], color=color, linewidth=3, label=name) for name, color in rows]
            handles += [Line2D([], [], color=text, label=pol, **style) for pol, style in styles.items()]
        if colors.color_bar and len(self.canvas.fig.axes) == 1:
            scale, title = colors.color_bar
            self.canvas.fig.colorbar(scale, ax=ax, label=title)
        ax.legend(handles=handles, borderaxespad=0, **(
            dict(loc="lower right", bbox_to_anchor=(1, 1.01), ncols=2) if colors.color_bar else
            dict(loc="upper left", bbox_to_anchor=(1.01, 1))))
        self._apply_plot_theme_to_axes()

    def _reset_rcs_axes(self, kind):
        self._curve_colors, self._plotted_polarizations = None, {}
        self.canvas.fig.clear()
        self.canvas.ax = self.canvas.fig.add_subplot(111)
        ax = self.canvas.ax
        if kind == "bor":
            ax.set_title("Monostatic RCS (BoR)")
            ax.set_xlabel("Aspect angle from +z axis (deg)")
            ax.set_ylabel("RCS (dBsm)")
        elif kind == "2d_bistatic":
            ax.set_title("Bistatic 2-D Scattering Width")
            ax.set_xlabel("Observation angle (deg)")
            ax.set_ylabel("2-D scattering width (dBke)")
        else:
            ax.set_title("Monostatic 2-D Scattering Width")
            ax.set_xlabel("Cut angle (deg)")
            ax.set_ylabel("2-D scattering width (dBke)")
        ax.grid(True, alpha=0.3)
        self._apply_plot_theme_to_axes()
        self.toolbar.update()
