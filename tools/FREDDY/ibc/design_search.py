"""Qt-free inverse-stack and bounded material-recipe search services.

Requests capture inputs before dispatch. Search execution never reads widgets;
the caller supplies cancellation, progress, and optional evaluation adapters.
"""
from __future__ import annotations

from .mix_analysis import build_mix_display, check_aligned_angles, evaluate_mix_performance
from .particle_shape import BRUGGEMAN_ALIGNED, component_shape
from dataclasses import dataclass
import numpy as np
import math
import heapq
import itertools
import random
from collections import deque
import time
from pathlib import Path
from .compute import (
    INCH_TO_M,
    InverseCandidate,
    LayerConfig,
    LoadedLayer,
    MIX_RULE_BRUGGEMAN,
    MaterialTable,
    MixCandidate,
    MixComponent,
    UncertaintyConfig,
    blend_density_gcc,
    build_uncertainty_scales,
    combine_mix,
    compute_metal_loss_db_many,
    interp_components_on_grid,
    is_nominal_scale,
    parts_to_fractions,
    prepare_layer_properties_many,
    prepare_layer_wave_terms_many,
    project_bounded_fractions,
    property_match_error,
    recipe_percents,
    validate_sweep_coverage,
    weight_fractions_from_volume,
)
from .io import read_material_table, constant_material_from_layer
from .ui_options import inverse_requirement_target, inverse_polarizations, MANUFACTURING_OBJECTIVES, INVERSE_SCORE_YIELD
from .robust_config import validate_robust_setup
from .tolerance_config import StopToleranceAnalysis
from .inverse_workflow import StopInverseSearch, search_identity
from .requirements import requirement_gap
from .worst_case import LayerBox, Scattering, SharedBox, highest, highest_of_grid
from .inverse_grid import DesignGrid
from .sweep_admission import validate_inverse_grid, validate_mix_grid


# Best designs of the grid whose tolerances are searched before the final ranking.
SEARCHED_DESIGNS = 200


@dataclass(frozen=True)
class InverseSearchRequest:
    """Captured inputs for a background search, independent of widgets."""
    layer_snapshot: list[LayerConfig]
    target_freqs: list[float]
    target_angles: list[float]
    wave_pol: str
    uncertainty_cfg: UncertaintyConfig
    score_mode: str
    checkpoint: dict | None
    grid: DesignGrid
    top_n: int
    target_freq_desc: str
    a_start: float
    a_stop: float
    requirement_db: float = -10.
    robust_setup: dict | None = None


