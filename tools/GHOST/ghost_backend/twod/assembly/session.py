"""One owned system retained between adjacent TE/TM solves, never their LUs."""
from functools import wraps
import inspect
from ghost_backend.execution.runtime import ScopedValue

_SESSION = ScopedValue('ghost_2d_assembly_session', default=None)


class AssemblySession:
    def __init__(self):
        self.pending = None
        self.n_rhs = 256
        self.reuses = 0
        self.abort_event = None
        self.compressed_partner = None
        self.potentials_used = []        # a field of COATING_RECORDS for each system that had one
        self.memory_storage = {}
        self.pilot_tiles = {}
        self.pilot_bytes = 0
        # A co-polarized driver solves TM right after TE on the same system; its
        # TE step may then assemble both matrices in one kernel traversal.
        self.copolarized = False
        self.pair_dense = False
        # The latest batch's polynomial plane-wave loads (kernels.incident_loads),
        # reused as monostatic far-field weights; released with the session.
        self.plane_wave_loads = {}
        from ghost_backend.linalg.sweep import CompressionHint
        self.compression_hint = CompressionHint()

    def checkpoint(self):
        if self.abort_event is not None and self.abort_event.is_set():
            raise InterruptedError('Solve canceled by user.')

    def take(self, key, polarization):
        item, self.pending = self.pending, None
        if item is not None and polarization == 'TM' and item[0] == key:
            self.reuses += 1
            return item[1]
        return None

    def save(self, key, polarization, value):
        if polarization == 'TE':
            self.pending = (key, value)


def current_session():
    return _SESSION.get()


def plan_paired_assembly(polarization, formulation, dofs, estimated_gib, limit_gib):
    """Allow the TE step to assemble the TM system as well when its matrix also fits.

    The second matrix is resident during the whole TE solve, so it is admitted
    on top of that solve's own estimate; the TM step then finds it as the
    reusable resident matrix that ``reusable_dense_bytes`` already credits.
    """
    from ghost_backend.linalg.hierarchical import factor_mode
    session = current_session()
    if session is None:
        return False
    session.pair_dense = bool(
        polarization == 'TE' and session.copolarized and formulation == 'multi_region'
        and factor_mode() in ('dense', 'auto')
        and estimated_gib + 16.0 * dofs * dofs / 1024**3 <= limit_gib)
    from ghost_backend.execution.dense_memory import pair
    session.pair_dense = pair(dofs, session.pair_dense)
    return session.pair_dense


def reusable_dense_bytes(mesh, infos, polarization, formulation, dofs):
    """Credit only the owned matrix the next polarization will reuse.

    A matching shape alone is insufficient: geometry, materials, frequency,
    formulation and quadrature must match the assembly session key.
    """
    import numpy as np
    from ghost_backend.linalg.hierarchical import factor_mode
    session=current_session()
    if factor_mode() not in ('dense', 'auto') or polarization!='TM' or session is None or session.pending is None:
        return 0
    kind={'robin':'robin','single_dielectric':'dielectric','multi_region':'multi_region',
          'sheet_dielectric':'sheet_dielectric'}.get(formulation)
    if kind is None:return 0
    key,value=session.pending
    if key!=system_key(mesh,infos,kind,8,8):return 0
    matrix=value[0]
    if (not isinstance(matrix,np.ndarray) or matrix.dtype!=np.complex128 or
        matrix.shape!=(dofs,dofs) or not matrix.flags.owndata):return 0
    return matrix.nbytes


# The metadata field that says whether a body had the potential that differs from the standard one.
COATING_RECORDS = ('absorbing_coating_used', 'core_coating_used', 'reversed_potential_used')


def coating_record():
    """The one of COATING_RECORDS for the setting now in force. The second solve of a coating has its own."""
    from ghost_backend.execution.options import coating_potential
    mode = coating_potential()
    return mode + '_coating_used' if mode in ('core', 'absorbing') else 'reversed_potential_used'


def _record_coating(result, used):
    """``used`` holds the records of the systems of this solve. An explicit setting is also recorded where it had no effect."""
    from ghost_backend.execution.options import coating_potential
    fields = {} if coating_potential() in ('standard', 'automatic') else {coating_record(): False}
    fields.update(dict.fromkeys(used, True))
    # A certified result is merged from the records of its two channels.
    for metadata in (result['metadata'], *result['metadata'].get('channel_metadata', {}).values()):
        metadata.update(fields)


def shared_assembly(function):
    signature = inspect.signature(function)
    @wraps(function)
    def call(*args, **kwargs):
        parent = current_session()
        if parent is not None:
            # A sweep shares this session. Record the choice for this
            # frequency even if a dispersive material switches regimes.
            before = len(parent.potentials_used)
            result = function(*args, **kwargs)
            _record_coating(result, parent.potentials_used[before:])
            return result
        session = AssemblySession()
        arguments = signature.bind(*args, **kwargs).arguments
        session.abort_event = arguments.get('abort_event')
        angles = arguments.get('elevations_deg', arguments.get('incidence_angles_deg'))
        if angles is not None:
            session.n_rhs = max(1, len(angles))
        from ghost_backend.twod.polynomial_quadrature import moment_cache_scope
        from ghost_backend.twod.assembly.profiling import profile_scope
        with _SESSION.override(session), moment_cache_scope(), profile_scope() as profile:
            try:
                result = function(*args, **kwargs)
                result.setdefault('metadata', {})['assembled_system_reuses'] = session.reuses
                result['metadata']['assembly_components'] = profile.evidence()
                _record_coating(result, session.potentials_used)
                return result
            finally:
                session.pending = None
                session.compressed_partner = None
                session.memory_storage.clear()
                session.pilot_tiles.clear()
                session.pilot_bytes = 0
                session.plane_wave_loads.clear()
    return call


def system_key(mesh, infos, kind, obs_order, src_order):
    from ghost_backend.twod.assembly.kernels import mesh_key


    media = tuple((i.minus_region, i.plus_region, i.bc_kind, complex(i.k_minus),
                   complex(i.k_plus), complex(i.eps_minus), complex(i.eps_plus),
                   complex(i.mu_minus), complex(i.mu_plus), complex(i.robin_impedance)) for i in infos)
    from ghost_backend.execution.dense_memory import assembly_tile_setting
    from ghost_backend.execution.options import coating_potential
    from ghost_backend.twod.operators import _ASSEMBLY_TILE
    return (kind, mesh_key(mesh), media, int(obs_order), int(src_order), assembly_tile_setting(_ASSEMBLY_TILE),
            coating_potential())
