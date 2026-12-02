"""Importable observers for the two production tile submission paths."""
import json
import os
from pathlib import Path


def _run(function, *args):
    from ghost_backend.compressed import regional_coefficients

    actual = regional_coefficients.reciprocal_values
    visits = []

    def read_pair(oracle, requests):
        output = actual(oracle, requests)
        visits.append(len(requests))
        return output

    regional_coefficients.reciprocal_values = read_pair
    try:
        result = function(*args)
    finally:
        regional_coefficients.reciprocal_values = actual
    path = Path(os.environ['REGIONAL_TEST_DIRECTORY']) / f'worker-{os.getpid()}.jsonl'
    with path.open('a', encoding='utf-8') as stream:
        stream.write(json.dumps(visits) + '\n')
    return result


def leased_tile(path, task):
    from ghost_backend.compressed.worker_pool import run_tile
    return _run(run_tile, path, task)


def temporary_tile(task):
    from ghost_backend.compressed.tile_processes import _tile
    return _run(_tile, task)
