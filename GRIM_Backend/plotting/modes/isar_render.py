"""GUI selection handling and rendering for computed ISAR images."""
from __future__ import annotations

import weakref

import numpy as np
from . import common
from . import isar_mode as computation
from GRIM_Backend.datasets.periodic_azimuth import separation
from GRIM_Backend.isar.geometry import (
    aperture_bands, aperture_indices, angular_sublooks, shown_extent, draw_image, attach_block_peak_probe,
    blank_unsupported, image_axis_labels,
)
from GRIM_Backend.isar.quality import reconstruction_advisories
from GRIM_Backend.plotting.low_plots import colorbar_gap, need_height, panel_title
from GRIM_Backend.plotting.spaced_ticks import space_ticks



def _spin_band_bounds(lo_spin, hi_spin, lo: float, hi: float) -> tuple[float, float]:
    """Widen a spin-box band by half a display step and open it at range limits.

    The spins round their range and value to their display decimals, so an
    exact comparison can drop the dataset's endpoint frequency even when the
    band is left at its "full band" default.
    """
    tolerance = 0.0
    decimals = getattr(lo_spin, "decimals", None)
    if callable(decimals):
        tolerance = 0.5 * 10.0 ** -int(decimals())
    low, high = lo - tolerance, hi + tolerance
    minimum = getattr(lo_spin, "minimum", None)
    if callable(minimum) and lo <= float(minimum()):
        low = -np.inf
    maximum = getattr(hi_spin, "maximum", None)
    if callable(maximum) and hi >= float(maximum()):
        high = np.inf
    return low, high


def render(self, *, composite=False) -> None:
    """Capture all selected dataset/elevation/polarization panels as one job."""
    self.last_plot_mode = "isar_composite" if composite else "isar_image"
    self._start_plot_render()
    datasets = self._selected_datasets()
    if not datasets:
        self.status.showMessage("Select a dataset before plotting.")
        return
    reference = self._preflight_plot_datasets(datasets)
    if reference is None:
        return
    selected = {
        "azimuth": reference.azimuths[sorted(self._selected_indices(self.list_az))],
        "frequency": reference.frequencies[sorted(self._selected_indices(self.list_freq))],
        "elevation": self._selected_values(self.list_elev),
    }
    pol_values = self._selected_values(self.list_pol)
    if any(not len(values) for values in selected.values()) or not len(pol_values):
        self.status.showMessage("Select azimuths, frequencies, elevations, and polarizations to plot.")
        return
    advanced = getattr(self, "isar_advanced", None)
    if advanced is not None:
        advanced.set_plot_mode(self.last_plot_mode)
    options = dict(advanced.options()) if advanced is not None else {}
    options["aperture_mode"] = "composite" if composite else "coherent"
    options["memory_limit_bytes"] = computation.resolve_memory_limit(
        options.get("memory_limit_bytes"), use_environment=False)
    requests, skipped = [], []
    cells, retained, peak, count = 0, 0, 0, 0
    for name, dataset in datasets:
        indices = {axis: self._axis_selection_for_dataset(reference, dataset, axis, values)
                   for axis, values in selected.items()}
        if any(ids is None for ids in indices.values()):
            skipped.append(name)
            continue
        indices["azimuth"] = np.unique(indices["azimuth"])  # both ends of a full turn can be one sample
        for pol in pol_values:
            pol_ids = self._indices_for_values(dataset.polarizations, [pol], tol=0.)
            if pol_ids is None:
                skipped.append(f"{name}/{pol}")
                continue
            for elev in indices["elevation"]:
                selection = dict(indices, elevation=int(elev), polarization=int(pol_ids[0]))
                request = _prepare(self, dataset, selection, reference, options, composite=composite)
                if request is None:
                    self.status.showMessage(f"{name}: {self.status.currentMessage()}")
                    return
                request['source_dataset_name'] = name
                requests.append(request)
                count += len(request['bands'])
                if count > common.MAX_WATERFALL_PANELS:
                    self.status.showMessage(f"ISAR blocked: selection creates more than {common.MAX_WATERFALL_PANELS} panels; select fewer datasets, elevations, or polarizations.")
                    return
                cells += request['_display_cells']
                peak = max(peak, retained + request['_estimated_peak'])
                retained += request['_estimated_retained']
                try:
                    with computation.compute_memory_policy(request['memory_limit_bytes'],
                            allow_exceed=request.get('memory_allow_exceed', False)):
                        computation._validate_isar_working_set(peak, operation="ISAR selection")
                except ValueError as exc:
                    self.status.showMessage(f"ISAR blocked: {exc}")
                    return
    if not requests:
        self.status.showMessage("No compatible selected data for ISAR. " + ", ".join(skipped))
        return
    params = dict(requests[0])
    if len(requests) > 1 or len(datasets) > 1:
        params['panel_requests'] = requests
        params['dataset'] = self.active_dataset
    params['selected_dataset_tokens'] = tuple(id(dataset) for _, dataset in datasets)
    params['skipped_datasets'] = skipped
    self._isar_submit(params)


