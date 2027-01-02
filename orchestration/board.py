#!/usr/bin/env python3
"""Keep the integration board (a GitHub issue) in step with board.json.

  board.py inbox            list enrollments and submissions not handled yet
  board.py take ID [TITLE]  record one comment: an enrollment, or a submission
                            after checking its commit against GitHub
  board.py revise UPD ID    the same for a comment that replaces an update's commit
  board.py handled ID...    mark other comment IDs as handled
  board.py render           write BOARD.md and MERGED.md from board.json
  board.py publish          render, then update the issue

Only the orchestrator edits the issue text. publish refuses to overwrite an
issue that somebody changed since the last publish.
"""
import datetime
import hashlib
import itertools
import json
import pathlib
import re
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
STATE = HERE / 'board.json'
PAGE = HERE / 'BOARD.md'
MERGED = HERE / 'MERGED.md'     # all merged updates; the issue has room for 65,536 characters, so it lists the latest only
LATEST = 30
KEYS = ('Session', 'Area', 'Branch', 'Working on', 'Shared files you expect to change', 'Commit',
        'What changes for the user', 'Results that change', 'Files outside your area', 'Checked',
        'Not checked', 'Saved files', 'Depends on')


def load():
    return json.loads(STATE.read_text(encoding='utf-8'))


