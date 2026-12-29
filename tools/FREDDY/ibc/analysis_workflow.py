"""Connect run-owned sweep results to FREDDY navigation and validated exports."""
from dataclasses import asdict
from functools import lru_cache
import os
from pathlib import Path
from .analysis_data import file_digest
from .batch import plan_ibc_thickness_batch
from .compute import layer_material_label, normalize_backing
from .io import CONSTANT_VALUE_FIELDS
from .ui_options import inverse_polarizations


def stack_description(layers, varied=None, thickness=''):
    """One line per layer; ``thickness`` replaces that of the layer at index ``varied``."""
    return [f'Layer {i}: sheet {layer.sheet_resistance:g} Ω/sq' if layer.is_sheet else
            f'Layer {i}: {thickness if i - 1 == varied else format(layer.thickness_in, "g")} in; '
            f'{layer_material_label(layer) if layer.is_constant else layer.file_0deg}' + (f'; 90° {layer.file_90deg}' if layer.anisotropic else '')
            for i, layer in enumerate(layers, 1)]


@lru_cache(maxsize=256)
def _digest_since(path, _modified, _written, _size):
    return file_digest(path)


def _file_contents(path):
    """A digest of a material file, which is read again only after it was written."""
    try:
        state = os.stat(path)
        return _digest_since(str(path), state.st_mtime_ns, state.st_ctime_ns, state.st_size)
    except OSError:
        return str(path)


def solved_layers(layers, varied=None):
    """What a solution depends on in each layer: no names, search ranges or
    tolerance bounds, and no thickness of the layer at index ``varied``."""
    solved = []
    for index, layer in enumerate(layers):
        if layer.is_sheet:
            solved.append(layer.sheet_resistance)
            continue
        if layer.is_constant:
            material = [getattr(layer, key) for key in CONSTANT_VALUE_FIELDS]
        else:
            material = [_file_contents(layer.file_0deg)]
        if layer.anisotropic:
            material += [_file_contents(layer.file_90deg), layer.polarization_deg]
        solved.append((None if index == varied else layer.thickness_in, material))
    return solved


def tolerance_description(config):
    return (f'tolerances T ±{config.thickness_pct:g}%, ε ±{config.eps_pct:g}%, μ ±{config.mu_pct:g}%'
            if config.enabled else 'nominal')