def _prepare(self, dataset, selection, reference, options, *, composite=False) -> dict | None:
    """Validate and capture one dataset/elevation/polarization recipe."""
    if dataset is None:
        self.status.showMessage("Select a dataset before plotting.")
        return
    image_mode = options.get("aperture_mode", "auto")
    composite_side = int(options.get("composite_side", computation._COMPOSITE_GRID_SIDE))
    use_composite = lambda span: image_mode == "composite" or (image_mode == "auto" and span > computation._COMPOSITE_SPAN_DEG)

    flip_x_widget = getattr(self, "chk_isar_flip_x", None)
    if flip_x_widget is not None and hasattr(flip_x_widget, "setEnabled"):
        flip_x_widget.setEnabled(True)
    flip_x = bool(flip_x_widget.isChecked()) if flip_x_widget is not None else False
    flip_y_widget = getattr(self, "chk_isar_flip_y", None)
    flip_y = bool(flip_y_widget.isChecked()) if flip_y_widget is not None else False
    contract_assumptions: list[str] = []
    metadata_notes: list[str] = []
    try:
        preflight_error = computation._isar_preflight_error(
            dataset,
            flip_x=flip_x,
            flip_y=flip_y,
            undeclared_out=contract_assumptions,
            notes_out=metadata_notes,
        )
    except (TypeError, ValueError) as exc:
        self.status.showMessage(f"ISAR blocked: invalid convention metadata: {exc}.")
        return
    if preflight_error is not None:
        self.status.showMessage(f"ISAR blocked: {preflight_error}.")
        return

    az_indices = sorted(selection["azimuth"])
    if not az_indices:
        self.status.showMessage("Select one or more azimuths/aspects to plot.")
        return

    azimuth_degrees = computation._angle_values_to_degrees(dataset, "azimuth", dataset.azimuths)

    # Optional aperture window (the scrub workflow): keep only selected
    # azimuths within ±width/2 of the center look angle, with 0/360 wrap.
    ap_widget = getattr(self, "chk_isar_aperture", None)
    az_center_deg: float | None = None
    if ap_widget is not None and ap_widget.isChecked():
        ap_center = float(self.spin_isar_ap_center.value())
        ap_width = float(self.spin_isar_ap_width.value())
        if not np.isfinite(ap_center) or not np.isfinite(ap_width) or ap_width <= 0.0:
            self.status.showMessage("ISAR aperture: center/width must be finite and width positive.")
            return
        keep = np.abs(separation(azimuth_degrees[az_indices], ap_center)) <= ap_width / 2.0 + 1e-9
        az_indices = aperture_indices(
            [i for i, k in zip(az_indices, keep) if k], azimuth_degrees, ap_center)
        az_center_deg = ap_center
        if len(az_indices) < 2:
            self.status.showMessage(
                f"ISAR aperture {ap_center:g}° ± {ap_width / 2.0:g}° contains fewer "
                "than 2 selected azimuth samples."
            )
            return

    freq_indices = sorted(selection["frequency"])
    if not freq_indices:
        self.status.showMessage("Select one or more frequencies to plot.")
        return

    # Optional frequency sub-band: keep only selected frequencies inside
    # [min, max] so an engineer can sweep bands numerically instead of
    # re-selecting thousands of list entries per image.
    band_widget = getattr(self, "chk_isar_freq_band", None)
    if band_widget is not None and band_widget.isChecked():
        f_lo = float(self.spin_isar_freq_min.value())
        f_hi = float(self.spin_isar_freq_max.value())
        if f_hi <= f_lo:
            self.status.showMessage("ISAR freq band: max must exceed min.")
            return
        fvals = dataset.frequencies
        band_lo, band_hi = _spin_band_bounds(self.spin_isar_freq_min, self.spin_isar_freq_max, f_lo, f_hi)
        (band_lo, band_hi), _ = common.selection_for_dataset(
            reference, dataset, 'frequency', [band_lo, band_hi])
        freq_indices = [i for i in freq_indices if band_lo <= float(fvals[i]) <= band_hi]
        if len(freq_indices) < 2:
            self.status.showMessage(
                f"ISAR freq band [{f_lo:g}, {f_hi:g}] contains fewer than 2 "
                "of the selected frequency samples."
            )
            return
    if len(freq_indices) < 2:
        self.status.showMessage("Select at least 2 frequency samples for ISAR imaging.")
        return

    pol_idx = selection["polarization"]
    elev_idx = selection["elevation"]
    elevation_deg = float(
        computation._angle_values_to_degrees(
            dataset,
            "elevation",
            [dataset.elevations[elev_idx]],
        )[0]
    )
    if abs(float(np.cos(np.deg2rad(elevation_deg)))) < 1.0e-6:
        self.status.showMessage(
            "Azimuth ISAR is degenerate at elevation ±90° for the horizontal image plane."
        )
        return

    az_interp_widget = getattr(self, "chk_isar_az_interp", None)
    az_interp_on = not composite and az_interp_widget is not None and az_interp_widget.isChecked()
    az_target_deg: np.ndarray | None = None
    if az_interp_on:
        az_min = float(self.spin_isar_az_min.value())
        az_max = float(self.spin_isar_az_max.value())
        az_step = float(self.spin_isar_az_step.value())
        if az_center_deg is None:
            # The grid has the numbers of the active dataset: 175 to 185 may be stored as 175 to -175.
            # A full circle needs no center: it has every angle, and its image has the body's axes.
            looks = aperture_indices(az_indices, azimuth_degrees, 0.0)
            numbers = np.sort(computation._angle_values_to_degrees(
                dataset, "azimuth", common.numbered_axis(reference, dataset, "azimuth")[looks]))
            turned = np.any(np.abs(numbers - np.sort(azimuth_degrees[looks])) > 1.0)
            gaps = np.diff(numbers, append=numbers[0] + 360.0)
            before = int(np.argmax(gaps)) + 1
            if gaps[before - 1] > gaps[-1] + 1e-6:  # the sector passes the seam: it starts after the largest gap
                numbers = np.r_[numbers[before:] - 360.0, numbers[:before]]
                turned = True
            if turned and gaps.max() > 1.5 * np.median(gaps):
                az_indices, az_center_deg = looks, float(np.mean(numbers))
        try:
            az_target_deg = computation._bounded_uniform_azimuth_grid(
                az_min,
                az_max,
                az_step,
                frequency_count=len(freq_indices),
            )
            az_target_deg = computation._validated_azimuth_target(
                dataset,
                az_indices,
                az_target_deg,
                aperture_center_degrees=az_center_deg,
            )
        except ValueError as exc:
            self.status.showMessage(f"ISAR azimuth interp blocked: {exc}.")
            return
        if az_target_deg.size < 2:
            self.status.showMessage("ISAR azimuth interp grid needs ≥2 samples.")
            return

    if az_interp_on or az_center_deg is not None:
        # Explicit resample collapses the multi-band view into a single image —
        # and circular aperture mode must keep a 0°/360° crossing coherent.
        bands: list[list[int]] = [az_indices] if len(az_indices) >= 2 else []
        band_centers = [az_center_deg] * len(bands)
    else:
        try:
            bands, band_centers = aperture_bands(az_indices, azimuth_degrees)
        except ValueError as exc:
            self.status.showMessage(f"ISAR selection: {exc}")
            return
    if not bands or any(len(b) < 2 for b in bands):
        self.status.showMessage(
            "Each angular sector needs at least 2 samples for ISAR imaging; an isolated sample cannot form an image."
        )
        return
    if len(bands) > common.MAX_WATERFALL_PANELS:
        self.status.showMessage(
            f"ISAR blocked: selection would create {len(bands)} panels (limit "
            f"{common.MAX_WATERFALL_PANELS}). Select contiguous azimuth/aspect "
            "samples or enable one aperture/interpolation window."
        )
        return

    freq_values_full = dataset.frequencies[freq_indices]
    freq_order = np.argsort(freq_values_full)
    freq_indices_sorted = [freq_indices[i] for i in freq_order]
    freq_values = freq_values_full[freq_order].astype(float)
    if np.any(np.diff(freq_values) <= 0) or not np.all(np.isfinite(freq_values)):
        self.status.showMessage(
            "Frequency samples must be finite and strictly increasing for ISAR imaging."
        )
        return

    freq_unit = str((dataset.units or {}).get("frequency", ""))
    freq_hz = freq_values * computation._unit_to_hz_scale(freq_unit)
    df = float(np.mean(np.diff(freq_hz)))
    if df <= 0.0:
        self.status.showMessage("ISAR imaging requires increasing frequency samples.")
        return

    units_combo = getattr(self, "combo_isar_units", None)
    unit_name, unit_scale = computation._length_unit(units_combo.currentText() if units_combo else "in")

    recon_combo = getattr(self, "combo_isar_recon", None)
    recon_text = recon_combo.currentText() if recon_combo is not None else "Recommended"
    recon_lower = recon_text.lower()
    if recon_lower.startswith("recommended"):
        recon = "auto"
    elif "backprojection" in recon_lower:
        recon = "backprojection"
    elif "accurate" in recon_lower or "cartesian" in recon_lower:
        recon = "accurate"
    else:
        recon = "fft"
    # Byte-based worker preflight. Display-cell caps alone do not account for
    # the complex source slice or FFT temporaries.
    retain_complex = False  # reconstruct the captured source only when Mask Cut is opened
    estimated_resident = 0
    estimated_peak = 0
    total_display_cells = 0
    for band, band_center in zip(bands, band_centers):
        band_degrees = azimuth_degrees[band]
        if band_center is not None:
            band_degrees = computation._unwrap_degrees(band_degrees, band_center)
        band_span = float(np.max(band_degrees) - np.min(band_degrees))
        try:
            with computation.compute_memory_policy(options["memory_limit_bytes"],
                    allow_exceed=options.get("memory_allow_exceed", False)):
                method = computation.plan_isar(
                    band_degrees, freq_hz, elevation_degrees=elevation_deg,
                    scene_half_extent_m=options.get("scene_half_extent_m"), reconstruction=recon, mode=image_mode,
                    look_center_degrees=band_center, azimuth_grid=az_target_deg is not None,
                )["selected_reconstruction"]
        except ValueError as exc:
            self.status.showMessage(f"ISAR planning: {exc}")
            return
        if use_composite(band_span):
            try:
                looks = angular_sublooks(range(len(band)), band_degrees, maximum_span=computation._COMPOSITE_SUB_DEG)
            except ValueError as exc:
                self.status.showMessage(f"ISAR composite: {exc}")
                return
            sublook_count = max(map(len, looks))
            from GRIM_Backend.isar.source_frame import processing_params
            processing = processing_params(dict(dataset=dataset, az_center_deg=band_center))
            with computation.compute_memory_policy(options["memory_limit_bytes"],
                    allow_exceed=options.get("memory_allow_exceed", False)):
                grid_plan = computation._composite_geometry(processing['dataset'], band, freq_hz, unit_scale,
                    recon=method, elevation_deg=elevation_deg, az_center_deg=processing.get('az_center_deg'),
                    composite_side=composite_side, scene_half_extent_m=options.get("scene_half_extent_m"))
            if isinstance(grid_plan, str):
                self.status.showMessage(grid_plan)
                return
            output_shape = grid_plan[-1]
            retained = 12 * output_shape[0] * output_shape[1]  # magnitude, display, artist
            if method == "backprojection":
                from GRIM_Backend.isar.backprojection import geometry, working_set_bytes
                look = max(looks, key=len)
                try:
                    with computation.compute_memory_policy(options["memory_limit_bytes"],
                            allow_exceed=options.get("memory_allow_exceed", False)):
                        axes = geometry(np.asarray(band_degrees)[look], freq_hz, elevation_deg)[4]
                except ValueError as exc:
                    self.status.showMessage(f"ISAR planning: {exc}")
                    return
                working = working_set_bytes(axes, len(freq_hz))
            else:
                working = computation._estimate_band_working_set_bytes(
                    sublook_count, len(freq_indices_sorted), reconstruction=method, retain_complex=False)
            working += retained + computation.BATCH_BYTES
        elif method == "backprojection":
            from GRIM_Backend.isar.backprojection import geometry, working_set_bytes
            try:
                with computation.compute_memory_policy(options["memory_limit_bytes"],
                        allow_exceed=options.get("memory_allow_exceed", False)):
                    axes = geometry(band_degrees, freq_hz, elevation_deg,
                        options.get("scene_half_extent_m"), band_center)[4]
            except ValueError as exc:
                self.status.showMessage(f"ISAR planning: {exc}")
                return
            output_shape = (len(axes[0]), len(axes[1]))
            working = working_set_bytes(axes, len(freq_hz))
            retained = (20 if retain_complex else 12) * output_shape[0] * output_shape[1]
            if retain_complex:
                native_bytes = 16 * len(band) * len(freq_hz)
                retained += native_bytes
                working += native_bytes
        else:
            az_count = int(az_target_deg.size) if az_target_deg is not None else len(band)
            working = computation._estimate_band_working_set_bytes(
                az_count,
                len(freq_indices_sorted),
                reconstruction=method,
                retain_complex=retain_complex,
            )
            n_az_fft = computation._fft_size(az_count)
            n_freq_fft = computation._fft_size(len(freq_indices_sorted))
            output_shape = (n_az_fft, n_freq_fft)
            retained = (20 if retain_complex else 12) * n_az_fft * n_freq_fft
        total_display_cells += output_shape[0] * output_shape[1]
        estimated_peak = max(estimated_peak, estimated_resident + working)
        estimated_resident += retained
    try:
        with computation.compute_memory_policy(options["memory_limit_bytes"],
                allow_exceed=options.get("memory_allow_exceed", False)):
            computation._validate_isar_working_set(
                estimated_peak,
                operation="ISAR selection",
            )
    except ValueError as exc:
        self.status.showMessage(f"ISAR blocked: {exc}.")
        return

    params = {
        **options,
        "dataset": dataset,
        "retain_complex": retain_complex,
        "retain_mask_source": False,
        "decimate_display": False,
        "plot_mode": self.last_plot_mode,
        # Identity token: if the active figure changed while computing (user
        # switched tabs), the finished result is dropped instead of being
        # painted onto whatever tab is now in front.
        "figure_token": self.plot_figure,
        "render_generation": getattr(self, "_plot_render_generation", 0),
        "bands": bands,
        "freq_indices_sorted": freq_indices_sorted,
        "elev_idx": elev_idx,
        "elevation_deg": elevation_deg,
        "pol_idx": pol_idx,
        "freq_hz": freq_hz,
        "df": df,
        "unit_scale": unit_scale,
        "unit_name": unit_name,
        "az_target_deg": az_target_deg,
        "az_center_deg": az_center_deg,
        "band_centers": band_centers,
        "window_name": str(self.combo_isar_window.currentText()),
        "recon": recon,
        "flip_x": flip_x,
        "flip_y": flip_y,
        "isar_contract_assumptions": contract_assumptions,
        "isar_metadata_notes": metadata_notes,
    }
    reference_for_dataset = getattr(self, "_python_reference_for_dataset", None)
    reference = reference_for_dataset(dataset) if callable(reference_for_dataset) else None
    if reference is not None:
        params["source_dataset_id"] = reference.dataset_id
        params["source_dataset_name"] = reference.name
    params["_estimated_peak"] = estimated_peak
    params["_estimated_retained"] = estimated_resident
    params["_display_cells"] = total_display_cells
    return params

