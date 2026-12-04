"""Test-only remaining-candidate admission for one certified desktop mesh."""
from copy import deepcopy

def eligible(exc, modes, selection, kwargs):
    from ghost_backend.execution.options import automatic_policy_requested
    from ghost_backend.execution.selection import current_batch_selection
    return (automatic_policy_requested() and selection is not None and modes == ['compressed']
            and getattr(exc, 'research_dense_stall', False) is True
            and current_batch_selection() is None and len(kwargs['frequencies_ghz']) == 1)

def plan_remaining(kwargs, options):
    """Re-price the current physical mesh. The existing ranking may reject the only remaining candidate."""
    from ghost_backend.execution.selection import select_backend
    from ghost_backend.execution.policy import rank_automatic
    forecast = select_backend(kwargs, dict(options, factorization='automatic'), certified=False)
    candidate = forecast['candidates'].get('dense')
    if candidate is None:
        return None
    budget = forecast['admission_budget_gib']
    unknowns = max(row['unknowns'] for row in forecast['meshes'])
    decision = {}
    try:
        ranked = rank_automatic({'dense': candidate}, budget, unknowns, diagnostics=decision)
    except MemoryError:
        return None
    if ranked != ['dense']:
        return None
    details = dict(unknowns=unknowns, per_mesh_admission=forecast['ranking'], remaining_admission=decision,
                   budget_gib=budget, dense_peak_gib=candidate['peak_gb'], angle_batch_size=forecast['angle_batch_size'],
                   plans=[dict(polarization=row['polarization'], degree=row['polynomial_degree'],
                               plan=deepcopy(row['backend_memory_plans']['dense'])) for row in forecast['meshes']])
    return forecast, details
