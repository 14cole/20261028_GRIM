"""Run requests, setup checks and output notes for the GHOST solver tab."""
from collections import Counter
import math
from pathlib import Path

DEFAULT_QUALITY = {'residual_norm_max': 1e-6, 'condition_est_max': 1e6, 'warnings_max': 10}
REQUEST_SCHEMA = 'grim.2d-run-request'


def two_d_request(frequencies_ghz, angles_deg, units, mesh_certification, accuracy,
                  scattering, observation_angles_deg, *, controls=None):
    """Capture physical choices and supported execution controls for a 2D run."""
    from ghost_backend.execution.options import automatic_run
    request = dict(schema=REQUEST_SCHEMA, frequencies_ghz=[float(f) for f in frequencies_ghz],
                   angles_deg=[float(a) for a in angles_deg], units=units,
                   mesh_certification=bool(mesh_certification), accuracy=accuracy,
                   scattering=scattering,
                   observation_angles_deg=[float(a) for a in (observation_angles_deg or [])])
    if not request['frequencies_ghz'] or any(not math.isfinite(f) or f <= 0 for f in request['frequencies_ghz']):
        raise ValueError('Frequencies must be positive GHz values.')
    if not request['angles_deg'] or any(not math.isfinite(a) for a in request['angles_deg']):
        raise ValueError('Supply at least one finite incident angle.')
    if units not in ('inches', 'meters') or accuracy not in ('standard', 'tight'):
        raise ValueError('Unsupported units or accuracy target.')
    if scattering == 'bistatic' and not request['observation_angles_deg']:
        raise ValueError('Bistatic mode requires at least one observation angle.')
    request.update(automatic_run(scattering))
    if controls:
        from ghost_backend.execution.options import validate_for_run
        from ghost_backend.runs.controls import pop_density_override, run_control_options, validate_density_workflow
        controls = dict(controls)
        density = pop_density_override(controls)
        if scattering == 'bistatic':
            controls.setdefault('factorization', 'dense')
            controls.setdefault('mesh_strategy', 'global')
        options = run_control_options(controls)
        validate_density_workflow(density, options, request['mesh_certification'])
        if scattering == 'bistatic':
            validate_for_run(options, method=request['solver_method'], precision=request['lu_precision'],
                             scattering=scattering, certified=request['mesh_certification'])
        request.update(density)
        request['execution_options'] = options
    return request


def geometry_dimensions(snapshot, units):
    points = [(float(pair[x]), float(pair[y])) for seg in snapshot.get('segments', [])
              for pair in seg.get('point_pairs', []) for x,y in [('x1','y1'), ('x2','y2')]]
    if not points or any(not math.isfinite(v) for p in points for v in p):
        raise ValueError('Load geometry with finite coordinates to inspect its dimensions.')
    scale = .0254 if units == 'inches' else 1.
    width = (max(x for x,y in points) - min(x for x,y in points)) * scale
    height = (max(y for x,y in points) - min(y for x,y in points)) * scale
    return f'X span {width/.0254:g} in \u00d7 Y span {height/.0254:g} in'


def body_size(x, y, units, *, round_body=False):
    """The size of a drawing in the units it is taken to have, for a look at whether they are right."""
    points = [(float(a), float(b)) for a, b in zip(x, y) if math.isfinite(a) and math.isfinite(b)]
    if not points:
        return ''
    x, y = zip(*points)
    across, name = (2 * max(map(abs, x)), '\u00d8 ') if round_body else (max(x) - min(x), '')
    return f"{name}{across:.4g} \u00d7 {max(y) - min(y):.4g} {'in' if units == 'inches' else 'm'}"


HALF_OUTLINE = 'This looks like the half outline of a round body. Choose BoR as the solver.'


def looks_like_half_outline(snapshot):
    """Whether the drawing has open ends, all of them on X = 0, and nothing left of that line."""
    ends = [(float(pair[a]), float(pair[b])) for seg in snapshot.get('segments', [])
            for pair in seg.get('point_pairs', []) for a, b in (('x1', 'y1'), ('x2', 'y2'))]
    near = 1e-6 * max((x for x, _ in ends), default=0.)
    if not (math.isfinite(near) and near > 0 and all(math.isfinite(y) and x >= -near for x, y in ends)):
        return False
    lines_at = Counter((round(x / near), round(y / near)) for x, y in ends)
    open_ends = [x for (x, _), lines in lines_at.items() if lines == 1]
    return bool(open_ends) and all(abs(x) <= 1 for x in open_ends)


def validate_material_coverage(snapshot, library, frequencies, checkpoint=None):
    """Validate every requested frequency without rebuilding invariant flag sets."""
    from ghost_backend.twod.formulations.thin_layer import ThinLayerDefinition, validate_thin_layer
    used_ibcs = {int(seg['properties'][2]) for seg in snapshot['segments']
                 if int(seg['properties'][2]) > 0}
    used_media = {int(seg['properties'][i]) for seg in snapshot['segments']
                  for i in (3, 4) if int(seg['properties'][i]) > 0}
    for freq in frequencies:
        if checkpoint is not None:
            checkpoint()
        for flag in used_ibcs:
            model = library.impedance_models[flag]
            if isinstance(model, ThinLayerDefinition):
                eps, mu = library.get_medium(model.dielectric_flag, freq)
                validate_thin_layer(eps, mu, model.thickness_m, 2*math.pi*freq*1e9/299792458.)
            else:
                library.get_impedance(flag, freq, arc_s=0.)
                library.get_impedance(flag, freq, arc_s=1.)
        for flag in used_media:
            library.get_medium(flag, freq)


