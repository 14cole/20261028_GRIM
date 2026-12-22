"""build69.py SOURCE TARGET: copy an engine and let condition scaling read the retained blocks once. Refuses unexpected source."""
import sys,shutil
from pathlib import Path
NEW='''    def _column_scaling(self, row_scale, *, sums=True, starts=None):
        """Column reductions of ``|H|/row_scale`` in one pass over the retained blocks.

        Returns column sums (None unless requested), column maxima and, with
        ``starts``, the per-row-block sums that Sinkhorn balancing needs, all in
        the original numbering. Every reduction uses the products, chunks and
        order of the separate passes it replaces, so the results are identical.
        """
        inner = row_scale[self.order]
        if starts is not None:
            labels = np.repeat(np.arange(len(starts)), np.diff(np.append(starts, self.n)))[self.order]
            inverse_rows = (1./row_scale)[self.order]
        parts = {}
        def visit(row):
            a, b = row.start, row.stop
            count = len(row.columns)
            col_sum = np.zeros(count) if sums else None
            col_max = np.zeros(count)
            blocks = None
            if starts is not None:
                blocks = np.zeros((len(starts), count))
                weights = np.zeros((len(starts), b - a))
                weights[labels[a:b], np.arange(b - a)] = inverse_rows[a:b]
            scale = inner[a:b, None]
            width = max(1, (4*1024**2)//max(1, 16*(b - a)))
            # Load a spooled partner row once per pass.
            u = row.u[:]
            v = None if row.v is None else row.v[:]
            for c0 in range(0, count, width):
                cols = slice(c0, c0 + width)
                value = abs(u[:, cols] if v is None else u @ v[:, cols])
                if blocks is not None:
                    blocks[:, cols] = weights @ value
                value /= scale
                if sums:
                    col_sum[cols] = value.sum(axis=0)
                col_max[cols] = value.max(axis=0)
            parts[(row.kind, row.row)] = (row, col_sum, col_max, blocks)
        self._passes(visit)
        total, peak = np.zeros(self.n) if sums else None, np.zeros(self.n)
        partial = None if starts is None else np.zeros((len(starts), self.n))
        for key in sorted(parts):
            row, col_sum, col_max, blocks = parts.pop(key)
            if sums:
                np.add.at(total, row.columns, col_sum)
            np.maximum.at(peak, row.columns, col_max)
            if blocks is not None:
                for (a, b), offset in zip(row.ranges, row.offsets):
                    partial[:, a:b] += blocks[:, offset:offset + b - a]
        def original(values):
            if values is None:
                return None
            result = np.empty_like(values)
            result[..., self.order] = values
            return result
        return original(total), original(peak), original(partial)

    def balanced_equilibration(self, starts):
        """``balanced_scaling(*equilibrate()[:2], starts)`` from a single pass."""
        starts = np.asarray(starts, int)
        if self._sheet_scaling is not None:
            return self.balanced_scaling(*self._sheet_scaling[:2], starts)
        from ghost_backend.twod.formulations.combined_regions import _balance
        rows = np.where(self.row_max > 0, self.row_max, 1.)
        keep = KEEP
        total, peak, partial = self._column_scaling(rows, sums=keep, starts=starts)
        columns = np.where(peak > 0, peak, 1.)
        if keep:
            self._sheet_scaling = rows, columns, float(np.max(total/columns))
        return _balance(partial/columns[None, :], starts, rows, columns)

    def equilibrate(self):
'''
def edit(root,name,pairs):
    p=Path(root)/'ghost_backend/compressed'/name;b=p.read_bytes();crlf=b'\r\n' in b;s=b.decode().replace('\r\n','\n')
    for a,c in pairs:
        if s.count(a)!=1:raise ValueError('unexpected source: '+a[:60])
        s=s.replace(a,c)
    p.write_bytes((s.replace('\n','\r\n') if crlf else s).encode())
src,dst=Path(sys.argv[1]),Path(sys.argv[2])
if dst.exists():raise ValueError('target exists')
shutil.copytree(src,dst,symlinks=False,ignore=shutil.ignore_patterns('__pycache__'))
text=(src/'ghost_backend/compressed/hmatrix.py').read_text().replace('\r\n','\n')
keep="getattr(self, '_protect_rows', False) or getattr(self.oracle, 'kind', None) == 'sheet_dielectric'"
if keep not in text:keep="getattr(self.oracle, 'kind', None) == 'sheet_dielectric'"
edit(dst,'hmatrix.py',[('    def equilibrate(self):\n',NEW.replace('KEEP',keep)),
 ('''        _, _, sums, column = self._absolute(row[self.order])
        scale = np.empty(self.n); scale[self.order] = column
        total = np.empty(self.n); total[self.order] = sums
        scale = np.where(scale > 0, scale, 1.)
''','''        total, scale, _ = self._column_scaling(row)
        scale = np.where(scale > 0, scale, 1.)
''')])
edit(dst,'hmatrix_factor.py',[('''        rows, columns, _ = self.a.equilibrate()
        rows, columns, norm = self.a.balanced_scaling(rows, columns, blocks)
''','''        rows, columns, norm = self.a.balanced_equilibration(blocks)
''')])
