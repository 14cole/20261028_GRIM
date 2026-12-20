"""Automatic monostatic API sweeps with one retry boundary per frequency."""
import math
import sys
import time

from numpy.linalg import LinAlgError

from ghost_backend.execution import angle_batch
from ghost_backend.execution.errors import BackendNumericalError, OperatorIntegrityError
from ghost_backend.execution.fresh_sweep import frequency_memory_scope
from ghost_backend.execution.metrics import profiled_solve


class IncompleteSweepError(BackendNumericalError):
    """One or more frequencies exhausted numerical recovery.

    partial_result contains only complete channel pairs, or None. It is
    deliberately marked incomplete and cannot pass the quality gate.
    """
    def __init__(self, failures, partial_result):
        self.failures = failures
        self.partial_result = partial_result
        failed = ', '.join(str(item['frequency_ghz']) for item in failures)
        super().__init__(f'Incomplete sweep. Numerical recovery failed at {failed} GHz. '
                         + failures[0]['message'])

    def __reduce__(self):
        # A caller may run a direct sweep in its own process pool.
        return type(self), (self.failures, self.partial_result), self.__dict__


def _fatal_chain(error):
    """Never turn a failed integrity replay or resource failure into a partial solve."""
    seen = set()
    while error is not None and id(error) not in seen:
        if isinstance(error, (OperatorIntegrityError, MemoryError, OSError, KeyboardInterrupt)):
            return True
        seen.add(id(error))
        error = error.__cause__ or error.__context__
    return False


def _result_estimate(angle_count, plan):
    """Bytes retained per completed pair, before any completed data is available."""
    from ghost_backend.twod.samples import FIELDS, compact_samples_enabled

    # The normal API shares each dictionary between the combined and channel
    # lists. Frequency and labels are shared, as are incident/scattered angles.
    # Compact tables share their float64 buffers with the interleaved view.
    if compact_samples_enabled():
        row = 8 * len(FIELDS)
    else:
        schema = dict.fromkeys((*FIELDS, 'polarization', 'polarization_internal'))
        pointers = sys.getsizeof([None, None]) - sys.getsizeof([])
        row = sys.getsizeof(schema) + (len(FIELDS) - 2) * sys.getsizeof(0.) + pointers
    # Dispersive controls retained about 92 KiB of dense diagnostics,
    # 156 KiB for tiles and typically 201 KiB for hierarchical compression.
    # Allow for the lighter first pair. Live admission uses measured bytes.
    metadata_kib = 96
    if plan['selected'] == 'compressed':
        metadata_kib = 192 if plan['candidates']['compressed'].get('hmatrix') else 160
    return metadata_kib * 1024 + 2 * angle_count * row


def _preflight(arguments, options, budget, checkpoint):
    """Validate every frequency and price the growing result before any solve."""
    from ghost_backend.execution.selection import select_backend

    angle_count = len(arguments['elevations_deg'])
    retained = 0
    for frequency in arguments['frequencies_ghz']:
        checkpoint()
        try:
            # Each plan sees only the results that precede it. Keep the sum,
            # not the plans, so a backend switch never reprices earlier pairs.
            with angle_batch.scope(), frequency_memory_scope(budget, retained):
                plan = select_backend(dict(arguments, frequencies_ghz=[frequency]), options,
                                      checkpoint=checkpoint)
            retained += _result_estimate(angle_count, plan)
        except MemoryError as err:
            raise MemoryError(
                f'Sweep preflight at {frequency:g} GHz with a {budget:.3f} GiB budget '
                f'and {2 * retained / 1024**2:.2f} MiB estimated for prior results '
                f'and merge workspace. Run fewer frequencies or angles. {err}'
            ) from err


@profiled_solve
def solve_frequencies(invoke, arguments, options):
    from ghost_backend.twod.checkpoints import _retained_sweep_bytes
    from ghost_backend.twod.solver import _merge_frequency_results, _solve_memory_limit_gb

    started = time.perf_counter()
    frequencies = arguments['frequencies_ghz']
    if any(not math.isfinite(f) or f <= 0 for f in frequencies):
        raise ValueError('Frequencies must be finite positive GHz values.')
    if len(set(frequencies)) != len(frequencies):
        raise ValueError('Duplicate frequencies are not supported.')
    abort = arguments.get('abort_event')
    progress = arguments.get('progress_callback')
    initial_budget = _solve_memory_limit_gb()
    total = len(frequencies) * 1000
    completed = []
    failures = []
    results = []
    retained = 0
    last = 0

    def checkpoint():
        if abort is not None and abort.is_set():
            raise InterruptedError('Solve canceled by user.')

    def report(done, count, text):
        nonlocal last
        if progress is not None:
            last = max(last, index*1000 + min(1000, int(1000 * done / max(count, 1))))
            try:
                progress(last, total, text)
            except (LinAlgError, BackendNumericalError, MemoryError) as error:
                # A callback exception must not look like a failed factorization.
                raise RuntimeError('Frequency progress callback failed.') from error

    _preflight(arguments, options, initial_budget, checkpoint)
    for index, frequency in enumerate(frequencies):
        checkpoint()
        unit = dict(arguments, frequencies_ghz=[frequency], solver_method='auto',
                    progress_callback=report if progress is not None else None)
        with angle_batch.scope(), frequency_memory_scope(initial_budget, retained):
            try:
                # Re-enter with the normalized profile, still at public depth 1.
                # This includes normal dense and tile replay and live admission.
                result = invoke((), unit)
            except (BackendNumericalError, LinAlgError) as error:
                if _fatal_chain(error):
                    raise
                # Do not retain the traceback and all of its numerical buffers.
                failures.append(dict(frequency_ghz=frequency, error=type(error).__name__,
                                     message=str(error),
                                     diagnostics=getattr(error, 'solver_diagnostics', {})))
            else:
                completed.append(frequency)
                results.append(result)
                if index + 1 < len(frequencies):
                    retained += _retained_sweep_bytes({frequency: result}, standard_bistatic=False)
        checkpoint()
        status = 'complete' if completed and completed[-1] == frequency else 'failed'
        report(1, 1, f'Frequency {frequency:g} GHz {status}.')
    checkpoint()
    if not results:
        raise IncompleteSweepError(failures, None)

    merged = _merge_frequency_results(iter(results), completed)
    meta = merged['metadata']
    selections = [item['metadata']['backend_selection'] for item in results]
    choices = sorted({plan['selected'] for plan in selections})
    meta['backend_selection'] = dict(requested='automatic',
        selected=choices[0] if len(choices) == 1 else 'mixed', choices=choices,
        reason='Each frequency was admitted separately. See frequency_metadata for attempts.')
    methods = {item['metadata'].get('solver_method') for item in results}
    if len(methods) > 1:
        meta['solver_method'] = 'mixed (see frequency metadata)'
    meta['execution_options'] = dict(options)
    meta['execution_options_scope'] = 'request; effective settings are in frequency_metadata'
    meta['execution_wall_seconds'] = time.perf_counter() - started
    meta['frequency_execution'] = dict(mode='sequential', computed_frequencies=len(completed),
        retried_frequencies=[f for f, plan in zip(completed, selections) if plan.get('failed_attempts')])
    checkpoint()
    if failures:
        meta.update(incomplete=True, requested_frequencies_ghz=frequencies, failed_frequencies=failures)
        meta['quality_gate'] = dict(meta.get('quality_gate', {}), passed=False, incomplete=True,
                                    reason='One or more requested frequencies failed.')
        raise IncompleteSweepError(failures, merged)
    return merged