def _panel_values(values) -> str:
    """One number if it holds for every panel, otherwise one per panel or their span."""
    texts = [f"{value:.3g}" for value in values]
    if len(set(texts)) == 1:
        return texts[0]
    return " / ".join(texts) if len(texts) <= 4 else f"{min(values):.3g} to {max(values):.3g}"


def _set_color_boxes(self, low, high) -> None:
    """Show color limits without drawing the plot again."""
    for spin, value in ((self.spin_plot_zmin, low), (self.spin_plot_zmax, high)):
        blocked = spin.blockSignals(True)
        spin.setValue(value)
        spin.blockSignals(blocked)


def set_own_limits_aside(self) -> None:
    """Azimuth vs. Downrange shares the color boxes: make them automatic if an ISAR image fitted them."""
    if (self.spin_plot_zmin.value(), self.spin_plot_zmax.value()) == getattr(self, "_isar_last_autofit_limits", None):
        _set_color_boxes(self, 0.0, 0.0)
        self._isar_limits_aside = True


def _take_own_limits_back(self) -> None:
    """The next ISAR image goes on with its limits, unless the user set others meanwhile."""
    if getattr(self, "_isar_limits_aside", False) and self.spin_plot_zmin.value() >= self.spin_plot_zmax.value():
        _set_color_boxes(self, *self._isar_last_autofit_limits)
    self._isar_limits_aside = False


