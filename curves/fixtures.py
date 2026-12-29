"""Compare complex fields from any independent solver against the fixtures."""
import json
from pathlib import Path
import numpy as np


def load(case):
    data = json.loads(Path(__file__).with_name('fields.json').read_text())[case]
    key = {'ellipse':'B','ogive':'F_m'}[case]
    fields = {pol:np.asarray(z) @ [1,1j] for pol,z in data[key].items()}
    return data['aspect_deg'],fields


def compare(case,angles,fields):
    expected,refs = load(case)
    if not np.array_equal(angles,expected):
        raise ValueError('angle grid differs')
    for pol,v in refs.items():
        a = np.asarray(fields[pol])
        if a.shape!=v.shape or not np.isfinite(a).all():
            raise ValueError('missing or invalid field')
        if np.max(abs(a-v))>.01*np.max(abs(v)):
            raise ValueError(f'{pol} complex error above 1% of peak')
        if np.any(abs(a)==0) or np.max(abs(20*np.log10(abs(a/v))))>.25:
            raise ValueError(f'{pol} level error above 0.25 dB')


if __name__=='__main__':
    for case in ('ogive','ellipse'):
        angles,fields = load(case)
        compare(case,angles,fields)
        faults = [{p:v*scale for p,v in fields.items()} for scale in (1.02,-1)]
        if case=='ellipse':
            faults.append(dict(VV=fields['HH'],HH=fields['VV']))
        for fault in faults:
            try:
                compare(case,angles,fault)
            except ValueError as exc:
                print(case,'fault caught',exc)
            else:
                raise RuntimeError('missed fault')
