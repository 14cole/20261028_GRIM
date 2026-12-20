"""Run, pause and verify local GHOST 2D comparisons. No network or board writes."""
import argparse
import json
from pathlib import Path
import shutil
import sys
import tempfile
import uuid

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
from catalog import ASSIGNMENT, BASE, HEAD, CASES, TRIAL, encode, export, jobs, require, settings
from campaign import put, atomic, binding, commit, identity, initialize, one, read, score, verify
from host import WINDOWS, exclusive


def run(args):
    out = args.out.resolve()
    require(not out.is_relative_to(HERE.parents[2]), 'store campaigns outside the board')
    if args.action == 'verify':
        with exclusive(out):
            config = read(out/'campaign.json')
            records, _, tip = verify(out, config)
            report = score(config, records, tip)
            report['abandoned'] = len(list(out.glob('abandoned-*')))
            print(json.dumps(report, indent=2))
            require(report['complete'] and not any(out.glob('pending-*')), 'campaign incomplete')
            require(read(out/'report.json') == report, 'report missing or stale, resume to refresh')
            if args.draft:
                require(not config['rehearsal'] and config['assignment'] == ASSIGNMENT,
                        'rehearsal cannot submit desktop evidence')
                binding(args.board, args.expect)
                require(len(encode(report)) <= 65536, 'split into smaller studies for a board record')
                draft = out / ('G2D-0006-v001-bench-' + tip[:16] + '.json')
                if draft.exists():
                    require(read(draft) == report, 'existing draft differs')
                else:
                    put(draft, encode(report))
                print('Local draft only.', draft.name)
        return
    require(len(set(args.cases)) == len(args.cases), 'duplicate case')
    rehearsal = args.rehearsal
    if rehearsal:
        require(set(args.cases) <= TRIAL and not (args.board or args.expect),
                'rehearsal uses fixed small fixtures only')
    else:
        require(WINDOWS and args.pairs >= 3 and not (set(args.cases) & TRIAL),
                'native study requires Windows, regular workloads and at least three pairs')
        require(args.board and not out.is_relative_to(args.board.resolve()),
                'provide the isolated board and a separate output directory')
        binding(args.board, args.expect)
    require(not any(out.is_relative_to(repo.resolve()) for repo in
                    (args.repo, args.candidate_repo or args.repo)), 'output must be outside solver trees')
    count = lambda s: s if s == 'auto' else int(s)
    config = identity([settings(c, count(args.threads), count(args.workers), args.budget)
                       for c in args.cases], args.pairs, rehearsal)
    require(config['platform']['bits'] == 64, '64-bit Python required')
    tasks = list(jobs(config))
    out.mkdir(parents=True, exist_ok=True)
    with exclusive(out):
        initialize(out, config)
        records, audited, prev = verify(out, config)
        pending = list(out.glob('pending-*'))
        if pending:
            require(args.recover, 'interrupted job, inspect local logs and use --recover when safe')
            for p in pending:
                p.rename(out/('abandoned-'+uuid.uuid4().hex))
        def refresh():
            summary = score(config, records, prev)
            summary['abandoned'] = len(list(out.glob('abandoned-*')))
            atomic(out/'status.json', encode(summary))
            atomic(out/'report.json', encode(summary))
            print(f"{len(records)}/{len(tasks)} verified. Head {prev}", flush=True)
        refresh()
        begin = len(records)
        for i in range(begin, len(tasks)):
            if i-begin >= args.limit or (out/'STOP').exists():
                print('Paused at a checkpoint.', flush=True)
                return
            if not rehearsal:
                binding(args.board, args.expect)
            job = tasks[i]
            print(job['case'], job['arm'], job['pair'] or 'audit', flush=True)
            require(shutil.disk_usage(tempfile.gettempdir()).free >= (256 if rehearsal else 4096)*2**20,
                    'insufficient scratch space')
            require(shutil.disk_usage(out).free >= 128*2**20, 'insufficient campaign space')
            stage = out/('pending-'+uuid.uuid4().hex)
            stage.mkdir()
            with tempfile.TemporaryDirectory(prefix='g2d-') as name:
                scratch = Path(name)
                roots = {'A':scratch/'A', 'B':scratch/'B'}
                if not job['pair'] or job['arm'] == 'A':
                    export(args.repo, BASE, roots['A'])
                if job['arm'] == 'B':
                    export(args.candidate_repo or args.repo, HEAD, roots['B'])
                record = one(stage, scratch, job, roots, args.timeout, audited, prev, args.expect)
            commit(out, stage, i, record)
            records, audited, prev = verify(out, config)
            refresh()


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    commands = parser.add_subparsers(dest='action', required=True)
    check = commands.add_parser('verify', allow_abbrev=False)
    check.add_argument('--out', type=Path, required=True)
    check.add_argument('--draft', action='store_true', help='local role-owned evidence draft')
    check.add_argument('--board', type=Path)
    check.add_argument('--expect')
    start = commands.add_parser('run', allow_abbrev=False)
    for opt in ('repo', 'candidate-repo', 'out', 'board'):
        start.add_argument('--'+opt, type=Path, required=opt in ('repo', 'out'))
    start.add_argument('--cases', choices=CASES, nargs='+', required=True)
    start.add_argument('--pairs', type=int, choices=range(1, 11), default=3)
    start.add_argument('--threads', choices=('1','2','4','auto'), default='auto')
    start.add_argument('--workers', choices=('1','2','4','auto'), default='auto')
    start.add_argument('--budget', type=float, help='solver cap in GiB')
    start.add_argument('--expect', help='current Windows assignment token')
    start.add_argument('--limit', type=int, default=1000, help='maximum new jobs this invocation')
    start.add_argument('--timeout', type=int, default=3600, help='seconds per child process')
    start.add_argument('--recover', action='store_true', help='retain partial attempts, retry next job')
    start.add_argument('--rehearsal', action='store_true', help='local small fixtures only, no assignment')
    args = parser.parse_args()
    if args.action == 'run':
        require(args.limit > 0 and 1 <= args.timeout <= 86400, 'invalid limit or timeout')
    run(args)


if __name__ == '__main__':
    main()
