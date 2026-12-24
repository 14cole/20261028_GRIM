#!/usr/bin/env python3
"""Put one version of the suite into a new folder, for checking.

    python checkout.py FOLDER main                  main as the board records it
    python checkout.py FOLDER all                   main with every open update merged, in board order
    python checkout.py FOLDER UPD-001,UPD-004       main with these updates merged, in this order
    python checkout.py FOLDER main+a/b.diff         any of these with the committed patch reviews/a/b.diff

Merges happen only in FOLDER, a detached git worktree. No branch changes.
"""
import json
import pathlib
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
CLOSED = ('merged', 'withdrawn', 'replaced', 'returned', 'on hold')


def wanted(board, what):
    if what == 'main':
        return []
    if what == 'all':
        return [s for s in board['submissions'] if not s['state'].lower().startswith(CLOSED)]
    known = {s['id']: s for s in board['submissions']}
    return [known[name] for name in what.split(',')]


def main(folder, what):
    what, *patches = what.split('+')
    board = json.loads((HERE.parent / 'board.json').read_text(encoding='utf-8'))
    git = ['git', '-C', str(HERE), '-c', 'user.name=Orchestrator', '-c', 'user.email=orchestrator@example.com']
    subprocess.run([*git, 'worktree', 'add', '--detach', str(folder), board['main']['sha']], check=True)
    git[2] = str(folder)
    for update in wanted(board, what):
        print(f"merging {update['id']} {update['sha']}", flush=True)
        subprocess.run([*git, 'merge', '--quiet', '--no-ff', '-m', update['id'], update['sha']], check=True)
    for patch in patches:
        print(f'applying {patch}', flush=True)
        # Taken from the commit and applied to the index, so that Windows' line-ending conversion plays no part.
        text = subprocess.run(['git', '-C', str(HERE), 'show', f'HEAD:orchestration/reviews/{patch}'], check=True,
                              stdout=subprocess.PIPE).stdout
        subprocess.run([*git, 'apply', '--cached', '--whitespace=nowarn', '-'], input=text, check=True)
        subprocess.run([*git, 'commit', '--quiet', '-m', patch], check=True)
        subprocess.run([*git, 'reset', '--quiet', '--hard'], check=True)
    subprocess.run([*git, '--no-pager', 'log', '-1', '--format=tree %T'], check=True)


if __name__ == '__main__':
    main(pathlib.Path(sys.argv[1]).resolve(), sys.argv[2])