def display_results(self, params: dict, band_results: list, elapsed: float) -> None:
    """GUI-thread half two: draw the computed band images. Runs from the
    mixin's worker-finished slot; everything Qt/matplotlib happens here."""
    stop_mask = getattr(self, "_stop_mask_cut", None)
    if callable(stop_mask):
        stop_mask()
    dataset = band_results[0].get("_panel_params", params)["dataset"]
    multi_selection = bool(params.get("panel_requests"))
    unit_name = params["unit_name"]
    az_target_deg = params["az_target_deg"]

    # Convert coherent magnitude to generic image intensity. Image formation
    # does not guarantee an absolute square-meter normalization, so neither
    # branch claims dBsm/dBke. Retain this full grid for analysis and export;
    # the image artist alone pools its interactive preview.
    for br in band_results:
        magnitude = np.asarray(br["magnitude"], dtype=np.float32)
        intensity = np.empty_like(magnitude, dtype=np.float32)
        np.multiply(magnitude, magnitude, out=intensity)
        if self._plot_scale_is_linear():
            br["isar_display"] = intensity
        else:
            np.maximum(intensity, np.float32(1.0e-12), out=intensity)
            np.log10(intensity, out=intensity)
            intensity *= np.float32(10.0)
            br["isar_display"] = intensity
        blank_unsupported(br, br["isar_display"])

    n_bands = len(band_results)
    square_widget = getattr(self, "chk_isar_square", None)
    square_aspect = bool(square_widget.isChecked()) if square_widget is not None else True

    self._remove_colorbar()
    release_native = getattr(self, "_release_native_plot_samples", None)
    if callable(release_native):
        release_native()
    self.plot_figure.clear()
    # Keep fixed-aspect panels and their colorbars together in the center.
    # Ordinary constrained layout reserves a full-width cell; the colorbar's
    # right-side anchor then pushes a smaller square image to that cell's edge.
    self.plot_figure.set_layout_engine('compressed' if square_aspect else 'constrained')
    self.plot_figure._grim_isar_layout = True
    if n_bands == 1:
        self.plot_ax = self.plot_figure.add_subplot(111)
        self.plot_axes = None
        active_axes = [self.plot_ax]
    else:
        columns = min(3, int(np.ceil(np.sqrt(n_bands))))
        slots = self.plot_figure.subplots(int(np.ceil(n_bands / columns)), columns, squeeze=False).ravel()
        active_axes = list(slots[:n_bands])
        for extra in slots[n_bands:]:
            extra.remove()
        self.plot_axes = active_axes
        self.plot_ax = active_axes[0]
        need_height(self.plot_figure, active_axes, 170)
        if multi_selection:  # Their titles are wider than most images.
            self.plot_figure.get_layout_engine().set(w_pad=0.18)
    self.plot_figure.set_facecolor(self._current_plot_bg())
    for ax in active_axes:
        self._style_axes(ax)

    cmap = self._effective_colormap()
    _take_own_limits_back(self)
    zmin = self.spin_plot_zmin.value()
    zmax = self.spin_plot_zmax.value()
    use_clamp = zmin < zmax
    shared_scale = bool(self.chk_colorbar_shared.isChecked())
    shared_limits = (
        common.finite_data_limits(br["isar_display"] for br in band_results)
        if shared_scale and not use_clamp
        else None
    )
    plot_vmin = zmin if use_clamp else (
        shared_limits[0] if shared_limits is not None else None
    )
    plot_vmax = zmax if use_clamp else (
        shared_limits[1] if shared_limits is not None else None
    )

    last_mesh = None
    self._isar_meshes = []
    overall_x_min = float("inf")
    overall_x_max = float("-inf")
    overall_y_min = float("inf")
    overall_y_max = float("-inf")
    for band_index, (ax, br) in enumerate(zip(active_axes, band_results)):
        panel_params = br.get("_panel_params", params)
        panel_band_index = br.get("_panel_band_index", band_index)
        x_min, x_max, y_min, y_max = shown_extent(br)
        # imshow on a uniform grid is several times faster than pcolormesh
        # for big arrays (1601-frequency datasets feel laggy with pcolormesh).
        from GRIM_Backend.plotting.adaptive_image import draw_adaptive_image
        draw = draw_image if br.get("display_decimated") else draw_adaptive_image
        mesh = draw(
            ax, br, br["isar_display"],
            cmap=cmap,
            vmin=plot_vmin,
            vmax=plot_vmax,
        )
        if br.get("display_decimated") and "display_peak_x_indices" in br:
            attach_block_peak_probe(mesh, br["display_x_edges"], br["display_y_edges"],
                br["x_range"], br["y_range"], br["display_peak_x_indices"], br["display_peak_y_indices"])
        from GRIM_Backend.plotting.image_analysis import attach_isar_record
        attach_isar_record(self, mesh, br, panel_params)
        self._mark_datasets(mesh, panel_params["dataset"])
        from GRIM_Backend.isar.masking import image_from_band, MaskImageRequest
        if panel_params.get("retain_mask_source", True):
            mesh._grim_mask_source = image_from_band(br, panel_params)
        else:
            # Keep a numerical recipe, not the native images or Qt callbacks.
            captured = {key: value for key, value in panel_params.items()
                        if not key.startswith('_') and key not in ('figure_token', 'cancel_check', 'progress')}
            captured['bands'] = [list(panel_params['bands'][panel_band_index])]
            if panel_params.get('band_centers'):
                captured['band_centers'] = [panel_params['band_centers'][panel_band_index]]
            name = f"{'Composite' if br.get('composite') else 'ISAR'} {br['az_values'][0]:g}°–{br['az_values'][-1]:g}°"
            mesh._grim_mask_source = MaskImageRequest(name, captured,
                source_digest=br.get('source_selection_digest'),
                metadata=image_from_band(br, panel_params).metadata)
        if square_aspect:
            # Preserve the selected coordinate limits on every redraw. With
            # constrained layout and a colorbar, adjustable="datalim" can
            # repeatedly expand them as the layout recalculates the axes box
            # (for example on each overlay-drag frame). Adjust the box instead
            # so distances stay 1:1 without changing the user's zoom.
            ax.set_aspect("equal", adjustable="box")
        last_mesh = mesh
        self._isar_meshes.append(mesh)
        overall_x_min = min(overall_x_min, x_min)
        overall_x_max = max(overall_x_max, x_max)
        overall_y_min = min(overall_y_min, y_min)
        overall_y_max = max(overall_y_max, y_max)
        if n_bands > 1 or multi_selection:
            title = f"{float(br['az_values'][0]):g}°–{float(br['az_values'][-1]):g}°"
            if multi_selection:
                panel_dataset = panel_params['dataset']
                ax._grim_panel_name = panel_params.get("source_dataset_name", "Dataset")
                title = panel_title(ax._grim_panel_name, (
                    str(panel_dataset.polarizations[panel_params['pol_idx']]),
                    f"{common.angular_axis_name(panel_dataset, 'elevation')} {panel_params['elevation_deg']:g}°",
                    title))
            ax.set_title(title, color=self._current_plot_text())

    # Each panel opens at what its own samples support, and Fit returns to that
    # view. Panels that differ by a pixel or so share the widest limits.
    own_limits = np.array([shown_extent(br) for br in band_results], dtype=float).reshape(n_bands, 2, 2)
    widest = np.array([[overall_x_min, overall_x_max], [overall_y_min, overall_y_max]])
    alike = np.all(np.abs(own_limits - widest) <= 0.02 * np.ptp(widest, axis=1)[:, None], axis=(0, 2))
    own_limits[:, alike] = widest[alike]
    for ax, limits in zip(active_axes, own_limits):
        ax._grim_data_limits = tuple(map(float, limits.ravel()))
        ax.margins(0.0)
        space_ticks(ax)

    elev_value = float(params["elevation_deg"])
    elev_name = common.angular_axis_name(dataset, "elevation")
    pol_value = dataset.polarizations[params["pol_idx"]]
    resolved = {br.get('resolved_reconstruction', params.get('recon')) for br in band_results}
    if len(resolved) > 1:
        recon_label = " | Method selected per aperture"
    elif 'backprojection' in resolved:
        recon_label = (" | Backprojection" if any(br.get("composite") for br in band_results)
                       else " | Coherent backprojection")
    elif 'accurate' in resolved:
        recon_label = " | Cartesian PFA"
    else:
        recon_label = " | Fast PFA"
    composite_subs = max((br.get("composite", 0) for br in band_results), default=0)
    if composite_subs:
        if all(br.get("composite") for br in band_results):
            recon_label += f" | Wide-Aperture Composite ({composite_subs} looks)"
        else:
            recon_label += " | Coherent + Wide-Aperture Composite"
    image_name = "Composite" if params.get("plot_mode") == "isar_composite" else "ISAR"
    fig_title = (
        f"{image_name} | {elev_name} {elev_value:g} deg | Pol {pol_value}{recon_label}"
    )
    if multi_selection:
        fig_title = f"{image_name} | {n_bands} panels{recon_label}"
    if n_bands > 1 or multi_selection:
        self.plot_figure.suptitle(fig_title, color=self._current_plot_text())
    else:
        active_axes[0].set_title(fig_title, color=self._current_plot_text())

    for ax, br in zip(active_axes, band_results):
        x_label, y_label = image_axis_labels(
            br, unit_name, br.get("_panel_params", params)["elevation_deg"], explicit_frame=n_bands > 1
        )
        ax.set_xlabel(x_label)
        ax.set_ylabel(y_label)

    if self.chk_colorbar.isChecked() and last_mesh is not None:
        if shared_scale:
            self.plot_colorbars = [
                self.plot_figure.colorbar(last_mesh, ax=active_axes, **colorbar_gap(active_axes))
            ]
        else:
            self.plot_colorbars = [
                self.plot_figure.colorbar(mesh, ax=ax)
                for ax, mesh in zip(active_axes, self._isar_meshes)
            ]
        for colorbar in self.plot_colorbars:
            self._apply_colorbar_ticks(colorbar)
            if self._plot_scale_is_linear():
                colorbar.set_label(
                    "Image Intensity (linear)", color=self._current_plot_text()
                )
            else:
                colorbar.set_label(
                    "Image Intensity (dB)", color=self._current_plot_text()
                )
            colorbar.ax.tick_params(colors=self._current_plot_text())
            for label in colorbar.ax.get_yticklabels():
                label.set_color(self._current_plot_text())

    self.spin_plot_xmin.blockSignals(True)
    self.spin_plot_xmax.blockSignals(True)
    self.spin_plot_ymin.blockSignals(True)
    self.spin_plot_ymax.blockSignals(True)
    self.spin_plot_xmin.setValue(overall_x_min)
    self.spin_plot_xmax.setValue(overall_x_max)
    self.spin_plot_ymin.setValue(overall_y_min)
    self.spin_plot_ymax.setValue(overall_y_max)
    self.spin_plot_xmin.blockSignals(False)
    self.spin_plot_xmax.blockSignals(False)
    self.spin_plot_ymin.blockSignals(False)
    self.spin_plot_ymax.blockSignals(False)

    # Auto-fit the color spinboxes on the first render of a dataset/plot/scale
    # combination, unless they hold limits that the user set. Re-running this
    # on every render — which the per-keystroke `valueChanged` signal triggers
    # — would clobber the user's typing whenever zmin transiently exceeds zmax
    # mid-keystroke.
    state_key = (tuple(weakref.ref(r["dataset"]) for r in params.get("panel_requests", [params])),
                 params.get("plot_mode"), self._plot_scale_is_linear())
    last_state = getattr(self, "_isar_last_autofit_state", None)
    autofit_limits = None
    if state_key != last_state:
        img_min, img_max = common.finite_data_limits(br['isar_display'] for br in band_results) or (np.nan, np.nan)
        if np.isfinite(img_min) and np.isfinite(img_max) and img_max > img_min:
            cur_zmin = self.spin_plot_zmin.value()
            cur_zmax = self.spin_plot_zmax.value()
            clamp_active = cur_zmin < cur_zmax
            clamp_dead = clamp_active and (cur_zmax < img_min or cur_zmin > img_max)
            own_fit = (cur_zmin, cur_zmax) == getattr(self, "_isar_last_autofit_limits", None)
            if not clamp_active or clamp_dead or own_fit:
                display_floor = img_max - 60.0 if not self._plot_scale_is_linear() else img_min
                _set_color_boxes(self, display_floor, img_max)
                autofit_limits = (display_floor, img_max)
                # As the spinboxes round them.
                self._isar_last_autofit_limits = (self.spin_plot_zmin.value(), self.spin_plot_zmax.value())
        self._isar_last_autofit_state = state_key

    # Signals are blocked to avoid recursive rendering, so apply a new first-
    # render auto-fit directly. This keeps the visible canvas, controls, export,
    # and frozen headless recipe on the same global normalization.
    if autofit_limits is not None:
        for mesh in self._isar_meshes:
            mesh.set_clim(*autofit_limits)
        for colorbar in self.plot_colorbars or []:
            self._apply_colorbar_ticks(colorbar)

    self._apply_plot_limits()

    # The cut preview inherits the final visible normalization and palette.
    for mesh in self._isar_meshes:
        source = mesh._grim_mask_source
        display = dict(linear=self._plot_scale_is_linear(), cmap=mesh.get_cmap().name,
                       limits=list(mesh.get_clim()))
        if isinstance(source, MaskImageRequest):
            source.display = display
        else:
            source.metadata['display'] = display

    # Surface any resampling that happened so the user knows their input
    # wasn't on a uniform grid. The number is the relative spread of native
    # spacings ((max-min)/median); anything > ~0.001 was actually resampled.
    az_max = max(br.get("az_nonuniformity", 0.0) for br in band_results)
    fr_max = max(br.get("freq_nonuniformity", 0.0) for br in band_results)
    if len(resolved) > 1:
        mode_label = 'Method selected per aperture'
    elif 'backprojection' in resolved:
        mode_label = "Backprojection" if composite_subs else "Coherent backprojection"
    elif 'accurate' in resolved:
        mode_label = "Cartesian PFA"
    else:
        mode_label = "Fast PFA"
    parts = [f"{image_name} image updated in {elapsed:.2f}s ({mode_label})"]
    if n_bands > 1:
        parts.append(f" ({n_bands} bands)")
    notes = ([] if any(br.get('display_decimated', False) for br in band_results)
             else ["adaptive preview; full computed grid for inspection and export"])
    peak_metrics = [br.get('psf', {}).get('sampled_peak') for br in band_results]
    peak_metrics = [metric for metric in peak_metrics if metric]
    if peak_metrics:
        notes.append(f"FFT padding ≥4×; weighted-support half-pixel peak loss "
                     f"≤{max(m['half_pixel_peak_loss_db'] for m in peak_metrics):.3f} dB")
    if any(br.get("time_convention_conjugated") for br in band_results):
        notes.append("negative-time samples normalized automatically; source unchanged")
    contract_assumptions = tuple(params.get("isar_contract_assumptions", ()))
    if contract_assumptions:
        notes.append(
            "missing or ambiguous ISAR conventions assumed: "
            + ", ".join(str(value) for value in contract_assumptions)
        )
    if composite_subs:
        notes.append(
            f"composited {composite_subs} looks, each ≤{computation._COMPOSITE_SUB_DEG:g}° "
            "into the 0°-azimuth body frame"
        )
    if composite_subs and az_target_deg is not None:
        notes.append("az interp grid ignored (composite mode)")
    elif az_target_deg is not None and "backprojection" not in resolved:
        notes.append(
            f"az interp {az_target_deg[0]:g}→{az_target_deg[-1]:g}° step "
            f"{float(np.mean(np.diff(az_target_deg))):g}° ({az_target_deg.size} samples)"
        )
    elif az_max >= 1e-3:
        notes.append(f"resampled azimuth (Δ-spread {az_max*100:.1f}%)")
    if fr_max >= 1e-3:
        notes.append(f"resampled frequency (Δ-spread {fr_max*100:.1f}%)")
    az_gap_count = max((br.get("az_gap_count", 0) for br in band_results), default=0)
    fr_gap_count = max((br.get("freq_gap_count", 0) for br in band_results), default=0)
    if az_gap_count:
        az_gap_fraction = max(
            br.get("az_gap_fraction", 0.0) for br in band_results
        )
        largest_az_gap = max(br.get("az_largest_gap", 0.0) for br in band_results)
        notes.append(
            f"{az_gap_count} missing azimuth sector(s) zero-weighted, not "
            f"interpolated (largest {largest_az_gap:g}°, "
            f"{az_gap_fraction*100:.1f}% of uniform grid)"
        )
    if fr_gap_count:
        fr_gap_fraction = max(
            br.get("freq_gap_fraction", 0.0) for br in band_results
        )
        largest_fr_gap = max(br.get("freq_largest_gap", 0.0) for br in band_results)
        notes.append(
            f"{fr_gap_count} missing frequency band(s) zero-weighted, not "
            f"interpolated (largest {largest_fr_gap/1.0e9:g} GHz, "
            f"{fr_gap_fraction*100:.1f}% of uniform grid)"
        )
    coverage = min(br.get("phase_coverage", 1.0) for br in band_results)
    if coverage < 0.9995:
        notes.append(f"weighted phase coverage {coverage*100:.1f}%")
    if any(br.get("preprocess_cache_hit", False) for br in band_results):
        notes.append("reused gridded phase history")
    if any(br.get("display_decimated", False) for br in band_results):
        notes.append(
            "peak-preserving display decimation applied; narrow the aperture/band "
            "for full display resolution"
        )
    samplings = [br["sampling"] for br in band_results if br.get("sampling")]
    if samplings:
        values = {key: _panel_values([sampling[key] for sampling in samplings]) for key in (
            "cross_resolution", "range_resolution", "cross_half_extent", "range_half_extent")}
        notes.append(
            f"nominal resolution Δx≈{values['cross_resolution']} {unit_name}, "
            f"Δr≈{values['range_resolution']} {unit_name}; "
            f"unambiguous |x|≤{values['cross_half_extent']}, "
            f"|r|≤{values['range_half_extent']} {unit_name}"
            + (" (in panel order)" if any("/" in value for value in values.values()) else "")
            + (", except in the blank corners" if not params.get("scene_half_extent_m")
               and any("supported_area" in br for br in band_results) else "")
        )
    # Keep these at the front of the status so they are visible on small windows.
    advisories = reconstruction_advisories(band_results, unit_name, params["unit_scale"])
    if hasattr(self.status, 'setToolTip'):
        self.status.setToolTip("\n".join(advisories))
    if advisories:
        parts.insert(0, "Accuracy notes: " + " | ".join(advisories) + " — ")
    if params.get("skipped_datasets"):
        notes.append("skipped incompatible selections: " + ", ".join(params["skipped_datasets"]))
    if notes:
        parts.append(" — " + ", ".join(notes))
    self._show_plot_status("".join(parts), drawn=True)