def run_inverse_search(request: InverseSearchRequest, *, stop_requested, progress,
                       read_table=read_material_table,
                       checkpoint_callback=None, checkpoint_interval=30.0):
    """Evaluate captured inputs; callbacks carry cancellation/progress or pure calculations."""
    completed = {}
    layer_snapshot = request.layer_snapshot
    target_freqs = request.target_freqs
    target_angles = request.target_angles
    wave_pol = request.wave_pol
    uncertainty_cfg = request.uncertainty_cfg
    score_mode = request.score_mode
    requirement_db = inverse_requirement_target(score_mode, request.requirement_db)
    checkpoint = request.checkpoint
    grid = request.grid
    top_n = request.top_n
    target_freq_desc = request.target_freq_desc
    a_start = request.a_start
    a_stop = request.a_stop

    pols = inverse_polarizations(wave_pol)
    manufacturing = score_mode in MANUFACTURING_OBJECTIVES
    if manufacturing:
        from .robust_design import manufacturing_scenarios, manufacturing_case_count, score_manufacturing, manufacturing_response
    robust_setup = validate_robust_setup(request.robust_setup)
    if manufacturing and uncertainty_cfg.enabled:
        raise ValueError('Disable shared uncertainty for a per-layer objective. Use Edit per-layer tolerance bounds.')
    case_count = (manufacturing_case_count(layer_snapshot, robust_setup, score_mode) if manufacturing
                  else len(build_uncertainty_scales(uncertainty_cfg)))
    validate_inverse_grid(len(target_freqs), len(target_angles),
                          layer_count=len(layer_snapshot),
                          case_count=case_count*len(pols),
                          design_count=grid.total, top_n=top_n)
    from array import array
    import heapq
    identity = search_identity(layer_snapshot, target_freqs, target_angles, wave_pol,
                               uncertainty_cfg, score_mode, requirement_db, robust_setup)
    if checkpoint and checkpoint['identity'] != identity:
        raise ValueError("Inputs or material files changed. Start a new analysis instead of resuming.")
    def check_stop():
        if stop_requested():
            raise StopInverseSearch()
    scales = build_uncertainty_scales(uncertainty_cfg)
    params, scenarios = manufacturing_scenarios(layer_snapshot, robust_setup, score_mode) if manufacturing else (None, None)
    table_cache: dict[str, MaterialTable] = {}

    def get_table(path_str: str) -> MaterialTable:
        key = str(Path(path_str))
        if key not in table_cache:
            table_cache[key] = read_table(Path(key))
        return table_cache[key]

    def prepare_material_combo(
        chosen_files: list[str],
    ) -> tuple[bool, list[MaterialTable | None], list[MaterialTable | None]]:
        tables_0_local: list[MaterialTable | None] = []
        tables_90_local: list[MaterialTable | None] = []
        for i, layer in enumerate(layer_snapshot, start=1):
            if layer.is_sheet:
                tables_0_local.append(None)
                tables_90_local.append(None)
                continue
            table_0 = constant_material_from_layer(layer) if layer.is_constant else get_table(chosen_files[i - 1])
            try:
                validate_sweep_coverage(
                    target_freqs, table_0, f"inverse layer {i} 0deg/isotropic"
                )
            except Exception as exc:
                raise ValueError(f"Layer {i}: {exc}") from exc
            table_90: MaterialTable | None = None
            if layer.anisotropic:
                table_90 = get_table(layer.file_90deg)
                try:
                    validate_sweep_coverage(
                        target_freqs, table_90, f"inverse layer {i} 90deg"
                    )
                except Exception as exc:
                    raise ValueError(f"Layer {i}, 90 deg: {exc}") from exc
            tables_0_local.append(table_0)
            tables_90_local.append(table_90)
        return True, tables_0_local, tables_90_local

    # Validated material tables are reused for every
    # candidate. Each candidate is fully described by its per-layer
    # thicknesses (bulk) and resistances (sheets).
    def build_loaded_layers(
        thicknesses: list[float], resistances: list[float]
    ) -> list[LoadedLayer]:
        out: list[LoadedLayer] = []
        for i, layer in enumerate(layer_snapshot):
            if layer.is_sheet:
                out.append(
                    LoadedLayer(
                        thickness_m=0.0,
                        anisotropic=False,
                        polarization_deg=0.0,
                        table_0deg=None,
                        table_90deg=None,
                        is_sheet=True,
                        sheet_resistance=resistances[i],
                    )
                )
            else:
                out.append(
                    LoadedLayer(
                        thickness_m=thicknesses[i] * INCH_TO_M,
                        anisotropic=layer.anisotropic,
                        polarization_deg=layer.polarization_deg,
                        table_0deg=tables_0[i],
                        table_90deg=tables_90[i],
                    )
                )
        return out


    chosen_files = ['' if layer.is_sheet or layer.is_constant else layer.file_0deg for layer in layer_snapshot]
    _coverage_ok, tables_0, tables_90 = prepare_material_combo(chosen_files)
    base_thick, base_rs = grid.design(0)
    prepared_inverse_wave_terms = {}
    if not manufacturing:
        reference_layers = build_loaded_layers(base_thick, base_rs)
        prepared_properties = prepare_layer_properties_many(
            target_freqs, reference_layers
        )
        for pol in pols:
            for _t_scale, e_scale, m_scale in scales:
                for angle_deg in target_angles:
                    key = (pol, angle_deg, e_scale, m_scale) if len(pols)>1 else (angle_deg, e_scale, m_scale)
                    if key not in prepared_inverse_wave_terms:
                        prepared_inverse_wave_terms[key] = (
                            prepare_layer_wave_terms_many(
                                target_freqs,
                                angle_deg,
                                reference_layers,
                                pol,
                                eps_scale=e_scale,
                                mu_scale=m_scale,
                                prepared_properties=prepared_properties,
                            )
                        )


    # Store five scores per completed design, rather than millions of
    # proposal objects or full response grids. The grid index recovers
    # the exact design and permits resumption without repeating scores.
    score_rows = checkpoint['score_rows'] if checkpoint else array('d')
    next_index = checkpoint['next_index'] if checkpoint else 0
    if checkpoint and (checkpoint.get('total') != grid.total or
                       type(next_index) is not int or not 0 <= next_index <= grid.total or
                       len(score_rows) != 5 * next_index):
        raise ValueError('Checkpoint does not match the design grid.')
    last_checkpoint = -math.inf

    def publish_checkpoint(*, force=False, plots_complete=False):
        nonlocal last_checkpoint
        if checkpoint_callback is None:
            return
        now = time.monotonic()
        if not force and now - last_checkpoint < checkpoint_interval:
            return
        if search_identity(layer_snapshot, target_freqs, target_angles, wave_pol,
                           uncertainty_cfg, score_mode, requirement_db, robust_setup) != identity:
            raise ValueError('Material files changed during the analysis. Run again with stable inputs.')
        checkpoint_callback(dict(identity=identity, score_rows=score_rows,
                                 next_index=next_index, total=grid.total,
                                 plots_complete=plots_complete))
        last_checkpoint = now

    if not manufacturing:
        from .inverse_kernel import InverseGridKernel
        kernel = InverseGridKernel(
            grid, target_freqs, target_angles, pols, scales,
            lambda pol, angle, e_scale, m_scale: prepared_inverse_wave_terms[
                (pol, angle, e_scale, m_scale) if len(pols)>1 else (angle, e_scale, m_scale)])

    publish_checkpoint(force=True)
    try:
        while next_index < grid.total:
            check_stop()
            if not manufacturing:
                rows = kernel.score(next_index, score_mode, requirement_db, stop_requested)
                if not np.all(np.isfinite(rows)):
                    raise ValueError(f'Combination {next_index + 1}: incomplete or nonfinite scores.')
                score_rows.frombytes(rows.tobytes())
                next_index += len(rows)
                progress(next_index, grid.total, 'Analyzing')
                publish_checkpoint()
                continue
            thicknesses, resistances = grid.design(next_index)
            scores = score_manufacturing(build_loaded_layers(thicknesses, resistances), target_freqs,
                target_angles, wave_pol, params, scenarios, score_mode, requirement_db, stop_requested)
            if len(scores) != 5 or not all(math.isfinite(v) for v in scores):
                raise ValueError(f'Combination {next_index + 1}: incomplete or nonfinite scores.')
            score_rows.extend(scores)
            next_index += 1
            progress(next_index, grid.total, 'Analyzing')
            publish_checkpoint()
    except (StopInverseSearch, StopToleranceAnalysis):
        pass
    completed.update(identity=identity, score_rows=score_rows, next_index=next_index,
                     total=grid.total, plots_complete=False)
    publish_checkpoint(force=True)

    # The grid is ranked by the fixed tolerance cases. The most promising designs
    # are then searched for the highest reflection anywhere in the tolerances.
    has_tolerances = score_mode != INVERSE_SCORE_YIELD if manufacturing else len(scales) > 1
    worst_point = requirement_db is not None and score_mode != INVERSE_SCORE_YIELD

    def tolerance_box(layers):
        if manufacturing:
            return LayerBox(manufacturing_response(
                layers, target_freqs, target_angles, wave_pol, params, stop_requested), scenarios)
        return SharedBox(target_freqs, layers, uncertainty_cfg, prepared_properties)

    def scattering(index):
        box = tolerance_box(build_loaded_layers(*grid.design(index)))
        return box.starts, [Scattering(target_freqs, target_angles, pol, box) for pol in pols]

    def highest_peak(index):
        starts, responses = scattering(index)
        return max(highest_of_grid(response, starts, check_stop)[0] for response in responses)

    def highest_map(index):
        """The highest reflection by frequency and angle, every point searched."""
        starts, responses = scattering(index)
        points = range(len(target_angles) * len(target_freqs))
        return np.max([highest(response, points, starts, check_stop)[0] for response in responses],
                      axis=0).reshape(len(target_angles), -1).T

    def ranked(count):
        return heapq.nsmallest(count, range(next_index), key=lambda i: (score_rows[5*i], i))

    top, gaps, maps, limited = ranked(top_n), {}, {}, False
    if has_tolerances and worst_point:
        # A search never lowers a gap. The design in front is therefore the best
        # of all once it stays there: first its peaks are searched, then every point.
        promising = ranked(max(SEARCHED_DESIGNS, top_n))
        queue = [(score_rows[5*i], i) for i in promising]  # sorted, so already a heap
        settled = []
        try:
            while queue and len(settled) < top_n:
                gap, index = heapq.heappop(queue)
                if index in maps:
                    settled.append(index)
                    continue
                progress(len(gaps), len(promising), 'Searching the tolerances')
                if index in gaps:
                    maps[index] = highest_map(index)
                    value = maps[index].max()
                else:
                    value = highest_peak(index)
                gaps[index] = max(gap, requirement_gap(requirement_db, value))
                heapq.heappush(queue, (gaps[index], index))
            top = settled
            limited = len(promising) < next_index and gaps[top[-1]] > score_rows[5*promising[-1]]
        except (StopInverseSearch, StopToleranceAnalysis):
            gaps, maps = {}, {}
    top_candidates = []
    for index in top:
        thicknesses, resistances = grid.design(index)
        candidate = InverseCandidate(*score_rows[5*index:5*index+5], thicknesses, chosen_files[:], resistances)
        candidate.score_db = max(candidate.score_db, gaps.get(index, -math.inf))
        top_candidates.append(candidate)

    progress(next_index, grid.total, 'Preparing comparison plots')
    inverse_samples: list[list[list[float]]] = []
    worst_reflection = []  # the searched highest value of each candidate by frequency and angle
    try:
        for index, cand in zip(top, top_candidates):
            cand_layers = build_loaded_layers(cand.thickness_in, cand.sheet_resistance_ohm)
            if has_tolerances:
                worst_reflection.append(maps[index] if index in maps else highest_map(index))
            freq_samples = [[] for _ in target_freqs]
            if manufacturing:
                engine = manufacturing_response(cand_layers, target_freqs, target_angles, wave_pol, params, stop_requested)
                import numpy as npx
                plot_cases = npx.vstack((npx.zeros((1, len(params))), scenarios)) if score_mode == INVERSE_SCORE_YIELD else scenarios
                for case in plot_cases:
                    values = engine.response(case).max(axis=0)
                    for fi in range(len(target_freqs)):
                        freq_samples[fi].extend(values[:, fi].tolist())
            else:
                for t_scale, e_scale, m_scale in scales:
                    for angle_deg in target_angles:
                        check_stop()
                        pol_values = []
                        for pol in pols:
                            loss = compute_metal_loss_db_many(target_freqs, angle_deg, cand_layers, pol,
                                thickness_scale=t_scale, eps_scale=e_scale, mu_scale=m_scale,
                                prepared_wave_terms=prepared_inverse_wave_terms.get(
                                    (pol, angle_deg, e_scale, m_scale) if len(pols)>1 else (angle_deg, e_scale, m_scale)))
                            pol_values.append(loss)
                        for fi in range(len(target_freqs)):
                            freq_samples[fi].append(max(v[fi] for v in pol_values))
            inverse_samples.append(freq_samples)

    except (StopInverseSearch, StopToleranceAnalysis):
        inverse_samples, worst_reflection = [], []
    completed['plots_complete'] = len(inverse_samples) == len(top_candidates)
    completed['worst_reflection'] = worst_reflection
    if search_identity(layer_snapshot, target_freqs, target_angles, wave_pol,
                       uncertainty_cfg, score_mode, requirement_db, robust_setup) != identity:
        raise ValueError("Material files changed during the analysis. Run again with stable inputs.")
    complete = next_index == grid.total
    publish_checkpoint(force=True, plots_complete=completed['plots_complete'])
    status = ('All combinations analyzed' if complete else
              'Stopped; analysis is incomplete. Resume to analyze the remaining combinations')
    if not completed['plots_complete']:
        status += ('. Tolerance search and comparison plots unfinished; Resume completes them' if has_tolerances
                   else '. Comparison plots unfinished; Resume completes them')
    score_label = 'Best modeled failure fraction' if score_mode == INVERSE_SCORE_YIELD else 'Best gap' if requirement_db is not None else 'Best score'
    score_unit = '%' if score_mode == INVERSE_SCORE_YIELD else 'dB'
    best_text = (f'{score_label}: {top_candidates[0].score_db:.3f} {score_unit}' if top_candidates
                 else 'No combination was fully evaluated.')
    if requirement_db is not None and score_mode != INVERSE_SCORE_YIELD:
        passing = sum(score_rows[5*i] <= 0 for i in range(next_index))
        best_text += (f'\nRequirement: PEC reflection ≤ {requirement_db:g} dB at every analyzed frequency/angle/tolerance case.'
                      f'\nPassing designs{" at the fixed tolerance cases" * has_tolerances}: {passing:,} / {next_index:,} completed. '
                      'Gap = worst reflection − target; ≤ 0 passes.')
        if gaps:
            best_text += (f'\nTolerance search: {len(gaps):,} most promising designs searched for their highest reflection '
                          'inside the tolerances. The gaps of the listed candidates include it.'
                          + ' The limit was reached: a design that was not searched may rank higher.' * limited)
    msg = (f'{status}.\n'
           f'Evaluated: {next_index:,} of {grid.total:,} combinations\n'
           f'Objective: {score_mode}\n'
           f'Region: {target_freq_desc}, {a_start:g}-{a_stop:g} deg, pol={wave_pol.upper()}\n'
           f'Tolerance/nominal cases per combination: {case_count}\n'
           f'Allowed values: {grid.description()}\n'
           'Values advance from each minimum by its step; an off-step maximum is excluded.\n'
           f'{best_text}\n'
           f'Retained {len(top_candidates)} best candidates for comparison. '
           'Keep best does not limit the combinations analyzed.')
    completed['case_count'] = case_count
    completed['nominal_case_index'] = 0 if manufacturing else scales.index((1., 1., 1.))
    if manufacturing:
        msg += ('\nPer-layer rectangular support samples; group/distribution restrictions do not constrain worst-case probes.'
                if score_mode != INVERSE_SCORE_YIELD else
                '\nModeled failure percentage uses shared statistical trials across designs. Nominal is plotted separately and excluded from the percentage. Zero sampled failures is not guaranteed acceptance.')
        msg += '\nUse Verify candidates for fresh trials and grid/tolerance refinement.'
    return (top_candidates, msg, [float(v) for v in target_freqs], inverse_samples), completed


