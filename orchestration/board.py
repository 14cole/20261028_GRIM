#!/usr/bin/env python3
"""Keep the integration board (a GitHub issue) in step with board.json.

  board.py inbox            list enrolments and submissions not handled yet
  board.py handled ID...    mark comment IDs as handled
  board.py render           write BOARD.md from board.json
  board.py publish          render, then update the issue

Only the orchestrator edits the issue text. publish refuses to overwrite an
issue that somebody changed since the last publish.
"""
import datetime
import hashlib
import json
import pathlib
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
STATE = HERE / 'board.json'
PAGE = HERE / 'BOARD.md'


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


def render(state):
    text = (HERE / 'board_template.md').read_text(encoding='utf-8')
    subs = table(['ID', 'Update', 'Commit', 'State', 'Next'], [
        [s['id'], f"**{s['area']}** · {s['title']}", commit(state, s['sha']), s['state'], s['next']]
        for s in state['submissions'] if s['state'] not in ('Merged', 'Withdrawn')])
    done = table(['ID', 'Update', 'Merged as', 'Date'], [
        [s['id'], f"**{s['area']}** · {s['title']}", commit(state, s['merge']), s['merged_on']]
        for s in state['submissions'] if s['state'] == 'Merged'])
    enrolled = table(['Session', 'Area', 'Branch', 'Working on'], [
        [e['session'], e['area'], f"`{e['branch']}`", e['doing']] for e in state['enrolled']])
    seen = table(['Area', 'Branch and latest commit', 'Overlap to watch'], [
        [f"**{w['area']}**", f"`{w['branch']}` {commit(state, w['sha'])}", w['overlap']] for w in state['waiting']])
    parts = {
        'MAIN': commit(state, state['main']['sha']),
        'CHECKS': state['main']['checks'],
        'UPDATED': state['updated'],
        'OWNER_QUESTIONS': '\n'.join(f'- {q}' for q in state['owner_questions']) or 'None.',
        'SUBMISSIONS': subs or 'None in progress.',
        'MERGED': ('## Merged\n\n' + done + '\n\n') if done else '',
        'ENROLLED': enrolled or 'Nobody yet.',
        'WAITING': seen or 'None.',
        'SESSION': state['orchestrator'],
        'ISSUE': str(state['issue'] or 'NUMBER'),
        'REPO': state['repo'],
    }
    for key, value in parts.items():
        text = text.replace('{{' + key + '}}', value)
    assert '{{' not in text, 'unfilled placeholder in board_template.md'
    return text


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
        first = next((x.strip(' *#`') for x in c['body'].splitlines() if x.strip()), '')
        print(f"{c['id']}  {c['created_at']}  {'owner account' if trusted else 'IGNORE: ' + c['user']['login']}  {first[:80]}")
        if trusted:
            print('\n'.join('    ' + x for x in c['body'].splitlines()) + '\n')


def main(argv):
    state = load()
    command = argv[0] if argv else 'render'
    if command == 'inbox':
        return inbox(state)
    if command == 'handled':
        state['handled_comments'] = sorted(set(state['handled_comments']) | {int(x) for x in argv[1:]})
        return save(state)
    if command == 'publish':
        state['updated'] = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%d %H:%M UTC')
    page = render(state)
    PAGE.write_text(page, encoding='utf-8')
    if command == 'publish':
        url = f"repos/{state['repo']}/issues/{state['issue']}"
        live = json.loads(gh(url))['body'] or ''
        if state['published'] and digest(live) != state['published']:
            raise SystemExit('The issue was edited outside this tool. Read it and fold the edit in first.')
        gh('-X', 'PATCH', url, '--input', '-', body=json.dumps({'body': page}))
        state['published'] = digest(json.loads(gh(url))['body'])
        save(state)
        print('published', url, len(page), 'characters')


if __name__ == '__main__':
    main(sys.argv[1:])
