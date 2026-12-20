"""Atomic result directories and offline verification. Private data stays local."""
import json
import os
import statistics
import uuid

from catalog import (BASE, HEAD, HERE, TREES, TASK, ASSIGNMENT, compare, digest,
                     encode, fields, file_hash, jobs, limits, require)
from host import measure, machine
import board


def binding(root, token):
    require(root and token, 'native campaign needs an active assignment and ledger token')
    now = board.now()
    ledger = board.load(root, now)
    item = ledger[TASK]
    require(board.digest(item['task']) == ASSIGNMENT and item['task']['owner'] == 'windows',
            'assignment or revision changed')
    require(item['state'] == 'running' and item['token'] == token
            and board.age(item, now) == 'running', 'stale or unacknowledged assignment')
    require(all(ledger[d]['state'] == 'completed' for d in item['task']['dependencies']),
            'dependency incomplete')


def identity(workloads, pairs, rehearsal):
    names = ('run.py', 'campaign.py', 'worker.py', 'catalog.py', 'host.py', '../board.py')
    code = {name:file_hash(HERE/name) for name in names}
    return dict(version=1, code=code, platform=machine(), workloads=workloads, pairs=pairs,
                base=BASE, candidate=HEAD, trees=TREES, rehearsal=rehearsal,
                assignment=None if rehearsal else ASSIGNMENT, task=None if rehearsal else TASK)


def put(path, data):
    with path.open('xb') as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())


def atomic(path, data):
    tmp = path.parent / ('.write-' + uuid.uuid4().hex)
    put(tmp, data)
    os.replace(tmp, path)


def read(path):
    require(not path.is_symlink() and path.stat().st_size < 2**20, 'unsafe record')
    data = path.read_bytes()
    result = json.loads(data)
    require(encode(result) == data, 'invalid or noncanonical record')
    return result


def initialize(out, config):
    manifest = out/'campaign.json'
    if manifest.exists():
        require(read(manifest) == config, 'campaign changed, use a new directory')
    else:
        require(all(f.name == 'owner.lock' or f.name.startswith('.write-') for f in out.iterdir()),
                'unknown nonempty campaign directory')
        atomic(manifest, encode(config))


def check_rows(checks, job):
    channels = {f'{i}-{p}':0 for i in range(len(job['frequencies'])) for p in ('TE', 'TM')}
    for c in checks:
        key = c['channel']
        require(key in channels and channels[key] == c['first'] and c['columns'] > 0,
                'missing, duplicate or out-of-order audit columns')
        channels[key] += c['columns']
    require(set(channels.values()) == {361}, 'partial all-row audit')


def same_inputs(run, reference):
    require(run['geometry'] == reference['geometry'] and run['native'] == reference['native']
            and [(x['n'],x['mesh']) for x in run['units']] ==
                [(x['n'],x['mesh']) for x in reference['units']], 'different inputs or mesh')


def calculate(folder, job, record, audited):
    """Replay all comparisons from retained raw fields even on a no-op resume."""
    data = fields(folder/'fields.bin', job)
    run = record['run']
    require(run['seconds'] > 0 and len(run['units']) == len(job['frequencies']),
            'invalid solver record')
    if job['pair'] == 0:
        anchor = record
        ref = fields(folder/'reference.bin', job)
        same_inputs(run, record['reference'])
        check_rows(record['checks'], job)
        other = audited.get((job['case'], 'A'))
        if other:
            require(other[0]['mesh_digest'] == record['mesh_digest']
                    and other[0]['reference_hash'] == record['reference_hash'],
                    'different audit meshes or dense reference hashes')
    else:
        anchor, ref = audited[job['case'], job['arm']]
        same_inputs(run, anchor['run'])
    errors = compare(data, ref)
    require(anchor['reference_hash'] == digest(ref.tobytes()), 'reference mismatch')
    exploratory = limits(errors, anchor['checks'])
    return dict(errors=errors, exploratory=exploratory,
                audited_hash_match=record['field_hash'] == anchor['field_hash'])


def commit(out, stage, index, record):
    data = encode(record)
    put(stage/'result.json', data)
    # Single atomic rename on the same volume, after data and metadata are closed.
    target = out / f'done-{index:04d}-{digest(data)}'
    require(not any(out.glob(f'done-{index:04d}-*')), 'job already committed')
    stage.rename(target)


def verify(out, config):
    require(read(out/'campaign.json') == config, 'campaign manifest mismatch')
    tasks = list(jobs(config))
    folders = sorted(out.glob('done-*'))
    require(len(folders) <= len(tasks), 'unexpected extra results')
    prev = digest(encode(config))
    # A previously acknowledged tail must never disappear on resume.
    for filename in ('status.json', 'report.json'):
        path = out / filename
        if path.exists():
            ack = read(path)
            n = ack['completed']
            require(ack['manifest'] == prev and 0 <= n <= len(folders)
                    and (n == 0 or folders[n-1].name.endswith('-' + ack['head'])),
                    'acknowledged checkpoint missing or changed')
    audited, records = {}, []
    for i, folder in enumerate(folders):
        job = tasks[i]
        require(folder.is_dir() and not folder.is_symlink() and
                all(not f.is_symlink() for f in folder.iterdir()), 'unsafe checkpoint')
        record = read(folder/'result.json')
        require(record['parent'] == prev and record['job'] == job, 'broken chain or job mismatch')
        prev = digest(encode(record))
        require(folder.name == f'done-{i:04d}-{prev}', 'checkpoint edited or missing')
        require(record['field_hash'] == file_hash(folder/'fields.bin'), 'field digest mismatch')
        require(record['validation'] == calculate(folder, job, record, audited),
                'comparison mismatch')
        if not job['pair']:
            audited[job['case'], job['arm']] = (record, fields(folder/'reference.bin', job))
        records.append(record)
    return records, audited, prev