def save(state):
    STATE.write_text(json.dumps(state, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')


def gh(*args, body=None):
    run = subprocess.run(['gh', 'api', *args], input=body, capture_output=True, text=True)
    if run.returncode:
        raise SystemExit(f'gh api {args[0]} failed: {run.stderr.strip() or run.stdout.strip()}')
    return run.stdout


def digest(text):
    return hashlib.sha256(text.replace('\r\n', '\n').strip().encode()).hexdigest()


def table(header, rows):
    if not rows:
        return None
    lines = ['| ' + ' | '.join(header) + ' |', '|' + '---|' * len(header)]
    return '\n'.join(lines + ['| ' + ' | '.join(str(c).replace('|', '\\|') for c in r) + ' |' for r in rows])


def commit(state, sha):
    return f"[`{sha[:8]}`](https://github.com/{state['repo']}/commit/{sha})"


DONE = ['ID', 'Update', 'Merged as', 'Date']


def merged(state):
    """A row for each merged update, newest first."""
    return [[s['id'], f"**{s['area']}** · {s['title']}", commit(state, s['merge']), s['merged_on']]
            for s in sorted(state['submissions'], key=lambda s: (s.get('merged_on', ''), s['id']), reverse=True) if s['state'] == 'Merged']


def render(state):
    text = (HERE / 'board_template.md').read_text(encoding='utf-8')
    subs = table(['ID', 'Update', 'Commit', 'State', 'Next'], [
        [s['id'], f"**{s['area']}** · {s['title']}", commit(state, s['sha']), s['state'], s['next']]
        for s in state['submissions'] if s['state'] not in ('Merged', 'Withdrawn')])
    done = merged(state)
    enrolled = table(['Session', 'Area', 'Branch', 'Working on'], [
        [e['session'], e['area'], f"`{e['branch']}`", e['doing']] for e in state['enrolled']])
    seen = table(['Area', 'Branch and latest commit', 'Overlap to watch'], [
        [f"**{w['area']}**", f"`{w['branch']}` {commit(state, w['sha'])}", w['overlap']] for w in state['waiting']])
    briefs = f"https://github.com/{state['repo']}/blob/{state['branch']}/orchestration/cross_review/"
    reviews = table(['Area', 'Brief', 'Reviewer', 'State'], [
        [f"**{r['area']}**", f"[what to look at]({briefs}{r['brief']})", r['reviewer'] or '–', r['state']] for r in state['reviews']])
    parts = {
        'MAIN': commit(state, state['main']['sha']),
        'CHECKS': state['main']['checks'],
        'UPDATED': state['updated'],
        'OWNER_QUESTIONS': '\n'.join(f'- {q}' for q in state['owner_questions']) or 'None.',
        'DECIDED': '\n'.join(['**Decided by the owner**\n'] + [f'- {d}' for d in state['owner_decisions']]) if state['owner_decisions'] else '',
        'SUBMISSIONS': subs or 'None in progress.',
        'REVIEWS': ('## Skeptical review of `main`\n\nThe owner has everything that was merged since 2026-12-24 checked once more, by reviewers who had no part in it. '
                    'Accuracy comes first, and speed only if time is left. See [How to review](#how-to-review).\n\n' + reviews + '\n\n') if reviews else '',
        'BRANCH': state['branch'],
        'MERGED': (f"## Merged\n\nThe latest {min(LATEST, len(done))} of {len(done)}, newest first. "
                   f"[All of them](https://github.com/{state['repo']}/blob/{state['branch']}/orchestration/{MERGED.name})\n\n"
                   + table(DONE, done[:LATEST]) + '\n\n') if done else '',
        'ENROLLED': enrolled or 'Nobody yet.',
        'WAITING': ('## On branches, not submitted yet\n\nListed so overlaps are visible early. None of this has been reviewed.\n\n' + seen + '\n\n') if seen else '',
        'SESSION': state['orchestrator'],
        'ISSUE': str(state['issue'] or 'NUMBER'),
        'REPO': state['repo'],
    }
    for key, value in parts.items():
        text = text.replace('{{' + key + '}}', value)
    assert '{{' not in text, 'unfilled placeholder in board_template.md'
    return text


def plain(text, limit=400):
    """One line that cannot break the page's tables or notify anybody."""
    text = ' '.join(re.sub(r'[<>\[\]]', '', text).split()).replace('@', '@\u200b')
    return text if len(text) <= limit else text[:limit - 1].rstrip() + '…'


def parse(body):
    """Return the kind of comment and its fields. A field may run over several lines."""
    lines = [x.rstrip() for x in body.split('\n---')[0].splitlines() if not x.strip().startswith('```')]
    words = [x.strip(' *#`') for x in lines if x.strip()]
    kind = words[0].split()[0].upper().strip(':,') if words and words[0] else ''
    kind = {'REVISION': 'REVISE', 'REVISED': 'REVISE'}.get(kind, kind)
    found, key = {}, None
    # All on the first line: REVISED UPD-125, commit `7a3c5724` on `claude/a-branch`, on top of `9d51bf33`.
    short = re.search(r'commit\s+`?([0-9a-f]{7,40})`?\s+on\s+`?(claude/[\w.-]+)`?', lines[0]) if kind == 'REVISE' else None
    if short:
        found = {'Commit': f'`{short[1]}`', 'Branch': short[2]}
    for line in lines[1:] if words else []:
        match = re.match(r'\s*(?:[-*] )?\**(' + '|'.join(map(re.escape, KEYS)) + r')s?\**\s*(?:, on top of [^:]*)?:\**\s*(.*)', line)
        if match:
            key = match.group(1)
            found[key] = match.group(2)
        elif key:
            found[key] += '\n' + line
    return kind, {k: v.strip() for k, v in found.items()}


def heading(body):
    """The submission's own title: a bold line above its fields, without the area it repeats."""
    match = re.search(r'^\s*\*\*([^*:]+(?::[^*]+)?)\*\*\s*$', body.split('Branch:')[0], re.M)
    return plain(re.sub(r'^\w+ (\d+ of \d+): ', r'\1: ', match.group(1)), 140) if match else ''


def take(state, number, title, revises=None):
    repo = state['repo']
    comment = json.loads(gh(f'repos/{repo}/issues/comments/{number}'))
    if comment['user']['login'] != state['owner'] or not comment['issue_url'].endswith(f"/issues/{state['issue']}"):
        raise SystemExit('not an owner comment on this board')
    kind, data = parse(comment['body'])
    if kind == 'ENROLL':
        entry = {'session': plain(data['Session']), 'area': plain(data['Area'], 80), 'branch': plain(data['Branch'], 100).strip('`'),
                 'doing': plain(data['Working on']), 'comment': number}
        state['enrolled'] = [e for e in state['enrolled'] if e['branch'] != entry['branch']] + [entry]
        print('enrolled', entry['session'], 'on', entry['branch'])
    elif kind == 'SUBMIT' or (kind == 'REVISE' and (revises or title)):  # with a title: more work on a merged update
        # Without these fields: "Commit `ID`, one commit on top of ... reachable from my branch `claude/a-branch`" in the text,
        # or "Branch `claude/a-branch`, new commit **ID** on top of ID2".
        for key, form in (('Commit', r'[Cc]ommit\s+`?([0-9a-f]{40})\b'), ('Branch', r'\b(claude/[\w.-]+)')):
            if key not in data and re.search(form, comment['body']) and (key == 'Commit') <= ('Branch' not in data):
                data[key] = re.search(form, comment['body'])[1]
        several = re.search(r'\bCommits\s+((?:`?[0-9a-f]{40}`?(?:,? and |, )?){2,})', comment['body'])
        if several and 'Commit' not in data:    # "Commits `ID` and `ID`, on top of ..."
            data['Commit'] = several[1]
        if 'Branch' not in data:    # "on top of 1fe80036, same branch"
            data['Branch'] = next(s['branch'] for s in reversed(state['submissions']) if s['sha'][:8] in comment['body'])
        if 'Commit' not in data and not re.search(r'\b(?=\d*[a-f])[0-9a-f]{7,40}\b', data.get('Branch', '').split('`')[-1]):
            new = re.search(r'\bnew commit\s+[`*]*([0-9a-f]{7,40})\b', comment['body'])
            if new:
                data['Commit'] = new[1]
        # "Commit: ID", or a numbered list of commits, each line with its ID first, or the ID on the line of the branch.
        said = data['Commit'].splitlines()[0] if 'Commit' in data else ' '.join(re.findall(r'(?m)^\d+\. `?([0-9a-f]{7,40})\b', comment['body'])) or data['Branch']
        branch, sha = data['Branch'].split()[0].strip('`,'), re.findall(r'\b[0-9a-f]{40}\b', said.lower())
        if not sha:  # short IDs, such as 6a96532d; a comment's number has no letter
            short = re.findall(r'\b(?=\d*[a-f])[0-9a-f]{7,12}\b', said.lower())
            sha = [json.loads(gh(f'repos/{repo}/commits/{x}'))['sha'] for x in dict.fromkeys(short)]
        if not sha:
            raise SystemExit(f"no commit ID in {said!r}")
        # Of several commits on the line, such as the one that it was built on, the one that holds all the others is meant.
        within = lambda one, other: json.loads(gh(f'repos/{repo}/compare/{one}...{other}'))['status'] in ('identical', 'ahead')
        sha = next((x for x in dict.fromkeys(sha) if all(within(other, x) for other in sha if other != x)), None)
        if not sha:
            raise SystemExit(f"none of the commits in {said!r} holds the others")
        head = json.loads(gh(f'repos/{repo}/branches/{branch}'))['commit']['sha']
        on_branch = json.loads(gh(f'repos/{repo}/compare/{sha}...{head}'))['status'] in ('identical', 'ahead')
        gap = json.loads(gh(f'repos/{repo}/compare/main...{sha}'))
        if not on_branch:
            raise SystemExit(f'{sha} is not on {branch}')
        who = next((e for e in state['enrolled'] if e['branch'] == branch), None)
        now = {'branch': branch, 'sha': sha, 'state': 'Submitted', 'next': 'Checks', 'comment': number,
               'base': gap['merge_base_commit']['sha']}
        if revises:
            ident, entry = revises, next(e for e in state['submissions'] if e['id'] == revises)
            if entry['branch'] != branch or entry['state'] == 'Merged':
                raise SystemExit(f"{revises} is {entry['state']!r} on {entry['branch']}")
            entry.update(now)
        else:
            ident = f"UPD-{len(state['submissions']) + 1:03d}"
            state['submissions'].append({
                'id': ident, 'area': who['area'] if who else '?', 'session': who['session'] if who else '?',
                'title': title or heading(comment['body']) or plain(data['What changes for the user'], 120), **now})
        state['waiting'] = [w for w in state['waiting'] if w['branch'] != branch]
        print(ident, branch, sha, f"starts from {gap['merge_base_commit']['sha'][:8]}, {gap['ahead_by']} commits, "
              f"{gap['behind_by']} behind main", '' if head == sha else f'| branch has moved on to {head[:8]}',
              '' if who else '| session has not enrolled')
    else:
        raise SystemExit(f'neither ENROLL nor SUBMIT, nor REVISE with an update named: {kind!r}')
    state['handled_comments'] = sorted(set(state['handled_comments']) | {number})
    save(state)


def inbox(state):
    page, rows = 1, []
    while True:
        batch = json.loads(gh(f"repos/{state['repo']}/issues/{state['issue']}/comments?per_page=100&page={page}"))
        rows += batch
        if len(batch) < 100:
            break
        page += 1
    handled = set(state['handled_comments'])
    for c in rows:
        if c['id'] in handled:
            continue
        trusted = c['user']['login'] == state['owner'] and c['author_association'] == 'OWNER'
        kind = parse(c['body'])[0]
        print(f"{c['id']}  {c['created_at']}  {'owner account' if trusted else 'IGNORE: ' + c['user']['login']}  {kind[:20]}")
        if trusted:
            print('\n'.join('    ' + x for x in c['body'].splitlines()) + '\n')


def main(argv):
    state = load()
    command = argv[0] if argv else 'render'
    if command == 'inbox':
        return inbox(state)
    if command == 'take':
        return take(state, int(argv[1]), ' '.join(argv[2:]))
    if command == 'revise':
        return take(state, int(argv[2]), '', argv[1])
    if command == 'handled':
        state['handled_comments'] = sorted(set(state['handled_comments']) | {int(x) for x in argv[1:]})
        return save(state)
    if command == 'publish':
        state['updated'] = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%d %H:%M UTC')
    page = render(state)
    PAGE.write_text(page, encoding='utf-8')
    MERGED.write_text('# Updates that are in `main`, newest first\n\n' + table(DONE, merged(state)) + '\n', encoding='utf-8')
    if command == 'publish':
        url = f"repos/{state['repo']}/issues/{state['issue']}"
        live = json.loads(gh(url))['body'] or ''
        if state['published'] and digest(live) != state['published']:
            raise SystemExit('The issue was edited outside this tool. Read it and fold the edit in first.')
        gh('-X', 'PATCH', url, '--input', '-', body=json.dumps({'body': page}))
        shown = json.loads(gh(url))['body']
        state['published'] = digest(shown)
        save(state)
        print('published', url, len(page), 'characters')
        # What sends the text can change it, such as links with a long part after the "#".
        for mine, theirs in itertools.zip_longest(*([x.rstrip() for x in text.splitlines() if x.strip()] for text in (page, shown)), fillvalue=''):
            if mine != theirs:
                at = next((i for i, (x, y) in enumerate(zip(mine, theirs)) if x != y), min(len(mine), len(theirs)))
                print('THE ISSUE SHOWS ANOTHER TEXT:', theirs[max(0, at - 60):at + 100])


if __name__ == '__main__':
    main(sys.argv[1:])