@dataclass(frozen=True)
class MixSearchRequest:
    """Captured inputs for a background search, independent of widgets."""
    uncertainty_cfg: UncertaintyConfig
    comp_snapshot: list[dict]
    target_freqs: list[float]
    rule_norm: str
    property_mode: bool
    performance_mode: bool
    target: dict | None
    thickness_in: float
    performance_config: dict | None
    score_mode: str
    search_seed: int | None
    lower: list[float]
    upper: list[float]
    max_evals: int
    top_n: int
    refine: bool


MIX_REFINE_MAX_EVALS = 300
MAX_MIX_RETAINED = 100
REFINE_POOL = 10  # recipes to choose from, for each one that is refined
START_DISTANCE = 0.7  # smallest difference between the logarithms of a share
SMALL_SHARE_DECADES = 4  # range of the parts in every fourth draw


class StopMixSearch(RuntimeError):
    """A requested stop, distinct from an invalid material or calculation error."""


def draw_recipe(rng, lower, upper):
    """Random amounts inside their limits, which add to one."""
    amounts = [0.] * len(lower)
    order = list(range(len(lower)))
    rng.shuffle(order)
    rest, low, high = 1., sum(lower), sum(upper)
    for i in order:  # the materials still to come can take from low to high
        low -= lower[i]
        high -= upper[i]
        amounts[i] = rng.uniform(max(lower[i], rest - high), min(upper[i], rest - low))
        rest -= amounts[i]
    return amounts