def one(stage, scratch, job, roots, timeout, audited, prev, token):
    """Read-only inputs. One fresh process per arm plus a separate dense audit."""
    (scratch/'batches').mkdir()

    def invoke(reference):
        arm = 'A' if reference else job['arm']
        atomic(scratch/'job.json', encode(dict(job, reference=reference)))
        stats = measure(roots[arm], stage/('dense.log' if reference else 'solve.log'),
                        job['ref_cap'] if reference else job['cap'], timeout)
        record = read(scratch/'worker.json')
        record['resources'] = stats
        put(stage/('reference.bin' if reference else 'fields.bin'), (scratch/'fields.bin').read_bytes())
        (scratch/'fields.bin').unlink()
        (scratch/'worker.json').unlink()
        return record

    result = dict(job=job, parent=prev, token=token, started=board.now(), run=invoke(False),
                  field_hash=file_hash(stage/'fields.bin'))
    if not job['pair']:
        result['reference'] = invoke(True)
        result['reference_hash'] = file_hash(stage/'reference.bin')
        batches = scratch/'batches'
        result['checks'] = [row for p in sorted(batches.glob('*.check')) for row in read(p)]
        meshes = {p.name:read(p) for p in batches.glob('*.json')}
        require(len(meshes) == 2*len(job['frequencies']), 'incomplete mesh signatures')
        result['mesh_digest'] = digest(encode(meshes))
    result['ended'] = board.now()
    # Preserve even rejected numerical outcomes privately for diagnosis.
    put(stage/'observed.json', encode(result))
    result['validation'] = calculate(stage, job, result, audited)
    return result


def score(config, records, tip):
    """Compact, path-free summary. Only matched pairs enter timing statistics."""
    cases = []
    for spec in config['workloads']:
        runs = [r for r in records if r['job']['case'] == spec['case']]
        timed = runs[2:len(runs)//2*2]
        all_checks = [c for r in runs[:2] for c in r['checks']]
        summary = dict(workload=spec, completed_jobs=len(runs), pairs=len(timed)//2,
                       audited_columns=sum(c['columns'] for c in all_checks))
        if runs:
            summary.update(physical=max(c['physical'] for c in all_checks),
                           equilibrated=max(c['equilibrated'] for c in all_checks),
                           field=max(r['validation']['errors']['field'] for r in runs),
                           db=max(r['validation']['errors']['db'] for r in runs),
                           phase_deg=max(r['validation']['errors']['degrees'] for r in runs),
                           exploratory=all(r['validation']['exploratory'] for r in runs),
                           under60_per_run=runs[0]['validation']['errors']['under60'],
                           below_floor_per_run=runs[0]['validation']['errors']['nulls'],
                           mesh_digest=runs[0]['mesh_digest'], geometry=runs[0]['run']['geometry'],
                           native=runs[0]['run']['native'],
                           changed_field_hashes=sum(not r['validation']['audited_hash_match'] for r in runs))
        for arm in 'AB':
            group = [r['run'] for r in timed if r['job']['arm'] == arm]
            if not group:
                continue
            seconds = [r['seconds'] for r in group]
            usage = [r['resources'] for r in group]
            summary[arm] = dict(median_s=statistics.median(seconds),
                                range_s=[min(seconds), max(seconds)],
                                process_wall_median_s=statistics.median(v['wall_s'] for v in usage),
                                tree_peak_mib=max(v['peak_tree_rss_mib'] for v in usage),
                                private_peak_mib=max((v['peak_private_mib'] for v in usage
                                                      if v['peak_private_mib'] is not None), default=None),
                                plans=[r['plan']['mode'] for r in group],
                                incomplete_samples=sum(v['incomplete_samples'] for v in usage))
            stages = sorted(set.intersection(*(set(r['stages']) for r in group)))
            summary[arm].update(
                median_stages_s={k: statistics.median(r['stages'][k] for r in group) for k in stages},
                median_cpu_s=statistics.median(v['sampled_cpu_s'] for v in usage),
                max_reserved_gib=max((r['plan'].get('peak_reserved_gib',0) for r in group)) or None,
                max_active=max(r['plan'].get('maximum_active_workers',1) for r in group),
                min_free_mib=min(v['min_ram_mib'] for v in usage),
                min_commit_mib=min((v['min_commit_mib'] for v in usage
                                    if v['min_commit_mib'] is not None), default=None),
                max_condition=max((v['condition'] for r in group for v in r['units']
                                   if v['condition'] is not None), default=None),
                retries=sum(v['retries'] for r in group for v in r['units']),
                memory_deferrals=sum(r['plan'].get('units_deferred_for_memory',0) for r in group))
        if timed:
            summary['time_change_percent'] = (summary['B']['median_s']/summary['A']['median_s']-1)*100
            summary['changed_pairs'] = sum(a == 'parallel' and b == 'sequential'
                                           for a,b in zip(summary['A']['plans'],summary['B']['plans']))
        cases.append(summary)
    total = len(list(jobs(config)))
    return dict(task=config['task'], rehearsal=config['rehearsal'], completed=len(records),
                total=total, complete=len(records)==total, manifest=digest(encode(config)),
                head=tip, base=BASE, candidate=HEAD, platform=config['platform'], cases=cases,
                started=records[0]['started'] if records else None,
                last_checkpoint=records[-1]['ended'] if records else None,
                tools=digest(encode(config['code'])))
