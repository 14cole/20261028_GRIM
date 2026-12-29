"""Captured native-cut inputs usable without reading any Qt controls."""
from dataclasses import dataclass, replace
import numpy as np

from GRIM_Backend.plotting.engineering_tools import dataset_cut
from GRIM_Backend.plotting.modes.common import axis_unit, convert_axis_values, numbered_axis


@dataclass(frozen=True)
class CutRequest:
    dataset: object
    label: str
    axis: str
    fixed: tuple
    polarization: str
    source: object = None
    selected: tuple | None = None
    contextual: bool = False
    mark: tuple = ()

    @property
    def cache_key(self):
        return (id(self.dataset), self.label, self.axis, self.fixed, self.polarization,
                id(self.source), id(self.selected), self.contextual,
                *(id(getattr(self.dataset, name, None)) for name in ('_complex', '_power', '_phase')),
                repr(getattr(self.dataset, 'units', {})))

    def read(self):
        fixed = dict(self.fixed)
        if self.source is not None and self.source is not self.dataset:
            for key in ('azimuth', 'elevation', 'frequency'):
                if key == self.axis:
                    continue
                nearest, same, place = nearest_sample(self.source, self.dataset, key, fixed[key + '_index'])
                if not same:
                    raise ValueError(f'{self.label} has no matching {key}={place:.9g} {axis_unit(self.dataset, key)} cut.')
                fixed[key + '_index'] = nearest
        cut = dataset_cut(self.dataset, self.axis, polarization=self.polarization,
                          label=self.label, sweep_indices=self.selected, **fixed)
        cut.mark = self.mark
        if not self.contextual:
            return cut
        context = (f'Main selection: {len(cut.x)} of {len(self.dataset.get_axis(self.axis))} native {self.axis} samples, captured at Update.'
                   if self.selected is not None else 'Full native sweep; all sweep-axis samples.')
        return replace(cut, notes=[*cut.notes, context])


def nearest_sample(source, dataset, axis, index):
    """The sample of a dataset nearest to one of another, whether it is at the same place, and that place in its unit."""
    value = source.get_axis(axis)[index]
    place = float(convert_axis_values([value], axis, axis_unit(source, axis), axis_unit(dataset, axis))[0])
    values = numbered_axis(source, dataset, axis, [value])
    valid = np.flatnonzero(np.isfinite(values))
    if not np.isfinite(place) or not len(valid):
        raise ValueError(f'Reference comparison requires a finite {axis} coordinate.')
    nearest = int(valid[np.argmin(np.abs(values[valid] - place))])
    tolerance = np.finfo(float).eps * max(abs(place), float(np.max(np.abs(values[valid]))), np.finfo(float).tiny) * 32
    same = bool(abs(values[nearest] - place) <= tolerance)
    if not same and axis == 'azimuth':     # The nearest one can lie beyond the seam.
        half = float(convert_axis_values([180.], axis, 'deg', axis_unit(dataset, axis))[0])
        nearest = int(valid[np.argmin(np.abs((values[valid] - place + half) % (2. * half) - half))])
    return nearest, same, place


def capture_cut(panel, *, reference=False, polarization=None, dataset_index=None,
                selected=None, contextual=False):
    index = (panel.reference_combo.currentIndex() if reference else panel.dataset_combo.currentIndex()) if dataset_index is None else dataset_index
    if not 0 <= index < len(panel._datasets):
        raise ValueError('Select a dataset and refresh the analysis sources.')
    name, dataset = panel._datasets[index]
    source_index = panel.dataset_combo.currentIndex()
    source = panel._datasets[source_index][1] if 0 <= source_index < len(panel._datasets) and index != source_index else None
    fixed = tuple((key + '_index', int(panel.fixed[key].currentData() or 0)) for key in ('azimuth', 'elevation', 'frequency'))
    mark = getattr(panel.owner, '_dataset_mark', None)
    return CutRequest(dataset, name, str(panel.axis_combo.currentData()), fixed,
                      polarization or panel.fixed['polarization'].currentText(), source, selected, contextual,
                      mark(dataset) if callable(mark) else ())


def cached_cut(request, cache, maximum_bytes=64 * 1024**2):
    # The public legacy arrays permit arbitrary in-place edits. They have no
    # cheap mutation counter, so never serve a cached cut from mutable exposure.
    def mutable_samples(dataset):
        return (getattr(dataset, '_legacy_samples', False) or
                (getattr(dataset, '_storage_domain', None) != 'raw_field' and
                 any(name in getattr(dataset, 'extra', {}) for name in ('rcs_amp_real', 'rcs_amp_imag'))))
    if mutable_samples(request.dataset) or mutable_samples(request.source):
        return request.read()
    key = request.cache_key
    if key in cache:
        return cache[key]
    cut = request.read()
    def size(value):
        return sum(getattr(getattr(value, name), 'nbytes', 0) for name in ('x', 'power', 'field', 'db', 'native_indices'))
    needed = size(cut)
    while cache and (len(cache) >= 8 or sum(size(value) for value in cache.values()) + needed > maximum_bytes):
        cache.pop(next(iter(cache)))
    if needed <= maximum_bytes:
        cache[key] = cut
    return cut