def two_part_recipes(lower, upper, count):
    """Recipes over the whole range of two ingredients: half evenly, half closer and closer to both ends."""
    low, high = max(lower[0], 1.0 - upper[1]), min(upper[0], 1.0 - lower[1])
    near = np.geomspace(1e-5, 0.5, count//4 + 1)[:-1]
    for place in np.concatenate([np.linspace(0.0, 1.0, count - 2*near.size), near, 1.0 - near]):
        share = low + (high - low)*float(place)
        yield [share, 1.0 - share]


def spread_starts(candidates, count):
    """The best recipes, passing over those close to a better one.

    A sharp optimum at small shares is easily missed when all refinements
    start in the same broad one.
    """
    chosen, places, rest = [], [], []
    for candidate in candidates:
        place = np.log(np.asarray(candidate["fractions"]) + 1e-5)
        if all(np.max(np.abs(place - other)) > START_DISTANCE for other in places):
            chosen.append(candidate)
            places.append(place)
        else:
            rest.append(candidate)
    return (chosen + rest)[:count]


def shifted_recipe(fractions, index, change):
    """The recipe with the odds of one share changed by the factor exp(change)."""
    shares = np.asarray(fractions) + 1e-7
    odds = shares[index]/(shares.sum() - shares[index])*math.exp(change)
    others = np.arange(shares.size) != index
    shares[others] *= 1/(1 + odds)/shares[others].sum()
    shares[index] = odds/(1 + odds)
    return shares


def run_mix_search(request: MixSearchRequest, *, evaluate_performance=evaluate_mix_performance,
                   build_display=build_mix_display,
                   read_table=read_material_table, optimizer=None,
                   stop_requested=lambda: False, progress=lambda *_args: None):
    """Evaluate captured inputs; callbacks carry cancellation/progress or pure calculations."""
    if request.refine and optimizer is None:
        from scipy import optimize as optimizer
    uncertainty_cfg = request.uncertainty_cfg
    comp_snapshot = request.comp_snapshot
    target_freqs = request.target_freqs
    rule_norm = request.rule_norm
    property_mode = request.property_mode
    performance_mode = request.performance_mode
    target = request.target
    thickness_in = request.thickness_in
    performance_config = request.performance_config
    score_mode = request.score_mode
    search_seed = request.search_seed
    lower = request.lower
    upper = request.upper
    max_evals = request.max_evals
    top_n = request.top_n
    refine = request.refine

    if max_evals < 1 or not 1 <= top_n <= MAX_MIX_RETAINED:
        raise ValueError(f'Recipe samples must be positive; keep between 1 and {MAX_MIX_RETAINED} recipes.')

    validate_mix_grid(len(target_freqs),
                      len(performance_config["angles"]) if performance_config else 1,
                      component_count=len(comp_snapshot), retained_results=top_n)

    def check_stop():
        if stop_requested():
            raise StopMixSearch('Material Mix search stopped. No new result was published.')

    check_stop()

    scales = build_uncertainty_scales(uncertainty_cfg)
    cache: dict[str, MaterialTable] = {}
    comps: list[dict] = []
    for index, component in enumerate(comp_snapshot, start=1):
        check_stop()
        path = component["file"]
        if not path:
            raise ValueError(f"Material {index}: property file is required.")
        key = str(Path(path))
        if key not in cache:
            cache[key] = read_table(Path(key))
        comps.append({**component, "file": key, "table": cache[key]})

    shapes = [component_shape(component) for component in comps]
    check_aligned_angles(rule_norm, shapes, performance_config)
    base_components = [
        MixComponent(table=component["table"], parts=1.0)
        for component in comps
    ]
    eps_cols, mu_cols = interp_components_on_grid(
        base_components, target_freqs
    )
    component_files = [component["file"] for component in comps]
    densities = [component["density"] for component in comps]

    def score_fractions(fractions: list[float]):
        check_stop()
        table = combine_mix(
            target_freqs, eps_cols, mu_cols, fractions, rule_norm, shapes
        )
        corner_values: list[float] = []
        nominal: float | None = None
        for t_scale, eps_scale, mu_scale in scales:
            check_stop()
            if property_mode:
                error = property_match_error(
                    table.eps_r,
                    table.mu_r,
                    target["eps"],
                    target["mu"],
                    target["w_eps"],
                    target["w_mu"],
                    eps_scale,
                    mu_scale,
                )
            else:
                error = evaluate_performance(
                    table,
                    thickness_in,
                    performance_config,
                    thickness_scale=t_scale,
                    eps_scale=eps_scale,
                    mu_scale=mu_scale,
                    check_stop=check_stop,
                )["gap"]
            corner_values.append(error)
            if is_nominal_scale(t_scale, eps_scale, mu_scale):
                nominal = error
        if nominal is None:
            nominal = corner_values[0]
        worst = max(corner_values)
        average = sum(corner_values) / len(corner_values)
        score = worst if "worst" in score_mode.lower() else average
        if not all(math.isfinite(v) for v in (score, nominal, worst, average, min(corner_values))):
            raise ValueError('Material recipe produced a nonfinite score.')
        return score, nominal, worst, average, min(corner_values)

    # A blank seed must still be reproducible: draw one, use it, report it.
    if search_seed is None:
        search_seed = random.SystemRandom().randrange(2**31)
    rng = random.Random(search_seed)
    current_amounts = [component["parts"] for component in comps]
    if sum(current_amounts) > 0:
        seed_values = parts_to_fractions(current_amounts)
    else:
        # An all-zero forward recipe is still meaningful while setting
        # inverse bounds; begin the search at the middle of those bounds.
        seed_values = [0.5 * (lo + hi) for lo, hi in zip(lower, upper)]
    recipe_seed = project_bounded_fractions(seed_values, lower, upper)
    fixed = (sum(hi - lo > 1e-12 for lo, hi in zip(lower, upper)) <= 1
             or abs(sum(lower) - 1.0) <= 1e-12 or abs(sum(upper) - 1.0) <= 1e-12)
    sample_budget = 1 if fixed else max_evals

    def fraction_key(values):
        return tuple(round(value, 10) for value in values)

    if rule_norm == MIX_RULE_BRUGGEMAN and any(shape.in_plane for shape in shapes):
        # Every recipe would fail for this reason, and the search only counts failures.
        raise ValueError(BRUGGEMAN_ALIGNED)

    kept = []

    def random_recipe(attempt):
        kind = attempt % 4
        if kind == 3 and kept:  # close to one of the best so far
            near = rng.choice(heapq.nlargest(top_n, kept))[2]['fractions']
            raw = [(share + 1e-5)*math.exp(rng.gauss(0.0, 0.7)) for share in near]
        elif kind == 2:  # small shares, which long conductive particles need
            raw = [10.0**(-SMALL_SHARE_DECADES*rng.random()) for _ in comps]
        else:
            raw = [-math.log(max(rng.random(), 1e-15)) for _ in comps]
        drawn = parts_to_fractions(raw)
        if attempt % 2 and any(not lo <= v <= hi for v, lo, hi in zip(drawn, lower, upper)):
            # Every other draw outside the limits goes to their edge, where the
            # best recipe often is. In a small range nearly all are outside.
            drawn = draw_recipe(rng, lower, upper)
        return drawn

    def proposals():
        # Bound duplicate bookkeeping and score immediately; a large requested
        # budget must not allocate the entire search before its first result.
        recent = deque([fraction_key(recipe_seed)])
        seen = set(recent)
        yield recipe_seed
        generated, attempts, duplicates = 1, 0, 0
        planned = two_part_recipes(lower, upper, sample_budget - 1) if len(comps) == 2 else iter(())
        while generated < sample_budget and attempts < sample_budget * 30:
            check_stop()
            attempts += 1
            proposal = project_bounded_fractions(next(planned, None) or random_recipe(attempts), lower, upper)
            key = fraction_key(proposal)
            if key in seen:
                duplicates += 1
                if duplicates >= max(100, 50 * len(comps)):
                    break
                continue
            duplicates = 0
            if len(recent) == 4096:
                seen.remove(recent.popleft())
            seen.add(key)
            recent.append(key)
            generated += 1
            yield proposal

    def scored_recipe(fractions):
        score, nominal, worst, average, best = score_fractions(fractions)
        return dict(score=score, nominal=nominal, worst=worst, avg=average,
                    best=best, fractions=list(fractions))

    pool = top_n * REFINE_POOL if refine and not fixed else top_n
    kept_keys = set()
    invalid_count = 0
    evaluated = 0
    for fractions in proposals():
        check_stop()
        evaluated += 1
        try:
            candidate = scored_recipe(fractions)
        except ValueError:
            invalid_count += 1
            progress(evaluated, sample_budget, 'Sampling')
            continue
        key = fraction_key(fractions)
        entry = (-candidate['score'], -evaluated, candidate)
        if key not in kept_keys:
            if len(kept) < pool:
                heapq.heappush(kept, entry)
                kept_keys.add(key)
            elif entry[:2] > kept[0][:2]:
                removed = heapq.heapreplace(kept, entry)
                kept_keys.remove(fraction_key(removed[2]['fractions']))
                kept_keys.add(key)
        progress(evaluated, sample_budget, 'Sampling')
    check_stop()
    candidates_raw = [entry[2] for entry in sorted(kept, key=lambda item: (-item[0], -item[1]))]
    if not candidates_raw:
        raise ValueError(
            "No physically valid recipe was found for these model "
            "assumptions and volume bounds."
        )

    refine_evals = 0
    if refine and not fixed:
        candidates_raw = spread_starts(candidates_raw, top_n)

        class RefinementBudgetReached(Exception):
            pass

        refined: list[dict] = []
        bounds = list(zip(lower, upper))
        constraint = {
            "type": "eq",
            "fun": lambda x: float(np.sum(x) - 1.0),
        }
        for candidate in candidates_raw:
            check_stop()
            best_refined = candidate
            local_evals = 0

            def objective(x: "np.ndarray") -> float:
                nonlocal refine_evals, local_evals, best_refined
                check_stop()
                if local_evals >= MIX_REFINE_MAX_EVALS:
                    raise RefinementBudgetReached()
                local_evals += 1
                refine_evals += 1
                progress(refine_evals, len(candidates_raw) * MIX_REFINE_MAX_EVALS, 'Refining')
                try:
                    fractions = project_bounded_fractions(
                        [float(value) for value in x], lower, upper
                    )
                    result = scored_recipe(fractions)
                    if result['score'] < best_refined['score']:
                        best_refined = result
                    return result['score']
                except ValueError:
                    return 1e12

            try:
                optimizer.minimize(
                    objective, np.asarray(candidate["fractions"], dtype=float),
                    method="SLSQP", bounds=bounds, constraints=(constraint,),
                    options={"ftol": 1e-9, "maxiter": 300, "disp": False},
                )
            except (RefinementBudgetReached, ValueError):
                pass
            # Gradients stop where the worst frequency changes: go on without them.
            step = 0.3
            try:
                while step > 1e-4:
                    before = best_refined['score']
                    for i, change in itertools.product(range(len(comps)), (step, -step)):
                        objective(shifted_recipe(best_refined['fractions'], i, change))
                    if best_refined['score'] > before - 1e-4:
                        step /= 3
            except RefinementBudgetReached:
                pass
            refined.append(best_refined)
        candidates_raw = sorted(refined, key=lambda candidate: candidate["score"])

    # Refinement often takes several samples to one recipe: keep the best of each.
    distinct = {}
    for candidate in candidates_raw:
        distinct.setdefault(tuple(recipe_percents(candidate["fractions"])), candidate)
    candidates_raw = list(distinct.values())

    # The recipes are ranked by the fixed tolerance cases. Those listed are then
    # searched for their worst performance anywhere in the tolerances.
    if performance_mode and len(scales) > 1:
        metric, angles, pol = (performance_config[key] for key in ("metric_key", "angles", "wave_pol"))
        for candidate in candidates_raw:
            check_stop()
            table = combine_mix(target_freqs, eps_cols, mu_cols, candidate["fractions"], rule_norm, shapes)
            box = SharedBox(target_freqs, [LoadedLayer(thickness_in * INCH_TO_M, False, 0.0, table, None)], uncertainty_cfg)
            _value, _point, position = highest_of_grid(
                Scattering(target_freqs, angles, pol, box, metric), box.starts, check_stop)
            t_scale, eps_scale, mu_scale = box.scales(position)
            gap = evaluate_performance(table, thickness_in, performance_config, thickness_scale=t_scale,
                                       eps_scale=eps_scale, mu_scale=mu_scale, check_stop=check_stop)["gap"]
            candidate["worst"] = max(candidate["worst"], gap)
            if "worst" in score_mode.lower():
                candidate["score"] = candidate["worst"]
        candidates_raw.sort(key=lambda candidate: candidate["score"])

    candidates: list[MixCandidate] = []
    plot_data: list[dict] = []
    for candidate in candidates_raw:
        check_stop()
        fractions = candidate["fractions"]
        candidates.append(
            MixCandidate(
                score_db=candidate["score"],
                nominal_mean_db=candidate["nominal"],
                worst_mean_db=candidate["worst"],
                avg_mean_db=candidate["avg"],
                best_mean_db=candidate["best"],
                fractions=list(fractions),
                thickness_in=thickness_in,
                component_files=list(component_files),
                rule=rule_norm,
                objective_kind="property" if property_mode else "performance",
                score_unit="%" if property_mode else performance_config["unit"],
                weight_fractions=weight_fractions_from_volume(
                    fractions, densities
                ),
                density_gcc=blend_density_gcc(fractions, densities),
            )
        )
        display_components = [
            MixComponent(table=comps[i]["table"], parts=fractions[i], shape=shapes[i])
            for i in range(len(comps))
        ]
        plot_data.append(
            build_display(
                display_components,
                rule_norm,
                thickness_in,
                target_freqs,
                target=target if property_mode else None,
                performance=performance_config if performance_mode else None,
                densities=densities,
                component_names=[Path(path).name for path in component_files],
                check_stop=check_stop,
            )
        )

    message = (f"Material Mix: {evaluated:,} recipes evaluated, {invalid_count:,} invalid, "
               f"{refine_evals:,} refinement steps, seed {search_seed}")
    return candidates, plot_data, message
