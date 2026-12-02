"""Exercise the real mixed Dense factor and quality gate on two fixed, synthetic matrices.

Run with PYTHONPATH set to the candidate's tools/GHOST and one BLAS thread.
Inputs below are the stored double precision coefficients of the two seeds.
"""
import json

import mpmath as mp
import numpy as np

from ghost_backend.execution.options import execution_scope
from ghost_backend.linalg.dense import DenseFactor
from ghost_backend.linalg.refined_lu import linear_precision
from ghost_backend.twod.solver import evaluate_quality_gate


BLOCKS = {
    136: [[0.7997983738496919, 0.9541893879087424],
          [0.010246943045247718, 0.012224986486554356]],
    251: [[1.2196888238420962, 1.4496534572805961],
          [49.8837676234963, 59.28903732165908]],
}


def check(block):
    operator = np.eye(24, dtype=complex)
    operator[:3, :3] = [[1, .35, .13], [.28, 1, .37], [.44, .22, 1]]
    operator[6:8, 6:8] = block
    theta = np.linspace(-np.pi/2, np.pi/2, 181)
    indices = np.arange(24)[:, None]
    reference = np.exp(.13j * (indices * np.cos(theta) + indices[::-1] * np.sin(theta)))
    reference[6], reference[7] = block[0][1], -block[0][0]
    rhs = operator @ reference
    with mp.workdps(75):
        exact_block = mp.matrix([[mp.mpf(x) for x in row] for row in block])
        for j in range(rhs.shape[1]):
            exact_rhs = mp.matrix([mp.mpc(complex(v)) for v in rhs[6:8, j]])
            reference[6:8, j] = [complex(z) for z in mp.lu_solve(exact_block, exact_rhs)]
    diagnostics, attempts = {}, []
    with linear_precision('mixed'), execution_scope(dict(factorization='dense')):
        factor = DenseFactor(operator.copy(order='F'), diagnostics, owned_matrix=True)
        for _ in range(2):
            solution = factor.solve(rhs)
            residual = float(np.max(abs(rhs - operator @ solution))/np.max(abs(rhs)))
            estimate = diagnostics['condition_est']
            gate = evaluate_quality_gate(dict(condition_est_max=estimate,
                                              residual_norm_max=residual, warnings=[]))
            attempts.append(dict(estimate=estimate, relative_residual=residual, passed=gate['passed'],
                                 relative_solution_error=float(np.max(abs(solution-reference))/np.max(abs(reference)))))
    return attempts


if __name__ == '__main__':
    print(json.dumps({seed: check(block) for seed, block in BLOCKS.items()}, indent=2))
