"""Matrix-like cylindrical translations that store only their generators.

A shift between two cylindrical expansions is a Toeplitz matrix. Keeping its
generator costs O(p) bytes instead of O(p^2). Products either expand the matrix
for the moment of one multi-angle product or, where that is accurate and
cheaper, use an FFT (the classical diagonal form of the high-frequency FMM).
These classes imitate the few ndarray operations that the traversals use.
"""
import numpy as np
from scipy import fft

FFT_MINIMUM = 160


class Toeplitz:
    """T[j, i] = left[j] * g[i - j + rows - 1] * right[i]."""
    def __init__(self, generator, rows, cols, left, right, spectral):
        self.g, self.left, self.right, self.spectral = generator, left, right, spectral
        self.shape = rows, cols
        self.size = rows*cols if not spectral else 40*(rows+cols)
        self.nbytes = generator.nbytes

    @property
    def T(self):
        return Toeplitz(self.g[::-1], self.shape[1], self.shape[0], self.right, self.left, self.spectral)

    def conj(self):
        return Toeplitz(self.g.conj(), *self.shape, self.left, self.right, self.spectral)

    def dense(self):
        rows, cols = self.shape
        step = self.g.strides[0]
        view = np.lib.stride_tricks.as_strided(self.g[rows-1:], (rows, cols), (-step, step), writeable=False)
        return view*(self.left[:, None]*self.right)

    def __matmul__(self, x):
        rows, cols = self.shape
        if not self.spectral:
            return self.dense() @ x
        n = fft.next_fast_len(rows+cols-1)
        # Correlation: the symbol is the conjugate-sign transform of g about lag 0.
        symbol = np.zeros(n, complex)
        symbol[:cols] = self.g[rows-1:]
        if rows > 1:
            symbol[n-rows+1:] = self.g[:rows-1]
        symbol = fft.ifft(symbol, norm='forward', overwrite_x=True)
        spectrum = fft.fft((x*self.right[:, None]).T, n, axis=1, overwrite_x=True)
        spectrum *= symbol
        return (fft.ifft(spectrum, axis=1, overwrite_x=True)[:, :rows]*self.left).T


class Row:
    """Operators side by side: [A B C]."""
    def __init__(self, parts):
        self.parts = parts
        self.shape = parts[0].shape[0], sum(p.shape[1] for p in parts)
        self.size, self.nbytes = sum(p.size for p in parts), sum(p.nbytes for p in parts)

    def conj(self):
        return Row([p.conj() for p in self.parts])

    @property
    def T(self):
        return Column([p.T for p in self.parts])

    def __matmul__(self, x):
        total, at = 0, 0
        for p in self.parts:
            total = total+p @ x[at:at+p.shape[1]]
            at += p.shape[1]
        return total


class Column:
    """Operators stacked: the transpose of a Row."""
    def __init__(self, parts):
        self.parts = parts
        self.shape = sum(p.shape[0] for p in parts), parts[0].shape[1]

    def __matmul__(self, x):
        return np.concatenate([p @ x for p in self.parts])
