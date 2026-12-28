"""UPD-186: the folders of the parts list by themselves (no window), against a plain tree.

    PYTHONPATH=CHECKOUT python folder_tree.py [SEED] [STEPS]

Folders are added, moved, renamed and removed, and parts put into them, with only four names so that equal names meet often. After each
step: the same folders, the same parts in each, every part in one folder at most, and what is written into a vehicle's file reads back.
"""
import json
import random
import sys

from GRIM_Backend.assembly.folders import PartFolders, inside

rng = random.Random(int(sys.argv[1]) if len(sys.argv) > 1 else 1)
steps = int(sys.argv[2]) if len(sys.argv) > 2 else 20000
NAMES = ['A', 'B', 'a', 'Size 2']
PARTS = [('point', name) for name in 'pqrs'] + [('line', 'p'), ('piece', 'x'), ('ring', 'x')]


class Tree:
    """A folder with the folders and parts in it."""

    def __init__(self, name=''):
        self.name, self.folders, self.parts = name, [], []

    def find(self, path):
        here = self
        for name in path:
            here = next(each for each in here.folders if each.name == name)
        return here

    def free(self, name):
        used, unique, number = {each.name.casefold() for each in self.folders}, name, 2
        while unique.casefold() in used:
            unique, number = f'{name} {number}', number + 1
        return unique

    def as_dict(self, outer=()):
        found = {}
        for each in self.folders:
            place = (*outer, each.name)
            found[place] = sorted(each.parts)
            found.update(each.as_dict(place))
        return found


def told(folders):
    return {place: sorted(parts) for place, parts in folders.parts.items()}


wrong, seen = 0, set()
folders, tree, story = PartFolders(), Tree(), []
for step in range(steps):
    places = folders.all()
    kind = rng.choice(['add', 'add', 'put', 'put', 'move', 'move', 'rename', 'remove', 'remove', 'part', 'gone'])
    if kind == 'add' and len(places) < 9:
        outer = rng.choice([(), *places])
        name = folders.free_name(rng.choice(NAMES), outer)
        story.append(f'add {(*outer, name)}')
        folders.add((*outer, name))
        tree.find(outer).folders.append(Tree(name))
    elif kind == 'put':
        outer, some = rng.choice([(), *places]), rng.sample(PARTS, rng.randint(1, 3))
        story.append(f'put {some} in {outer}')
        folders.put(some, outer)
        def take(here):
            here.parts = [part for part in here.parts if part not in some]
            for each in here.folders:
                take(each)
        take(tree)
        if outer:
            tree.find(outer).parts += some
    elif kind == 'move' and places:
        what, to = rng.choice(places), rng.choice([(), *places])
        if inside(to, what) or what[:-1] == to:
            continue
        now = (*to, folders.free_name(what[-1], to))
        story.append(f'move {what} to {now}')
        folders.move(what, now)
        home, own, goal = tree.find(what[:-1]), tree.find(what), tree.find(to)
        home.folders.remove(own)
        own.name = goal.free(own.name)
        goal.folders.append(own)
    elif kind == 'rename' and places:
        what, name = rng.choice(places), rng.choice(NAMES + ['other'])
        if name.casefold() in {each[-1].casefold() for each in folders.names(what[:-1]) if each != what}:
            continue
        story.append(f'rename {what} to {name}')
        folders.move(what, (*what[:-1], name))
        tree.find(what).name = name
    elif kind == 'remove' and places:
        what = rng.choice(places)
        story.append(f'remove {what}')
        folders.remove(what)
        home, own = tree.find(what[:-1]), tree.find(what)
        home.folders.remove(own)
        if what[:-1]:
            home.parts += own.parts
        for each in sorted(own.folders, key=lambda each: PartFolders({(each.name,): []}).names() and __import__(
                'GRIM_Backend.assembly.folders', fromlist=['_in_order'])._in_order(each.name)):
            each.name = home.free(each.name)
            home.folders.append(each)
    elif kind == 'part':
        before, now = rng.sample(PARTS, 2)
        if any(now in parts for parts in folders.parts.values()):
            continue
        story.append(f'part {before} is {now}')
        folders.rename_part(before, now)
        def called(here):
            here.parts = [now if part == before else part for part in here.parts]
            for each in here.folders:
                called(each)
        called(tree)
    else:
        continue
    same = told(folders) == tree.as_dict()
    held = [part for parts in folders.parts.values() for part in parts]
    back = PartFolders.read(json.loads(json.dumps(folders.saved())))
    if not same or len(held) != len(set(held)) or told(back) != told(folders):
        if story[-1].split()[0] not in seen or wrong < 3:
            seen.add(story[-1].split()[0])
            print(f'WRONG after step {step}: {story[-1]}\n   before that: {before_}\n   is          {told(folders)}\n   should be   {tree.as_dict()}')
        wrong += 1
        folders, tree, story = PartFolders(), Tree(), []
    before_ = told(folders)
print(f'=== {steps} steps, {wrong} WRONG')
