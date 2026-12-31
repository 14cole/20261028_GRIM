#!/usr/bin/env python3
"""Merge approved updates into main, one merge commit each (or one for all that a commit brings along), pushed together.

    python merge.py UPD-002,UPD-003 TESTED_TREE          prepare and show the result
    python merge.py UPD-002,UPD-003 TESTED_TREE --push   then push it and record it on the board

TESTED_TREE is the tree checkout.py printed for the version that passed the checks. Nothing is pushed if the
result differs from it, if main has moved, or if an update is not Approved on the board. Never forces.
An update marked "alone" on the board is one commit, taken without the ones below it on its branch. "plus" names
corrections further up on the branch, taken without what lies between them and the update.
"""
import datetime
import pathlib
import re
import subprocess
import sys
import tempfile

import board

TRAILERS = """Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01YC27BySNZF5STHbhBWsmgS"""


def git(folder, *args):
    done = subprocess.run(['git', '-C', str(folder), *args], capture_output=True, text=True)
    if done.returncode:
        raise SystemExit(f"git {' '.join(args[:3])} failed: {done.stderr.strip() or done.stdout.strip()}")
    return done.stdout.strip()


def main(names, tested, push):
    state = board.load()
    known = {s['id']: s for s in state['submissions']}
    updates = [known[name] for name in names.split(',')]
    for update in updates:
        if update['state'] != 'Approved':
            raise SystemExit(f"{update['id']} is {update['state']!r}, not Approved")
    top = pathlib.Path(__file__).resolve().parent.parent
    git(top, 'fetch', '--quiet', 'origin', 'main', *sorted({u['branch'] for u in updates}))
    before = git(top, 'rev-parse', 'origin/main')
    if before != state['main']['sha']:
        raise SystemExit(f"main is {before}, the board says {state['main']['sha']}. Look at what changed first.")
    with tempfile.TemporaryDirectory() as parent:
        folder = pathlib.Path(parent) / 'main'
        git(top, 'worktree', 'add', '--detach', str(folder), before)
        try:
            waiting = list(updates)
            while waiting:
                update = waiting[0]
                git(folder, 'merge-base', '--is-ancestor', update['sha'], f"origin/{update['branch']}")
                sha = update['sha']
                # The other updates that this commit brings along share its merge commit.
                along = [other for other in waiting if other is update or not (update.get('alone') or other.get('alone')) and not
                         subprocess.run(['git', '-C', str(folder), 'merge-base', '--is-ancestor', other['sha'], sha]).returncode]
                if update.get('alone'):
                    here = git(folder, 'rev-parse', 'HEAD')
                    git(folder, 'cherry-pick', '-x', sha)
                    sha = git(folder, 'rev-parse', 'HEAD')
                    git(folder, 'reset', '--quiet', '--hard', here)
                if update.get('plus'):
                    here = git(folder, 'rev-parse', 'HEAD')
                    git(folder, 'checkout', '--quiet', '--detach', sha)
                    for correction in update['plus']:
                        git(folder, 'merge-base', '--is-ancestor', correction, f"origin/{update['branch']}")
                        git(folder, 'cherry-pick', '-x', correction)
                    sha = git(folder, 'rev-parse', 'HEAD')
                    git(folder, 'checkout', '--quiet', '--detach', here)
                titles = [re.sub(rf"^(Assembly, )?\d+ of \d+: |^{re.escape(one['area'])}: ", '', one['title']) for one in along]
                what = titles[0] if len(along) == 1 else f"{len(along)} updates that share a branch"
                listed = ''.join(f"- {one['id']}: {title}\n" for one, title in zip(along, titles)) if len(along) > 1 else ''
                git(folder, 'merge', '--quiet', '--no-ff', '-m', f"Merge {', '.join(one['id'] for one in along)}, {update['area']}: {what}\n\n"
                    f"{listed}{chr(10) if listed else ''}Reviewed on the integration board, #{state['issue']}.\n\n{TRAILERS}", sha)
                for one in along:
                    one['merge'] = git(folder, 'rev-parse', 'HEAD')
                    waiting.remove(one)
            tree = git(folder, 'rev-parse', 'HEAD^{tree}')
            print(git(folder, '--no-pager', 'log', '--first-parent', '--format=%h %B', f'{before}..HEAD'))
            print(git(folder, '--no-pager', 'diff', '--shortstat', before, 'HEAD'))
            if tree != tested:
                raise SystemExit(f'the result is tree {tree}, but {tested} was tested')
            if not push:
                return print('equal to the tested version; nothing was pushed')
            git(folder, 'push', 'origin', 'HEAD:refs/heads/main')
        finally:
            git(top, 'worktree', 'remove', '--force', str(folder))
    day = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%d')
    for update in updates:
        update.update(state='Merged', merged_on=day, next='')
    state['main']['sha'] = updates[-1]['merge']
    board.save(state)
    print('main is now', state['main']['sha'])


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], '--push' in sys.argv[3:])
