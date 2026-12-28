"""Shared 2-D monostatic choices for the GUI and local/HPC parameter blocks."""
from ghost_backend.execution.options import automatic_options, validate_options


DRIVER_CONTROL_DEFAULTS = {
    'FACTORIZATION': 'automatic',
    'MESH_STRATEGY': 'adaptive',
    'BASIS_ORDER': 1,
    'MESH_GRADING': True,
    'ENFORCE_MESH_DENSITY': True,
    'PANELS_PER_WAVELENGTH': None,
    'PANELS_PER_PRIMITIVE': None,
}
CONTROL_FIELDS = {
    'FACTORIZATION': 'factorization', 'MESH_STRATEGY': 'mesh_strategy',
    'BASIS_ORDER': 'basis_order', 'MESH_GRADING': 'mesh_grading',
    'ENFORCE_MESH_DENSITY': 'enforce_mesh_density',
}
DENSITY_FIELDS = ('panels_per_primitive', 'panels_per_wavelength')
MESH_WORKFLOWS = {
    'automatic': 'Automatic',
    'check': 'Fixed, compared with a finer mesh',
    'single': 'Fixed, not checked',
}
FACTORIZATION_LABELS = {
    'automatic': 'Automatic (recommended)',
    'compressed': 'Compressed (lower memory)',
    'dense': 'Dense',
}
# Accepted by APIs, drivers, and saved profiles, but not offered for new GUI runs.
DIAGNOSTIC_FACTORIZATION_LABELS = {
    'hierarchical': 'Hierarchical (diagnostic)',
    'adaptive': 'Automatic backend (legacy)',
}


def pop_density_override(controls):
    """Extract the optional single-mesh density without passing it to execution options."""
    density = {}
    for field in DENSITY_FIELDS:
        count = controls.pop(field, None)
        if count is not None:
            if type(count) is not int or count < 1:
                raise ValueError(f"{field.replace('_', ' ').capitalize()} must be a positive integer.")
            density[field] = count
    if len(density) > 1:
        raise ValueError('Choose one mesh density unit for the run.')
    return density


def validate_density_workflow(density, options, mesh_certification):
    """Apply the specified-mesh contract shared by interactive and batch runs."""
    from ghost_backend.twod.constants import MIN_EXPLICIT_PANELS_PER_WAVELENGTH
    if (density or not options['enforce_mesh_density']) and (
            mesh_certification or options['mesh_strategy'] == 'adaptive'):
        raise ValueError(f'The density override and optional density floor require the mesh "{MESH_WORKFLOWS["single"]}".')
    if ('panels_per_wavelength' in density and options['enforce_mesh_density']
            and density['panels_per_wavelength'] < MIN_EXPLICIT_PANELS_PER_WAVELENGTH):
        raise ValueError(f'Enter {MIN_EXPLICIT_PANELS_PER_WAVELENGTH} or more panels per wavelength '
                         'while the minimum density is enabled.')


def driver_mesh_density(settings, options):
    density = pop_density_override({key: settings.get(key.upper()) for key in DENSITY_FIELDS})
    validate_density_workflow(density, options, settings['MESH_CERTIFICATION'])
    return density


def specified_mesh_snapshot(snapshot, settings):
    """Apply a run-only density override without mutating a cached or submitted geometry."""
    from ghost_backend.runs.exploratory import geometry_with_segment_n
    if 'panels_per_wavelength' in settings:
        return geometry_with_segment_n(snapshot, -settings['panels_per_wavelength'])
    if 'panels_per_primitive' in settings:
        return geometry_with_segment_n(snapshot, settings['panels_per_primitive'])
    return snapshot


def run_control_options(controls=None, ram_budget_gib=None):
    """Normalize new run choices without rewriting existing saved profiles.

    Legacy ``auto`` is a spelling of the dense policy, not adaptive selection.
    Adaptive certification owns polynomial order. Its single-mesh survey uses
    the P1 reference path, so an ignored manual order must not change that run.
    """
    controls = {} if controls is None else dict(controls)
    unknown = set(controls) - set(CONTROL_FIELDS.values())
    if unknown:
        raise ValueError('Unknown run control(s): ' + ', '.join(sorted(unknown)))
    options = validate_options(dict(automatic_options(ram_budget_gib), **controls))
    if options['factorization'] == 'auto':
        options['factorization'] = 'dense'
    if options['mesh_strategy'] == 'adaptive':
        options['basis_order'] = 1
    return options


def specified_mesh_density_label(settings):
    count = settings.get('panels_per_wavelength')
    if count is not None:
        return f'{count} {"panel" if count == 1 else "panels"} per wavelength'
    count = settings.get('panels_per_primitive')
    return 'geometry N' if count is None else f'N = {count} per primitive'


def run_control_summary(options, mesh_certification, mesh_density=None):
    """Explain the selected policy, including the uncertified survey path."""
    mode = options['factorization']
    factor = FACTORIZATION_LABELS.get(mode, DIAGNOSTIC_FACTORIZATION_LABELS.get(mode, 'Dense'))
    if mode == 'adaptive':
        factor += ' (dense or compressed)'
    mesh = options['mesh_strategy']
    if mesh == 'adaptive':
        mesh_label = ('Adaptive; polynomial order: Automatic' if mesh_certification else
                      'Single P1 reference mesh (no refinement)')
    else:
        mesh_label = '{}; polynomial order: P{}'.format(mesh.capitalize(), options['basis_order'])
    workflow = 'single' if not mesh_certification else 'automatic' if mesh == 'adaptive' else 'check'
    summary = ('Linear solver: {}. Mesh: {}. Sizing: {}. Corner grading: {}.'.format(
        factor, MESH_WORKFLOWS[workflow], mesh_label, 'On' if options['mesh_grading'] else 'Off'))
    if not mesh_certification and mesh != 'adaptive':
        source = specified_mesh_density_label(mesh_density or {})
        floor = 'on' if options['enforce_mesh_density'] else 'off'
        summary += f' Density: {source}. Minimum density: {floor}.'
    return summary
