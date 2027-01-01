"""Run from this tool's directory with python -m fullwave job.json."""
import argparse
import json
from pathlib import Path
import sys
import numpy as np

from .solver import solve
from .forecast import plan_summary


def _object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key {key!r}")
        result[key] = value
    return result


def grid(value):
    if isinstance(value, dict):
        if set(value) != {'start', 'stop', 'count'} or type(value['count']) is not int or not 1<=value['count']<=10_000_000:
            raise ValueError("Use start, stop and a positive integer count for an axis")
        if any(type(value[name]) not in (float,int) for name in ('start','stop')):
            raise ValueError("Use real numbers for the start and stop of an axis")
        return np.linspace(float(value['start']), float(value['stop']), value['count'])
    return value


def main(argv=None):
    p = argparse.ArgumentParser(description="Standalone 3-D complex scattering solver")
    p.add_argument("job", type=Path, help="UTF-8 JSON input relative to the current folder")
    p.add_argument("-o", "--output", type=Path, help="Override output relative to the current folder")
    p.add_argument("--plan", action="store_true", help="Mesh and report estimates without solving")
    p.add_argument("--quality", choices=('survey', 'standard', 'fine'))
    p.add_argument("--verify", action="store_true", help="Recompute on a finer mesh")
    p.add_argument("--smooth-check",action="store_true",help="Test curvature sensitivity of smooth closed bodies")
    p.add_argument("--strict", action="store_true", help="Verify and refuse flagged results")
    p.add_argument("--require-agreement",type=Path,metavar="CONTROL.grim",
                   help="Refuse publication if magnitude errors exceed the all-look or 99 percent target")
    p.add_argument("--power-check",choices=('lossless','passive'),
                   help="Check one solved illumination with both polarizations over a sphere")
    p.add_argument("--resume",type=Path,metavar="DIR",
                   help="Save each complete frequency and reuse matching checkpoints in DIR")
    p.add_argument("--stop-file", type=Path, help="Stop when this file exists")
    args = p.parse_args(argv)
    try:
        root = args.job.resolve().parent
        job = json.loads(args.job.read_text(encoding='utf-8-sig'), object_pairs_hook=_object)
        if not isinstance(job, dict):
            raise ValueError("Job must be a JSON object")
        extra = set(job)-{'mesh','units','frequencies','azimuths','elevations','transmitter',
                          'materials','blocks','options','output'}
        if extra:
            raise ValueError(f"Unknown job key {min(extra)!r}")
        for key in ['mesh', 'frequencies', 'azimuths', 'units']:
            if key not in job:
                raise ValueError(f"Missing required key {key!r}")
        for key in ['frequencies', 'azimuths', 'elevations']:
            if key in job:
                job[key] = grid(job[key])
        job['mesh'] = root/job['mesh']
        default = job.pop('output', args.job.stem+'.grim')
        output = args.output or root/default
        if output.resolve() in (args.job.resolve(), job['mesh'].resolve()):
            raise ValueError("Input and output must be distinct")
        if not args.plan and output.suffix.lower()!='.grim':
            raise ValueError("Use an output named *.grim")
        options = job.setdefault('options', {})
        if not isinstance(options, dict):
            raise ValueError("Options must be a JSON object")
        if args.quality:
            options['quality'] = args.quality
        if args.verify or args.strict:
            options['verify'] = True
        if args.strict:
            options['strict'] = True
        if args.smooth_check:
            options['smooth_check'] = True
        if args.power_check:
            options['power_check'] = args.power_check
        cancel = args.stop_file.exists if args.stop_file else None
        if args.require_agreement is not None:
            from .agreement import assess,distinct
            distinct(output,args.require_agreement)
            assess(args.require_agreement,job['azimuths'],job.get('elevations',(0.,)),
                   job['frequencies'],job.get('transmitter'),cancel=cancel)
        result = solve(**job, plan=args.plan, root=root, cancel=cancel, resume_dir=args.resume)
        if args.plan:
            total = plan_summary(result)
            message = (f"Plan for {total['frequencies']:,} frequencies, {total['grids']:,} grids. "
                       f"Estimated solve time {total['estimated_seconds']:.1f} s, "
                       f"peak RAM {total['estimated_bytes']/1e9:.3f} GB at {total['peak_ghz']:g} GHz, "
                       f"peak scratch {total['estimated_disk_bytes']/1e9:.3f} GB. "
                       f"{total['alerts']} alerts.")
            if total['over_budget']:
                message += " One or more grids exceed the RAM budget."
            print(message, file=sys.stderr)
            print(json.dumps(result, indent=2, allow_nan=False))
        else:
            result.save(output, cancel=cancel,require_agreement=args.require_agreement)
            print(output)
        return 0
    except (KeyboardInterrupt, InterruptedError):
        print("Canceled. Existing output retained.", file=sys.stderr)
        return 130
    except (ValueError, TypeError, RuntimeError, OSError, MemoryError, OverflowError, KeyError) as exc:
        print(f"Cannot solve. {exc or 'Insufficient memory'}", file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
