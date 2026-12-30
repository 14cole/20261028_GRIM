"""FREDDY project capture/restoration; file portability is handled by ibc.io."""
from __future__ import annotations

from .ui_controls import BooleanVar, StringVar
from .compute import MIX_RULE_LABELS, LayerConfig, normalize_backing, normalize_mix_rule, normalize_wave_polarization
from .io import check_entries, layer_config_from_dict, layer_config_to_dict, project_flag, project_number
from .plot import fixed_color_limits
from .ui_options import (
    inverse_requirement_target, inverse_polarizations,
    INVERSE_SCORE_MODE_OPTIONS,
    MIX_OBJECTIVE_FORWARD,
    MIX_OBJECTIVE_PERFORMANCE,
    MIX_OBJECTIVE_PROPERTY,
)

PROJECT_PARTS = ("layers", "controls", "mixes", "tolerance_setup", "robust_setup", "color_scales", "verification_sampling")
RECIPE_ENTRIES = ("file", "parts", "min", "max", "density")
SHAPE_ENTRIES = ("shape", "aspect", "orientation")  # only of particles other than spheres


class ProjectStateMixin:
    """Translate between workspace controls and portable project dictionaries."""

    def _collect_project_state(self) -> dict[str, object]:
        self.thickness_tab.commit_ranges()
        self.robust_settings.capture()  # Validate active ranking settings only.
        controls: dict[str, object] = {
            "f_start": self.f_start_var.get(),
            "f_stop": self.f_stop_var.get(),
            "f_step": self.f_step_var.get(),
            "backing": self.backing_var.get(),
            "output": self.output_var.get(),
            "ibc_refine_rows": self.ibc_refine_rows_var.get(),
            "ibc_batch_layer": self.ibc_batch_layer_var.get(),
            "ibc_batch_start": self.ibc_batch_start_var.get(),
            "ibc_batch_stop": self.ibc_batch_stop_var.get(),
            "ibc_batch_step": self.ibc_batch_step_var.get(),
            "ibc_batch_unit": self.ibc_batch_unit_var.get(),
            "ibc_batch_output_dir": self.ibc_batch_output_dir_var.get(),
            "ibc_batch_prefix": self.ibc_batch_prefix_var.get(),
            "uncertainty": self.uncertainty_var.get(),
            "unc_t_pct": self.unc_t_pct_var.get(),
            "unc_eps_pct": self.unc_eps_pct_var.get(),
            "unc_mu_pct": self.unc_mu_pct_var.get(),
            "angle_f_start": self.angle_f_start_var.get(),
            "angle_f_stop": self.angle_f_stop_var.get(),
            "angle_f_step": self.angle_f_step_var.get(),
            "angle_start": self.angle_start_var.get(),
            "angle_stop": self.angle_stop_var.get(),
            "angle_step": self.angle_step_var.get(),
            "wave_pol": self.wave_pol_var.get(),
            "angle_output": self.angle_output_var.get(),
            "angle_compare_both": self.angle_compare_both.isChecked(),
            "angle_uncertainty": self.angle_uncertainty_var.get(),
            "angle_unc_t_pct": self.angle_unc_t_pct_var.get(),
            "angle_unc_eps_pct": self.angle_unc_eps_pct_var.get(),
            "angle_unc_mu_pct": self.angle_unc_mu_pct_var.get(),
            "cbar_auto": self.cbar_auto_var.get(),
            "cbar_min": self.cbar_min_var.get(),
            "cbar_max": self.cbar_max_var.get(),
            "inv_freq_mode": self.inv_freq_mode_var.get(),
            "inv_freq_list": self.inv_freq_list_var.get(),
            "inv_target_start": self.inv_target_start_var.get(),
            "inv_target_stop": self.inv_target_stop_var.get(),
            "inv_target_step": self.inv_target_step_var.get(),
            "inv_angle_start": self.inv_angle_start_var.get(),
            "inv_angle_stop": self.inv_angle_stop_var.get(),
            "inv_angle_step": self.inv_angle_step_var.get(),
            "inv_wave_pol": self.inv_wave_pol_var.get(),
            "inv_top_n": self.inv_top_n_var.get(),
            "inv_percentile": self.inv_percentile_var.get(),
            "inv_uncertainty": self.inv_uncertainty_var.get(),
            "inv_unc_t_pct": self.inv_unc_t_pct_var.get(),
            "inv_unc_eps_pct": self.inv_unc_eps_pct_var.get(),
            "inv_unc_mu_pct": self.inv_unc_mu_pct_var.get(),
            "inv_score_mode": self.inv_score_mode_var.get(),
            "inv_requirement_db": self.inv_requirement_db_var.get(),
            "mix_rule": self.mix_rule_var.get(),
            "mix_objective": self.mix_objective_var.get(),
            "mix_prop_source": self.mix_prop_source_var.get(),
            "mix_prop_eps_re": self.mix_prop_eps_re_var.get(),
            "mix_prop_eps_im": self.mix_prop_eps_im_var.get(),
            "mix_prop_mu_re": self.mix_prop_mu_re_var.get(),
            "mix_prop_mu_im": self.mix_prop_mu_im_var.get(),
            "mix_prop_file": self.mix_prop_file_var.get(),
            "mix_prop_weps": self.mix_prop_weps_var.get(),
            "mix_prop_wmu": self.mix_prop_wmu_var.get(),
            "mix_perf_metric": self.mix_perf_metric_var.get(),
            "mix_perf_target": self.mix_perf_target_var.get(),
            "mix_perf_angle_start": self.mix_perf_angle_start_var.get(),
            "mix_perf_angle_stop": self.mix_perf_angle_stop_var.get(),
            "mix_perf_angle_step": self.mix_perf_angle_step_var.get(),
            "mix_perf_wave_pol": self.mix_perf_wave_pol_var.get(),
            "mix_thickness": self.mix_thickness_var.get(),
            "mix_freq_mode": self.mix_freq_mode_var.get(),
            "mix_freq_list": self.mix_freq_list_var.get(),
            "mix_target_start": self.mix_target_start_var.get(),
            "mix_target_stop": self.mix_target_stop_var.get(),
            "mix_target_step": self.mix_target_step_var.get(),
            "mix_max_evals": self.mix_max_evals_var.get(),
            "mix_top_n": self.mix_top_n_var.get(),
            "mix_seed": self.mix_seed_var.get(),
            "mix_score_mode": self.mix_score_mode_var.get(),
            "mix_unc_t_pct": self.mix_unc_t_pct_var.get(),
            "mix_unc_eps_pct": self.mix_unc_eps_pct_var.get(),
            "mix_unc_mu_pct": self.mix_unc_mu_pct_var.get(),
            "mix_refine": self.mix_refine_var.get(),
            "mix_uncertainty": self.mix_uncertainty_var.get(),
            "dark_mode": self.dark_mode_var.get(),
        }
        state = {
            "layers": [layer_config_to_dict(layer) for layer in self.layers],
            "controls": controls,
            "mixes": {"components": [dict(c) for c in self.mix_components]},
            "tolerance_setup": self.thickness_tab.capture_setup(),
            "robust_setup": self.robust_settings.stored_values(),
        }
        scales = {name: {key: list(limits) for key, limits in control.limits.items()}
                  for name, control in self._color_scale_controls().items() if control.limits}
        if scales:  # absent, a loaded project keeps the session's fixed scales
            state["color_scales"] = scales
        if self.verification_sampling:
            state["verification_sampling"] = dict(self.verification_sampling)
        return state

    def _color_scale_controls(self) -> dict[str, object]:
        """Fixed color-scale owners by the workspace name stored in projects."""
        controls = {mode: panel.color_scale for mode, panel in getattr(self, "analysis_panels", {}).items()}
        if hasattr(self, "inv_color_scale"):
            controls["Inverse Design"] = self.inv_color_scale
        return controls

    @staticmethod
    def _parse_color_scales(raw: dict[str, object]) -> dict[str, dict[str, tuple[float, float]]]:
        parsed: dict[str, dict[str, tuple[float, float]]] = {}
        for name, scales in raw.items():
            if not isinstance(scales, dict):
                raise ValueError(f"Project color scales for {name}: expected an object.")
            for key, limits in scales.items():
                if not isinstance(limits, list) or len(limits) != 2 or any(isinstance(limit, bool) for limit in limits):
                    raise ValueError(f"Project color scale {name} / {key}: expected [min, max].")
                try:
                    parsed.setdefault(str(name), {})[str(key)] = fixed_color_limits(*limits)
                except ValueError as exc:
                    raise ValueError(f"Project color scale {name} / {key}: {exc}") from None
        return parsed

    def _apply_project_state(self, state: dict[str, object]) -> None:
        check_entries("Project", state, PROJECT_PARTS, PROJECT_PARTS[:3])
        layers_data = state["layers"]
        controls = state["controls"]
        if not isinstance(layers_data, list):
            raise ValueError("Project layers must be a list.")
        from .thickness_envelopes import SETUP_DEFAULTS, validate_setup
        if 'tolerance_setup' in state:
            check_entries("Thickness setup", state['tolerance_setup'], (*SETUP_DEFAULTS, 'mode'), SETUP_DEFAULTS)
        tolerance_setup = validate_setup(state.get('tolerance_setup', {}))
        from .robust_config import ROBUST_DEFAULTS, validate_robust_setup
        for part, entries in (('robust_setup', ROBUST_DEFAULTS), ('verification_sampling', ('samples', 'seed'))):
            if part in state:
                check_entries(part, state[part], entries, entries)
        robust_setup = validate_robust_setup(state.get('robust_setup', {}))
        sampling = state.get('verification_sampling', {})
        verification = validate_robust_setup({**robust_setup, **sampling})

        loaded_layers: list[LayerConfig] = []
        for idx, raw_layer in enumerate(layers_data, start=1):
            if not isinstance(raw_layer, dict):
                raise ValueError(f"Layer {idx}: expected an object.")
            loaded_layers.append(layer_config_from_dict(raw_layer, idx))

        str_vars: dict[str, StringVar] = {
            "f_start": self.f_start_var,
            "f_stop": self.f_stop_var,
            "f_step": self.f_step_var,
            "backing": self.backing_var,
            "output": self.output_var,
            "ibc_batch_start": self.ibc_batch_start_var,
            "ibc_batch_stop": self.ibc_batch_stop_var,
            "ibc_batch_step": self.ibc_batch_step_var,
            "ibc_batch_unit": self.ibc_batch_unit_var,
            "ibc_batch_output_dir": self.ibc_batch_output_dir_var,
            "ibc_batch_prefix": self.ibc_batch_prefix_var,
            "unc_t_pct": self.unc_t_pct_var,
            "unc_eps_pct": self.unc_eps_pct_var,
            "unc_mu_pct": self.unc_mu_pct_var,
            "angle_f_start": self.angle_f_start_var,
            "angle_f_stop": self.angle_f_stop_var,
            "angle_f_step": self.angle_f_step_var,
            "angle_start": self.angle_start_var,
            "angle_stop": self.angle_stop_var,
            "angle_step": self.angle_step_var,
            "wave_pol": self.wave_pol_var,
            "angle_output": self.angle_output_var,
            "angle_unc_t_pct": self.angle_unc_t_pct_var,
            "angle_unc_eps_pct": self.angle_unc_eps_pct_var,
            "angle_unc_mu_pct": self.angle_unc_mu_pct_var,
            "cbar_min": self.cbar_min_var,
            "cbar_max": self.cbar_max_var,
            "inv_freq_mode": self.inv_freq_mode_var,
            "inv_freq_list": self.inv_freq_list_var,
            "inv_target_start": self.inv_target_start_var,
            "inv_target_stop": self.inv_target_stop_var,
            "inv_target_step": self.inv_target_step_var,
            "inv_angle_start": self.inv_angle_start_var,
            "inv_angle_stop": self.inv_angle_stop_var,
            "inv_angle_step": self.inv_angle_step_var,
            "inv_wave_pol": self.inv_wave_pol_var,
            "inv_max_evals": self.inv_max_evals_var,
            "inv_top_n": self.inv_top_n_var,
            "inv_percentile": self.inv_percentile_var,
            "inv_unc_t_pct": self.inv_unc_t_pct_var,
            "inv_unc_eps_pct": self.inv_unc_eps_pct_var,
            "inv_unc_mu_pct": self.inv_unc_mu_pct_var,
            "inv_score_mode": self.inv_score_mode_var,
            "inv_requirement_db": self.inv_requirement_db_var,
            "inv_seed": self.inv_seed_var,
            "mix_rule": self.mix_rule_var,
            "mix_objective": self.mix_objective_var,
            "mix_prop_source": self.mix_prop_source_var,
            "mix_prop_eps_re": self.mix_prop_eps_re_var,
            "mix_prop_eps_im": self.mix_prop_eps_im_var,
            "mix_prop_mu_re": self.mix_prop_mu_re_var,
            "mix_prop_mu_im": self.mix_prop_mu_im_var,
            "mix_prop_file": self.mix_prop_file_var,
            "mix_prop_weps": self.mix_prop_weps_var,
            "mix_prop_wmu": self.mix_prop_wmu_var,
            "mix_perf_metric": self.mix_perf_metric_var,
            "mix_perf_target": self.mix_perf_target_var,
            "mix_perf_angle_start": self.mix_perf_angle_start_var,
            "mix_perf_angle_stop": self.mix_perf_angle_stop_var,
            "mix_perf_angle_step": self.mix_perf_angle_step_var,
            "mix_perf_wave_pol": self.mix_perf_wave_pol_var,
            "mix_thickness": self.mix_thickness_var,
            "mix_freq_mode": self.mix_freq_mode_var,
            "mix_freq_list": self.mix_freq_list_var,
            "mix_target_start": self.mix_target_start_var,
            "mix_target_stop": self.mix_target_stop_var,
            "mix_target_step": self.mix_target_step_var,
            "mix_max_evals": self.mix_max_evals_var,
            "mix_top_n": self.mix_top_n_var,
            "mix_seed": self.mix_seed_var,
            "mix_score_mode": self.mix_score_mode_var,
            "mix_unc_t_pct": self.mix_unc_t_pct_var,
            "mix_unc_eps_pct": self.mix_unc_eps_pct_var,
            "mix_unc_mu_pct": self.mix_unc_mu_pct_var,
        }
        bool_vars: dict[str, BooleanVar] = {
            "ibc_refine_rows": self.ibc_refine_rows_var,
            "uncertainty": self.uncertainty_var,
            "angle_uncertainty": self.angle_uncertainty_var,
            "cbar_auto": self.cbar_auto_var,
            "inv_uncertainty": self.inv_uncertainty_var,
            "inv_refine": self.inv_refine_var,
            "mix_refine": self.mix_refine_var,
            "mix_uncertainty": self.mix_uncertainty_var,
            "dark_mode": self.dark_mode_var,
        }

        # Older projects also carry settings of retired controls; they are ignored.
        check_entries("Project settings", controls, {
            *str_vars, *bool_vars, "ibc_batch_layer", "angle_compare_both",
            "heatmap_metric", "uncertainty_view", "slice_angle", "slice_freq",
            *(key for key in controls if key.startswith("thk_"))})
        # One that is missing gets its default, not what the previous project left there.
        restored_controls = {key: var.default for key, var in str_vars.items()}
        for key, var in str_vars.items():
            if key in controls:
                value = controls[key]
                if isinstance(value, bool) or not isinstance(value, (str, int, float)):
                    raise ValueError(f"Project setting {key} must be text.")
                value = str(value)
                if key in {
                    "wave_pol",
                    "inv_wave_pol",
                    "mix_perf_wave_pol",
                }:
                    # Migrate legacy HH/VV project values to unambiguous
                    # plane-wave TE/TM labels.
                    value = ('Both' if key in ('inv_wave_pol', 'wave_pol') and len(inverse_polarizations(value))>1 else normalize_wave_polarization(value).upper())
                elif key == "backing":
                    value = normalize_backing(value)
                elif key == "inv_score_mode":
                    if value.startswith("Worst-case"):
                        value = INVERSE_SCORE_MODE_OPTIONS[0]
                    elif value.startswith("Average mean"):
                        value = INVERSE_SCORE_MODE_OPTIONS[1]
                elif key == "mix_objective":
                    lowered = value.strip().lower()
                    if "performance" in lowered:
                        value = MIX_OBJECTIVE_PERFORMANCE
                    elif lowered.startswith("match") or lowered.startswith("find") and "stack" not in lowered:
                        value = MIX_OBJECTIVE_PROPERTY
                    elif lowered.startswith("predict"):
                        value = MIX_OBJECTIVE_FORWARD
                elif key == "mix_rule":
                    value = MIX_RULE_LABELS[normalize_mix_rule(value)]
                if var.combo is not None and var.combo.findText(value) < 0:
                    raise ValueError(f'Project setting {key}: "{value}" is not one of the choices.')
                restored_controls[key] = value
        inverse_requirement_target(restored_controls['inv_score_mode'], restored_controls['inv_requirement_db'])
        restored_bools = {key: project_flag(controls.get(key, var.default), "Project settings", key)
                          for key, var in bool_vars.items()}
        compare_both = project_flag(controls.get("angle_compare_both", False), "Project settings", "angle_compare_both")
        batch_layer = controls.get("ibc_batch_layer", "")  # its number and material, as in the list of layers
        batch_number = str(batch_layer).split(".")[0]
        if batch_layer != "" and batch_number not in [
                str(i) for i, layer in enumerate(loaded_layers, start=1) if not layer.is_sheet]:
            raise ValueError(f"Project setting ibc_batch_layer: {batch_layer} is not a material layer of the stack.")

        mixes = state["mixes"]
        mix_components: list[dict] = []
        check_entries("Project mixes", mixes, ("components",), ("components",))
        raw_components = mixes["components"]
        if not isinstance(raw_components, list):
            raise ValueError("Project mix components must be a list.")
        for index, raw in enumerate(raw_components, start=1):
            label = f"Mix component {index}"
            shaped = isinstance(raw, dict) and any(key in raw for key in SHAPE_ENTRIES)
            check_entries(label, raw, (*RECIPE_ENTRIES, "units", *SHAPE_ENTRIES), RECIPE_ENTRIES + SHAPE_ENTRIES * shaped)
            for key in (*RECIPE_ENTRIES[1:], *("aspect",) * shaped):
                project_number(raw[key], label, key)
            if raw.get("units", "volume_percent") != "volume_percent":
                raise ValueError(f'{label}: units must be "volume_percent".')
            try:
                migrated = dict(raw)
                if "units" not in raw:  # a recipe from before the bounds were volume shares
                    migrated.update(min=0.0, max=100.0, units="volume_percent")
                mix_components.append(self._coerce_mix_component(migrated))
            except (TypeError, ValueError) as exc:
                raise ValueError(f"{label}: {exc}") from exc
        color_scales = state.get("color_scales")
        if color_scales is not None:
            check_entries("Color scales", color_scales, self._color_scale_controls())
            color_scales = self._parse_color_scales(color_scales)

        # Finish parsing the complete project before touching controls, layers,
        # results or dirty-state signals. An invalid load leaves the study intact.
        self._leave_project()
        for key, value in restored_controls.items():
            str_vars[key].set(value)
        for key, value in restored_bools.items():
            bool_vars[key].set(value)

        self.layers = loaded_layers
        self.thickness_tab.restore_setup(tolerance_setup)
        self.robust_settings.restore(robust_setup)
        self.verification_sampling = {key: verification[key] for key in ('samples', 'seed')} if sampling else {}
        if hasattr(self, "_inverse_verification_dialog"):
            for key, field in self._inverse_verification_dialog.fields.items():
                field.setText(str(verification[key]))
            self._inverse_verification_dialog.sync_settings()
            self._inverse_verification_dialog.result = None
            self._inverse_verification_dialog.table.setRowCount(0)
            self._inverse_verification_dialog.export_button.setEnabled(False)
            self._inverse_verification_dialog.select_button.setEnabled(False)
            self._inverse_verification_dialog.details.clear()
            self._inverse_verification_dialog.status.clear()
        self.mix_components = mix_components
        if color_scales is not None:
            for name, control in self._color_scale_controls().items():
                control.limits = dict(color_scales.get(name, {}))
        self._refresh_layers()
        if compare_both:
            self.wave_pol_var.set('Both')
        self._sync_inverse_objective()
        # The layer choices are rebuilt from the restored stack, so the saved
        # selection is re-applied after the combo is repopulated.
        labels = [label for _idx, label in self._thickness_layer_choices()]
        self.ibc_batch_layer_var.set(next(
            (label for label in labels if label.startswith(f"{batch_number}.")), labels[0] if labels else ""))
        self._refresh_ibc_batch_preview()
        self._sync_inverse_freq_mode_state()
        self._sync_inverse_uncertainty_state()
        self._sync_mix_freq_mode_state()
        self._sync_mix_uncertainty_state()
        self._sync_mix_objective_state()
        self._sync_cbar_state()

        self._apply_theme()
        self.inverse_plot_freqs = []
        self.inverse_plot_samples = []
        self.inverse_candidates = []
        self._inverse_checkpoint = None
        self.inverse_recovery_path.clear()
        self._inverse_result_identity = None
        self._inverse_progress = None
        self.inv_extend_btn.setEnabled(False)
        self.inv_setup_status.clear()
        self.inverse_result_metadata = {}
        self._clear_analysis_results()
        self._inverse_summary = ''
        self._inverse_page_index = 0
        self.inv_result_status.setText('Analyze all combinations from Setup to compare candidates here.')
        self._sync_mode_chrome()
        self.mix_candidates = []
        self.mix_plot_data = []
        self.mix_preview = None
        self._refresh_inverse_results_list()
        self._refresh_mix_components_list()
        self._refresh_mix_results_list()
        self._update_plot()
