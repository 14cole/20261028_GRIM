"""One manually started G2D-0048 control. No queue polling, network or retries."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

PR = '8c343ea738e8a641ecd64e946611808c2e3b58e6'
FIX = '3769283ac2234fd4497ab18578458f3d67334556'
KIT = '628b18ba32b607d3b5a12a696e147abfee880c05'
PATCH = '34ddc380b97cbcdfbf73b00357a5bbbb3825c10053b7222fcbb078c78043d85c'
WIN = '62ab9bbc2badce813580d4b1b16edaa9bf179d389f3c358af2dda014eaffe386'
LINUX = '8aca97352af264261fc95424ddff4399315028d62e214e58afbbb0edc7aa71fb'
TOOLS = {
    'board.py':'ebbb36b927aceee78d4d16e00752e665ab19e20a8996a09935aa75aabf995f72',
    'bench/catalog.py':'c455ee3f2b3443a428172519742eabf86bec6d3701e0ddd636b4a8d3dde175b6',
    'bench/host.py':'5afce6d89eb0433174f556a0ee2a021ca4d393e45efe9f823fb105eff909a31d',
    'bench/worker.py':'379cd11ea069c57ef65e1fbbeebfa5356d210602a411529c34b2110f67808521'
}
OVERLAY = {
    'ghost_backend/execution/frequency_sweep.py':'9a45c9a75f7df3e52a24fc8a88bea09e35c602cde75132b55c22d0ec24065048',
    'tests/test_frequency_progress.py':'60c46f0b09fb5f19eae13525b10c809c6537452cf288aacb99b35eae3070db1c',
}


def check(ok, message):
    if not ok:
        raise RuntimeError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def helpers(root, private):
    for name, expected in TOOLS.items():
        data = (root/'orchestration/tools'/name).read_bytes().replace(b'\r\n', b'\n')
        check(sha(data) == expected, f'helper drift in {name}')
        path = private/name
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('xb') as f:
            f.write(data)
    sys.path[:0] = [str(private), str(private/'bench')]


def authorize(board, ledger, token, now):
    a = ledger['G2D-0048']
    t = a['task']
    check(t['owner'] == 'windows' and t['revision'] == 1 and t['baseline'] == PR
          and t['candidate'] == FIX and t['dependencies'] == ['G2D-0047'], 'unexpected assignment')
    check(board.age(a, now) == 'running' and token and a['token'] == token, 'inactive or stale token')
    review = ledger['G2D-0047']
    check(review['state'] == 'completed' and review['task']['candidate'] == FIX
          and ledger['G2D-0006']['state'] == 'blocked', 'review incomplete or incident state changed')
    check(not any(k != 'G2D-0048' and r['task']['owner'] == 'windows' and r['state'] == 'running'
                  for k, r in ledger.items()), 'another Windows assignment running')


def prepare(repo, attempt, catalog):
    check(catalog.HEAD == PR, 'wrong export')
    patch = subprocess.check_output(['git','--no-lazy-fetch','--no-replace-objects','-C',str(repo),
                                     'show', KIT+':frequency-progress.patch'])
    check(sha(patch) == PATCH, 'patch differs')
    check(not any((d/'.git').exists() for d in (attempt, *attempt.parents)),
          'use a new private directory outside all repositories')
    root = attempt/'tools/GHOST'
    root.parent.mkdir()
    catalog.export(repo, PR, root)
    def files():
        return {p.relative_to(root).as_posix():sha(p.read_bytes())
                for p in root.rglob('*') if p.is_file()}
    before = files()
    cmd = ['git','-C',str(attempt),'-c','core.autocrlf=false','apply','--no-index']
    subprocess.run(cmd+['--check','-'], input=patch, check=True)
    subprocess.run(cmd+['-'], input=patch, check=True)
    check(files() == {**before, **OVERLAY}, 'unexpected overlay bytes')
    return root


def validate(record, digest, native):
    plan, units = record['plan'], record['units']
    check(plan['mode'] == 'parallel' and plan['maximum_active_workers'] == 2
          and plan['memory_budget_gib'] == 3.2 and 0 < plan['peak_reserved_gib'] <= 3.2,
          'pool or reservation changed')
    check(not any(plan[k] for k in ('units_lost_to_worker_failure',
                                    'units_deferred_for_memory','units_deferred_for_scratch')),
          'worker loss or deferred work')
    check([u['n'] for u in units] == [1554,1550,1550,1550,1550]
          and all(u['backend']=='cpu' and u['mesh']=='global' for u in units), 'control drift')
    check(len(units) == 5 and all(u['grant'] and not u['retries'] for u in units), 'retry or missing unit')
    if native:
        check(record['cpus'] == [16,8] and plan['workers'] == 2
              and all(u['grant']['cpus'] == 4 for u in units), 'Windows CPU allocation changed')
    check(digest == (WIN if native else LINUX), 'fields differ, retain the attempt for review')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('repo','board','private'):
        parser.add_argument('--'+name, type=Path, required=True)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--linux-check', action='store_true')
    group.add_argument('--windows-running-token')
    args = parser.parse_args()
    native = not args.linux_check
    check(sys.flags.isolated and sys.dont_write_bytecode, 'use python -I -B')
    check(os.name == 'nt' if native else sys.platform == 'linux', 'wrong platform')
    check(not any(name.startswith('GIT_') and name != 'GIT_PAGER' for name in os.environ), 'use a plain shell outside Git')
    base = args.private.resolve(strict=True)
    check(not any((d/'.git').exists() for d in (base, *base.parents)), 'private output only')
    attempt = base/('G2D-0048-v001' if native else 'linux-rehearsal')
    attempt.mkdir(mode=0o700)
    board_root = args.board.resolve(strict=True)
    helpers(board_root, attempt/'verified')
    import board, catalog, host
    def gate():
        if native:
            now = board.now()
            authorize(board, board.load(board_root, now), args.windows_running_token, now)
    gate()
    root = prepare(args.repo.resolve(strict=True), attempt, catalog)
    job = dict(catalog.settings('control','auto','auto',None), arm='B', pair=1, reference=False)
    (root.parent/'job.json').write_bytes(catalog.encode(job))
    gate()
    resources = host.measure(root, attempt/'solve.log', 3.2, 3600 if native else 105)
    row = json.loads((root.parent/'worker.json').read_bytes())
    fields = catalog.fields(root.parent/'fields.bin',job)
    digest = sha(fields.tobytes())
    metrics = dict(resources=resources,record=row,field_digest=digest,count=fields.size,
                   platform=sys.platform,pr=PR,fix=FIX,patch=PATCH)
    with (attempt/'observed.json').open('xb') as f:
        f.write(catalog.encode(metrics))
    validate(row,digest,native)
    print('One return verified', fields.size, digest, round(resources['wall_s'],3), 's')


if __name__ == '__main__':
    main()
