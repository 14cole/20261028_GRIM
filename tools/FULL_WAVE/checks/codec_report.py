"""Validate packed and restored byte streams and compare the conversion medians."""
from pathlib import Path
from statistics import median
from .rocket_report import read


ROOT = Path('results')


def write():
    scalar,wide,hosts = [read(ROOT/('codec_'+s+'.jsonl')) for s in ('scalar','wide','hosts')]
    cpu = scalar[0]['cpu']
    assert all(r['cpu']==cpu and r['threads']==1 for r in scalar+wide+hosts)
    assert len({r['checksum'] for r in hosts})==1
    assert [r['lanes'] for r in hosts]==[8,2,2,4]
    lines = ['# Throughput of the 24-bit scratch format','',
        f'Linux x64, {cpu}, four-core quota, one application thread at low '
        'priority sharing the machine with the external resolution study. '
        'In-memory native calls only. Exclude input initialization, page warming, '
        'file I/O and independent comparison. Wall and process CPU times in '
        'milliseconds are medians of the same calls. Measure the peak process RSS '
        'through the independent NumPy check in MiB. Compare CPU times due to '
        'scheduling differences. This measures a conversion cost in isolation. '
        'Savings in a full solve depend on transfer volumes and hardware.','',
        'Use seeded float32 data with varying exponents, repeated and zero values '
        'and incomplete groups. The ordinary decoder uses the same grouping, '
        'preserving the final partial group. The fast path uses AVX2 even on a '
        'machine capable of AVX-512. The packed bytes and restored samples must '
        'match between versions. The scalar diagnostic sums errors sequentially '
        'and vector sums them over four lanes. Error is the relative 2-norm '
        'change in the restored components. See [the field checks](PACKING.md) '
        'for sensitivity to storing fewer bits.','',
        '| MB input | Mode | Calls | Pack wall | Pack CPU | Unpack wall | Unpack CPU | MiB | Error | Stored hash | Decoded hash |',
        '|---:|:---|---:|---:|---:|---:|---:|---:|---:|:---|:---|']
    ratios = []
    for a,b in zip(scalar,wide,strict=True):
        assert all(a[k]==b[k] for k in ('floats','repetitions','stored','restored','delta'))
        for r in (a,b):
            times = []
            for name in ('pack','unpack'):
                assert len(r[name]['trials'])==r['repetitions']
                for i,k in enumerate(('wall_s','cpu_s')):
                    t = median(q[i] for q in r[name]['trials'])
                    assert t==r[name][k]
                    times.append(f"{1.e3*t:.4f}")
            lines.append(f"| {r['bytes']*1.e-6:.3f} | {r['mode']} | {r['repetitions']} | "
                +' | '.join(times)+f" | {r['peak_MiB']:.1f} | {r['error']:.4g} | "
                f"{r['stored'][:12]} | {r['restored'][:12]} |")
        pack,unpack = [a[k]['cpu_s']/b[k]['cpu_s'] for k in ('pack','unpack')]
        ratios.append(f"| {a['floats']:,} | {pack:.3f}× | {unpack:.3f}× |")
    lines += ['','| Components | Pack CPU ratio | Unpack CPU ratio |','|---:|---:|---:|',*ratios,
        '','## Portability and corruption tests','',
        'Compare with a standard-library encoder for every tail size, negative '
        'and positive ties, extreme float32 values, unaligned buffers, exact '
        'byte guards and the reserved integer. Require rejection of invalid '
        'scales and nonfinite inputs. Time covers the Python reference as well. '
        'QEMU user-mode figures check dispatch only and include the emulator '
        'in peak RSS. The four and eight lane selections both use AVX2 here.','',
        '| Machine | Lanes | Values | Wall s | CPU s | MiB | Worst 2-norm error | Stream hash |',
        '|:---|---:|---:|---:|---:|---:|---:|:---|']
    for r in hosts:
        lines.append(f"| {r['model']} | {r['lanes']} | {r['samples']:,} | {r['wall_s']:.4f} | "
            f"{r['worker_s']:.4f} | {r['peak_MiB']:.1f} | {r['worst']:.4g} | {r['checksum'][:12]} |")
    lines += ['','## Repeat on Linux','',
        'Use the checked-in library and checks.codec at `785c28d` for the scalar '
        'measurements. Use the updated library for wide and emulated runs. '
        'Repeat the loop for each version and collect the outputs into results '
        'as codec_scalar.jsonl and codec_wide.jsonl. Hashes shown are prefixes '
        'of the complete SHA-256 values in those files. Install QEMU as described '
        'in [PORTABLE](PORTABLE.md) to reproduce the optional CPU tests.','',
        '~~~bash','export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1',
        'mode=wide  # use scalar at the earlier revision','(',
        *[f"  nice -n 19 python -m checks.codec $mode --floats {a['floats']} --reps {a['repetitions']} || exit"
          for a in scalar],') >results/codec_$mode.jsonl',
        '(', '  nice -n 19 python -I -S checks/codec_portable.py || exit',
        *[f"  nice -n 19 qemu-x86_64 -cpu {r['model']} \"$(command -v python)\" "
          f"-I -S checks/codec_portable.py {r['model']} --expect {r['lanes']} || exit" for r in hosts[1:]],
        ') >results/codec_hosts.jsonl','python -m checks.codec_report','~~~','']
    (ROOT/'CODEC.md').write_text('\n'.join(lines),encoding='utf8')


if __name__=='__main__':
    write()