def check_run_setup(snapshot, base_dir, value, checkpoint=None, output_frequency_count=None):
    if value['schema'] == 'grim.bor-run-setup':
        from ghost_backend.runs.bor_setup import resource_summary
        resource_summary(snapshot, base_dir, value, checkpoint,
                         output_frequency_count=output_frequency_count)
        return
    from ghost_backend.twod.preparation import prepare_geometry
    _, _, library, _ = prepare_geometry(snapshot, base_dir, value['units'])
    validate_material_coverage(snapshot, library, value['frequencies_ghz'], checkpoint)
    if value['execution_options']['factorization'] in ('adaptive', 'automatic'):
        from ghost_backend.execution.selection import select_backend
        from ghost_backend.runs.quality import accuracy_target_policy
        arguments = dict(geometry_snapshot=snapshot, material_base_dir=base_dir,
            geometry_units=value['units'], elevations_deg=value['angles_deg'],
            solver_method=value['solver_method'], max_panels=100000,
            mesh_convergence_policy=accuracy_target_policy(value['accuracy']))
        # Prime the run-scoped forecasts with the same frequency requests as the solve.
        for frequency in value['frequencies_ghz']:
            select_backend(dict(arguments, frequencies_ghz=[frequency]),
                           value['execution_options'], value['mesh_certification'], checkpoint)


class RunSetupMixin:
    def _capture_run_setup(self):
        freq = self._collect_frequency_values()
        if self.cmb_solver_kind.currentData() == 'bor':
            from ghost_backend.runs.bor_setup import validate_bor_setup
            from ghost_backend.assembly.fields import radar_grid_aspects
            grid = self._collect_bor_radar_grid()
            aspects = radar_grid_aspects(grid['azimuths_deg'], grid['elevations_deg'],
                                         grid['axis_az_deg'], grid['axis_el_deg'])
            return validate_bor_setup(dict(schema='grim.bor-run-setup', version=1,
                frequencies_ghz=freq, aspects_deg=aspects.tolist(), radar_grid=grid,
                units=self.cmb_units.currentText(),
                mesh_certification=self._mesh_check_enabled(),
                accuracy=self.cmb_accuracy_target.currentData(),
                cfie_alpha=float(self.edit_cfie_alpha.text().strip() or 0), bor_options=self.bor_options_widget.value()))
        scattering = self.cmb_scatter_mode.currentData()
        controls = None
        if scattering == 'monostatic':
            controls = self.twod_options_widget.value()
        elif not self._mesh_check_enabled():
            controls = self.bistatic_options_widget.value()
        return two_d_request(freq, self._collect_elevation_values(), self.cmb_units.currentText(),
            self._mesh_check_enabled(), self.cmb_accuracy_target.currentData(), scattering,
            self._collect_observation_values() if scattering == 'bistatic' else [],
            controls=controls)

    def _update_run_dimensions(self, *_):
        try:
            snapshot,_,_ = self._load_geometry_for_solver()
            pairs = [pair for seg in snapshot['segments'] for pair in seg['point_pairs']]
            text = body_size([pair[key] for pair in pairs for key in ('x1', 'x2')],
                             [pair[key] for pair in pairs for key in ('y1', 'y2')],
                             self.cmb_units.currentText(), round_body=self.cmb_solver_kind.currentData() == 'bor')
        except Exception:
            text = ''
        self.lbl_run_dimensions.setText(text)

    def _update_run_output_note(self, *_, folder=None):
        if not self.chk_export_after_solve.isChecked():
            self.run_output_notice.setText("Save later with Export Last Result.")
            self.run_output_notice.setToolTip("")
            return
        raw = self.edit_output.text().strip()
        try:
            if folder is None:
                source = self.edit_geo_path.text().strip() or getattr(self.geometry_tab, "loaded_path", "")
                folder = self._default_output_dir(source)
            if raw:
                path = folder / Path(raw).expanduser()
                if path.suffix.lower() != ".grim":
                    path = Path(str(path) + ".grim")
                folder = path.parent
            destination = str(path if raw else folder)
            existing_file = bool(raw) and path.is_file()
        except (OSError, ValueError, RuntimeError):
            self.run_output_notice.setText("Check the geometry and output paths.")
            self.run_output_notice.setToolTip("")
            return
        location = folder.name or str(folder)
        if self.cmb_scatter_mode.currentData() == "bistatic":
            count = self._incident_azimuth_count()
            note = (f"One file in {location}." if count == 1 else
                    f"{count or 'Several'} files in {location}, one per incident azimuth.")
        elif raw:
            note = f"Saves in {location}."
        else:
            note = f"Saves a timestamped file in {location}."
        if existing_file and self.cmb_scatter_mode.currentData() != "bistatic":
            note += " You will be asked before replacing the existing file."
        self.run_output_notice.setText(note)
        self.run_output_notice.setToolTip(destination)