class AnalysisWorkflowMixin:
    def _build_analysis_workspaces(self):
        from .sweep_results import SweepResultsPanel
        self.analysis_panels = {}
        self._analysis_page_indices = {}
        for mode in ('Impedance', 'IBC Batch', 'Thickness', 'Off Angle'):
            panel = SweepResultsPanel(self, mode)
            self.result_pages.addWidget(panel)
            self.analysis_panels[mode] = panel
            self._analysis_page_indices[mode] = 0

    def _stack_setup(self, prefix='', varied=None):
        return dict(layers=solved_layers(self.layers, varied), varied=varied,
                    frequencies=[float(getattr(self, f'{prefix}f_{name}_var').get()) for name in ('start', 'stop', 'step')])

    def _run_setup(self, mode):
        """Everything on a page that changes its results, as entered now."""
        if mode == 'IBC Batch':
            plan = plan_ibc_thickness_batch('.', 'ibc', self.ibc_batch_start_var.get(), self.ibc_batch_stop_var.get(),
                                            self.ibc_batch_step_var.get(), self.ibc_batch_unit_var.get())
            return dict(self._stack_setup(varied=self._selected_ibc_batch_layer_index()),
                        thicknesses=[round(item.thickness_in, 12) for item in plan],
                        refined=self.ibc_refine_rows_var.get())
        prefix = 'angle_' if mode == 'Off Angle' else ''
        tolerances = self._read_uncertainty_config(*(getattr(self, f'{prefix}{name}_var') for name in
                                                     ('uncertainty', 'unc_t_pct', 'unc_eps_pct', 'unc_mu_pct')))
        setup = dict(self._stack_setup(prefix), tolerances=asdict(tolerances))
        if mode == 'Off Angle':
            start, stop = float(self.angle_start_var.get()), float(self.angle_stop_var.get())
            setup.update(angles=[start, stop, None if start == stop else float(self.angle_step_var.get())],
                         polarizations=inverse_polarizations(self.wave_pol_var.get()))
        else:
            backing = normalize_backing(self.backing_var.get())
            setup.update(backing=backing, refined=backing == 'pec' and self.ibc_refine_rows_var.get())
        return setup

    def _setup_changed(self, mode, setup):
        """Whether the page now differs from the setup of a completed run."""
        try:
            now = self._run_setup(mode)
        except ValueError:
            return True
        return any(now[key] != value for key, value in setup.items())

    def _mix_file_contents(self):
        """What the recipe's material files, and that of its target, hold now."""
        return {path: _file_contents(path) for path, _label in self._material_explorer_mix_sources()}

    def _refresh_notice(self):
        """Say on the open page when its results are of another setup than now entered."""
        mode = self._active_left_tab_label()
        if mode == 'Inverse Design':
            self.inv_notice.setVisible(bool(self.inverse_candidates) and self._inverse_setup_changed())
        elif mode == 'Material Mix':
            # Any change on the page itself has emptied its results.
            results = bool(self.mix_candidates) or self.mix_preview is not None
            self.mix_notice.setVisible(results and self._mix_file_contents() != self._mix_files)
        elif mode == 'Thickness':
            self.thickness_tab.refresh_workload()
        else:
            panel = self._active_analysis_panel()
            if panel is not None:
                panel.show_notice()

    def exported_ibc_is_outdated(self):
        """Whether the IBC offered to GHOST is of other layers or frequencies than now entered."""
        setup = self._published_setup
        if setup is None:
            return False
        _digest_since.cache_clear()  # read the material files themselves before the handoff
        try:
            now = self._stack_setup(varied=setup['varied'])
            now['refined'] = self.ibc_refine_rows_var.get()
            if 'backing' in setup:
                now['backing'] = normalize_backing(self.backing_var.get())
        except ValueError:
            return True
        return any(setup[key] != value for key, value in now.items())

    def exported_file_has_changed(self):
        """Whether the file offered to GHOST holds something else than FREDDY exported."""
        if self._published_file is None:
            return False
        path, digest = self._published_file
        try:
            return file_digest(path) != digest
        except OSError:
            return True

    def _active_analysis_panel(self):
        if self._active_left_tab_label() == 'Thickness':
            return None  # Thickness owns its setup, envelopes and layer details.
        return getattr(self, 'analysis_panels', {}).get(self._active_left_tab_label())

    def _sync_analysis_chrome(self):
        from PySide6.QtCore import QSignalBlocker
        panel = self._active_analysis_panel()
        if panel is None:
            if hasattr(self, 'result_pages'):
                self.result_pages.setCurrentIndex(0)
            return False
        self.result_pages.setCurrentWidget(panel)
        blocker = QSignalBlocker(self.inverse_workspace_tabs)
        self.inverse_workspace_tabs.setTabVisible(1, True)
        self.inverse_workspace_tabs.tabBar().show()
        self.inverse_workspace_tabs.setCurrentIndex(self._analysis_page_indices[self._active_left_tab_label()])
        del blocker
        if not self.results_pane.isHidden():
            self._solver_split_sizes = self.work_split.sizes()
        self.results_pane.hide()
        self.layers_group.show()
        return True

    def _analysis_workspace_changed(self, index):
        panel = self._active_analysis_panel()
        if panel is not None:
            self._analysis_page_indices[panel.mode] = index
            if index == 1:
                panel.draw()

    def _show_analysis_result(self, mode, result):
        panel = self.analysis_panels[mode]
        panel.set_result(result)
        self._open_analysis_results(mode)

    def _open_analysis_results(self, mode):
        if mode == 'Thickness':
            self.thickness_tab.tabs.setTabEnabled(2, True)
            self.thickness_tab.tabs.setCurrentIndex(2)
            return
        self._analysis_page_indices[mode] = 1
        if self._active_left_tab_label() == mode:
            self._sync_mode_chrome()

    def _clear_analysis_results(self):
        for mode, panel in self.analysis_panels.items():
            panel.result = panel.coating = None
            panel._band_cache = None
            panel.table.setRowCount(0)
            panel.selected_picker.clear()
            panel.draw()
            self._analysis_page_indices[mode] = 0

    def _use_batch_result(self, result, index):
        from PySide6.QtWidgets import QMessageBox
        from .analysis_data import verified_batch_file
        if self.job_is_running() or result is None:
            return
        def worker():
            return verified_batch_file(result, index)
        def success(path):
            try:
                self._publish_nominal_artifact('ibc', path, result.setup)
                self.status_var.set(f'Selected {Path(path).name}. Use Export and attach to current GHOST geometry to attach it.')
            except Exception as exc:
                QMessageBox.warning(self, 'Selected IBC', str(exc))
        self._run_background_task('Validate selected IBC', worker, success, 'Selected IBC changed or unavailable')
