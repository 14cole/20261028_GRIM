"""Bistatic cross-check on the four reduced bodies using the archived reference convention."""
import json
import large
from large import here, trial
from controls import control
import bistatic, radial

def run():
    checks = {}
    for key in large.keys:
        scene, path, units, frequency, _ = control(key)
        bistatic.geometry = lambda root, label: (scene, path, units)
        bistatic.FREQ[key] = frequency
        reference, original = bistatic.evaluate(key)
        radial.install()
        try:
            updated, candidate = bistatic.evaluate(key)
        finally:
            radial.op._integrate_linear_touching_pairs_sk_batched = radial.base
        assert reference.shape == updated.shape == (24, 360, 2)
        delta = trial.compare(updated.reshape(-1, 2), reference.reshape(-1, 2))
        assert delta['peak'] < 1e-10
        checks[key] = dict(base=original, radial=candidate, change=delta)
        print(key, candidate, delta['peak'], flush=True)
    (here/'results'/'power.json').write_text(json.dumps(checks, allow_nan=False, indent=2)+'\n')

if __name__ == '__main__':
    run()
