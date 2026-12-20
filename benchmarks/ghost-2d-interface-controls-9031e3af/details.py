"""Per-channel audit summary. Run in a study output directory."""
import csv
import json
import hashlib
from pathlib import Path
import numpy as np
import compare

def summary(row):
    name = row['tag']
    meta, fields = compare.read(name)
    dense, ref = compare.read(name.split('-')[0] + '-lu')
    blocks = dense['analysis'][name]
    details = dict(tag=name, mesh=meta['snapshot'], field_sha256=meta['digest'],
                   dense_sha256=dense['digest'], dense_condition=dense['cond'],
                   direct_blocks=meta.get('direct_blocks', 0),
                   assembly_s=meta['stages'].get('hmatrix_assembly'),
                   factor_s=meta['stages'].get('factorization'))
    assert len(blocks) == 4 and [b['columns'] for b in blocks] == [256, 105] * 2
    for k, pol in enumerate(('VV', 'HH')):
        err = abs(fields[:, k] - ref[:, k]) / max(abs(ref[:, k]))
        details[pol + '_above_target'] = int(sum(err > 1.e-10))
        details[pol + '_max_angle'] = int(np.argmax(err))
        group = blocks[2*k:2*k+2]
        for metric in ('full_p', 'full_e', 'op_e', 'ret_e'):
            details[pol + '_' + metric] = max(b[metric] for b in group)
    return details

if __name__ == '__main__':
    rows = [summary(item) for item in compare.assemble()]
    with open('details.csv', 'w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys(), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
