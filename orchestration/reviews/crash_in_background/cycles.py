"""Which Qt objects of GRIM can only be freed by Python's garbage collector?

    cycles.py CHECKOUT [SEED] [SECONDS] [TAB]

The collector runs in whatever thread happens to fill its counter, also in one that loads a file. If it frees a widget there, the program can end with an
access violation. This uses GRIM at random (../../checks/random_use.py) with the collector switched off, collects by hand in the main thread from time to
time, and lists every Qt object that was found in a reference cycle, or hanging on one: its class, whether Python would delete the C++ object, and what
holds it. Also what else runs foreign code when it is freed: weak references with a callback, __del__ methods, and types written in C.
"""
import collections
import gc
import os
import sys
import tempfile
import threading
import weakref
from pathlib import Path

HERE = Path(__file__).resolve().parent
CHECKS = HERE.parent.parent / 'checks'
tree, seed, seconds, tab = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else '1', sys.argv[3] if len(sys.argv) > 3 else '50', sys.argv[4:5]
sys.path.insert(0, str(CHECKS))
os.chdir(CHECKS)
gc.disable()
import shiboken6

calls, seen, ways, rounds, others = [0], collections.Counter(), {}, [0], collections.Counter()
ORDINARY = {'builtins', 'types', 'functools', 'itertools', 'collections', '_thread', 'operator', '_operator', 're', '_abc'}


def name(thing):
    kind = type(thing)
    return f'{kind.__module__.split(".")[-1]}.{kind.__qualname__}'


def holder(thing, inside):
    """What in the garbage refers to it: 'class.attribute' where that can be told."""
    said = []
    for other in gc.get_referrers(thing):
        if id(other) not in inside or other is thing:
            continue
        if isinstance(other, dict):
            keys = [str(k) for k, v in other.items() if v is thing][:1]
            owner = [name(o) for o in gc.get_referrers(other) if id(o) in inside and getattr(o, '__dict__', None) is other][:1]
            said.append(f"{(owner or ['dict'])[0]}.{(keys or ['?'])[0]}")
        elif type(other).__name__ == 'cell':
            said.append('closure of ' + ', '.join(getattr(f, '__qualname__', '?') for t in gc.get_referrers(other) if isinstance(t, tuple) for f in gc.get_referrers(t) if callable(f))[:120])
        elif type(other).__name__ == 'frame':
            said.append(f'frame {other.f_code.co_qualname}')
        elif type(other).__name__ in ('method', 'builtin_function_or_method'):
            said.append(f'bound method {getattr(other, "__qualname__", "?")}')
        else:
            said.append(name(other))
    return sorted(set(said))


def look():
    """Collect by hand in the main thread, with everything kept that would be freed."""
    rounds[0] += 1
    gc.set_debug(gc.DEBUG_SAVEALL)
    gc.collect()
    gc.set_debug(0)
    found = list(gc.garbage)
    gc.garbage.clear()
    inside = {id(x) for x in found}
    for thing in found:
        kind = type(thing)
        for ref in weakref.getweakrefs(thing) if kind.__weakrefoffset__ else ():
            if ref.__callback__ is not None:
                back = ref.__callback__
                others[f"weak reference to {name(thing)} calls {getattr(back, '__module__', None)}.{getattr(back, '__qualname__', type(back).__name__)}"] += 1
        if getattr(kind, '__del__', None):
            others[f'{name(thing)} has __del__'] += 1
        if not isinstance(thing, type) and kind.__module__ not in ORDINARY and not isinstance(thing, shiboken6.Shiboken.Object) and not any('__module__' in k.__dict__ and '__dict__' in k.__dict__ for k in kind.__mro__[:-1]):
            others[f'type written in C: {kind.__module__}.{kind.__qualname__}'] += 1
        if isinstance(thing, type) and issubclass(thing, shiboken6.Shiboken.Object):
            key = (f'the class {thing.__module__}.{thing.__qualname__}', 'made while GRIM runs')
            seen[key] += 1; ways[key] = {' < '.join(b.__name__ for b in thing.__mro__[1:4])}
        elif isinstance(thing, shiboken6.Shiboken.Object):
            try:
                valid = shiboken6.isValid(thing); own = valid and shiboken6.ownedByPython(thing)
            except Exception:
                valid = own = None
            key = (name(thing), 'Python deletes it' if own else 'owned by Qt' if valid else 'already deleted')
            seen[key] += 1
            if key not in ways or len(ways[key]) < 3:
                ways.setdefault(key, set()).add(' | '.join(holder(thing, inside))[:420] or 'nothing in the garbage')
    del found, inside
    gc.collect()


def watch():
    calls[0] += 1
    if calls[0] % 60 == 0 and threading.current_thread() is threading.main_thread():
        look()


def report():
    look()
    print(f'\n{rounds[0]} collections by hand')
    for (kind, fate), count in seen.most_common():
        print(f'{count:6d}x {kind}, {fate}')
        for way in ways[kind, fate]:
            print(f'          held by {way}' if not kind.startswith('the class') else f'          {way}')
    print('--- what else runs foreign code when it is freed')
    for what, count in others.most_common(60):
        print(f'{count:6d}x {what}')
    sys.stdout.flush()


out = tempfile.mkdtemp()
os.environ['RANDOM_USE_INSIDE'] = os.path.join(out, 'actions.txt')              # stay in this process
sys.argv = ['random_use.py', tree, out, seed, seconds, *tab]
text = (CHECKS / 'random_use.py').read_text(encoding='utf-8')
assert text.count('def settle(rounds=6):\n') == 1 and text.count('leave(1 if found else 0)') == 1
text = text.replace('def settle(rounds=6):\n', 'def settle(rounds=6):\n    watch()\n').replace('leave(1 if found else 0)', 'report(); leave(1 if found else 0)')
exec(compile(text, str(CHECKS / 'random_use.py'), 'exec'), dict(globals(), __name__='__main__', __file__=str(CHECKS / 'random_use.py')))
