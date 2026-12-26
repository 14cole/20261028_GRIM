#!/usr/bin/env python3
"""US English in a checkout: find other spellings, change them, and prove that only words changed.

    python us_english.py CHECKOUT                       every place, with its kind; ends with 1 if there is one
    python us_english.py CHECKOUT --change PATH...      change them in these files and folders of the checkout
    python us_english.py OLD NEW --proof                NEW is OLD with only such words changed; lists the changed names and texts

The owner decided on 2026-12-26: US English and a decimal point, nothing else.
"""
import ast
import collections
import io
import pathlib
import re
import sys
import tokenize

WORDS = dict(pair.split(':') for pair in """
acknowledgement:acknowledgment acknowledgements:acknowledgments afterwards:afterward aluminium:aluminum analogue:analog
analyse:analyze analysed:analyzed analyser:analyzer analysing:analyzing artefact:artifact artefacts:artifacts armour:armor
behaviour:behavior behaviours:behaviors cancellable:cancelable cancelled:canceled cancelling:canceling catalogue:catalog
centerd:centered centimetre:centimeter centimetres:centimeters centre:center centred:centered centres:centers centring:centering
colour:color coloured:colored colours:colors colouring:coloring dialled:dialed disc:disk discs:disks
discretise:discretize discretised:discretized discretisation:discretization downwards:downward
enrol:enroll enrols:enrolls enrolment:enrollment favour:favor favoured:favored favours:favors fibre:fiber fibres:fibers
fulfil:fulfill grey:gray greyed:grayed greys:grays honour:honor honours:honors initialise:initialize initialised:initialized
inwards:inward kilometre:kilometer kilometres:kilometers labelled:labeled labelling:labeling licence:license litre:liter litres:liters
materialise:materialize materialised:materialized materialising:materializing maximise:maximize metre:meter metres:meters
micrometre:micrometer micrometres:micrometers millimetre:millimeter millimetres:millimeters minimise:minimize
modelled:modeled modelling:modeling mould:mold nanometre:nanometer nanometres:nanometers neighbour:neighbor
neighbourhood:neighborhood neighbouring:neighboring neighbours:neighbors normalise:normalize normalised:normalized
normalises:normalizes normalising:normalizing normalisation:normalization onwards:onward optimise:optimize optimised:optimized
optimisation:optimization organise:organize organised:organized outwards:outward parametrise:parametrize parametrised:parametrized
polarisation:polarization polarisations:polarizations polarise:polarize polarised:polarized polarises:polarizes
programme:program programmes:programs rationalise:rationalize rationalised:rationalized recentred:recentered recognise:recognize
recognised:recognized recognises:recognizes relabelled:relabeled rumour:rumor signalled:signaled signalling:signaling
specialise:specialize specialised:specialized stabilise:stabilize stabilised:stabilized summarise:summarize summarised:summarized
summarises:summarizes sulphur:sulfur symmetrise:symmetrize symmetrised:symmetrized synchronise:synchronize synchronised:synchronized
towards:toward travelled:traveled travelling:traveling unlabelled:unlabeled unrecognised:unrecognized upwards:upward
utilise:utilize vapour:vapor vectorise:vectorize vectorised:vectorized visualise:visualize visualisation:visualization whilst:while
aerofoil:airfoil aerofoils:airfoils aeroplane:airplane aeroplanes:airplanes anticlockwise:counterclockwise backwards:backward fulfilment:fulfillment
instalment:installment judgement:judgment manoeuvre:maneuver moulded:molded queueing:queuing sceptical:skeptical skilful:skillful tyre:tire tyres:tires
""".split())
# British uses of words that US English has too. They are only reported, because a plot's axis has ticks and "round" is also a shape.
PHRASES = re.compile(r'\b[Uu]ntick\w*|\bticked\b|\b[Tt]ick (?=(?:an?|the|others|both|all|it)\b|\*\*|[A-Z])|\bany more\b|\b(?:way|all) round\b(?! (?:body|bodies|shape))|\bstraight away\b'
                     r'|\bIn brackets\b|\baerial\b|\binbuilt\b|\bnought\b|\bwindscreen\b|\bundercarriage\b|\btailplane\b')
SPLIT = re.compile(r'[A-Z]+(?![a-z])|[A-Z]?[a-z]+')
TEXT = {'.py', '.md', '.txt', '.bat', '.cmd', '.ps1', '.sh', '.json', '.toml', '.cfg', '.ini', '.yml', '.yaml', '.geo', '.csv', '.qss', '.html'}

# Python's own word for a stopped job (concurrent.futures), used for names and for the keys of messages inside the program.
KEEP_NAMES = {'cancelled'}
# Written into saved files, or accepted from files that others wrote.
KEEP_TEXTS = {'distance_scale_per_metre', 'boundary_tolerance_metres', 'display_units_per_metre', 'BOUNDARY_TOLERANCE_METRES',
              'metre', 'metres', 'polarisation', 'phase centre', 'centre', 'fibre', 'cancelled'}


def american(text):
    def one(found):
        word = found.group()
        new = WORDS.get(word.lower())
        if new is None:
            return word
        return new.upper() if word.isupper() and len(word) > 1 else new.capitalize() if word[0].isupper() else new
    return SPLIT.sub(one, text)


def name_of(text):
    """The US form of a name in the code; names with Python's own word and names of saved values stay."""
    if text in KEEP_TEXTS or KEEP_NAMES & {word.lower() for word in SPLIT.findall(text)}:
        return text
    return american(text)


def string_of(text):
    """The US form of a string. One that is only a kept key stays."""
    inner = re.sub(r'^[A-Za-z]*("""|\'\'\'|"|\')|("""|\'\'\'|"|\')$', '', text)
    return text if inner in KEEP_TEXTS else american(text)


def parts(text):
    """(kind, start, end, old, new) of every comment, string and name of Python code that has such a word."""
    lines = list(io.StringIO(text, newline=''))
    starts = [0]
    for line in lines:
        starts.append(starts[-1] + len(line))
    documented = set()
    for node in ast.walk(ast.parse(text)):
        body = getattr(node, 'body', None)
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)) and body and isinstance(body[0], ast.Expr) \
                and isinstance(body[0].value, ast.Constant) and isinstance(body[0].value.value, str):
            documented.add((body[0].value.lineno, body[0].value.col_offset))
    feed = iter(lines)
    for token in tokenize.generate_tokens(lambda: next(feed, '')):
        kind = {tokenize.COMMENT: 'comment', tokenize.STRING: 'text', tokenize.NAME: 'name'}.get(token.type)
        if tokenize.tok_name[token.type] == 'FSTRING_MIDDLE':
            kind = 'text'
        if kind is None:
            continue
        start, end = (starts[row - 1] + column for row, column in (token.start, token.end))
        old = text[start:end]
        new = {'comment': american, 'text': string_of, 'name': name_of}[kind](old)
        if new != old:
            yield 'docstring' if token.start in documented else kind, start, end, old, new


def changed(path, text):
    if path.suffix != '.py':
        return american(text)
    for _, start, end, _, new in reversed(list(parts(text))):
        text = text[:start] + new + text[end:]
    return text


def read(path):
    with open(path, encoding='utf-8', newline='') as source:
        return source.read()


def files(top, wanted=('.',)):
    # Files whose checksum is written down stay byte for byte. (So does the C source of GHOST's library, which TEXT leaves out.)
    sealed = {listed.parent / line.split(maxsplit=1)[1].strip() for listed in top.rglob('SHA256SUMS') for line in read(listed).splitlines() if line.strip()}
    for name in wanted:
        place = top / name
        for path in sorted(place.rglob('*')) if place.is_dir() else [place]:
            if path.is_file() and path.suffix.lower() in TEXT and path.name != pathlib.Path(__file__).name and path not in sealed \
                    and '.git' not in path.parts and '__pycache__' not in path.parts:
                yield path


def look(top):
    count = collections.Counter()
    for path in files(top):
        try:
            text = read(path)
            found = list(parts(text)) if path.suffix == '.py' else []
        except (UnicodeDecodeError, SyntaxError):
            continue
        rows = [(kind, text.count('\n', 0, start) + 1, old, new) for kind, start, _, old, new in found]
        if path.suffix != '.py':
            rows = [('document', number, line.strip(), american(line.strip())) for number, line in enumerate(text.splitlines(), 1) if american(line) != line]
        rows += [('phrase', number, line, '') for number, line in enumerate(text.splitlines(), 1) if PHRASES.search(line)]
        if path.suffix == '.py':                                        # the same inside names, as in the_short_way_round
            for number, line in enumerate(text.splitlines(), 1):
                rows += [('phrase', number, spoken, '') for spoken in (' '.join(SPLIT.findall(name)).lower() for name in re.findall(r'\w*[a-z]_[a-z]\w*', line))
                         if PHRASES.search(spoken)]
        for kind, number, old, new in rows:
            words = [found.group() for found in PHRASES.finditer(old)] if kind == 'phrase' else \
                sorted({word for word in SPLIT.findall(old) if american(word) != word})
            count[kind] += 1
            print(f'{kind:10} {path.relative_to(top)}:{number}  {", ".join(words)}')
    print(dict(count))
    return sum(count.values())


def proof(old_top, new_top):
    old_files, new_files = ({str(path.relative_to(top)): path for path in top.rglob('*') if path.is_file() and '.git' not in path.parts
                             and '__pycache__' not in path.parts} for top in (old_top, new_top))
    bad, names, texts, count = [], collections.Counter(), [], collections.Counter()
    bad += [f'only in one of them: {name}' for name in sorted(old_files.keys() ^ new_files.keys())]
    for name in sorted(old_files.keys() & new_files.keys()):
        before, after = old_files[name].read_bytes(), new_files[name].read_bytes()
        if before == after:
            continue
        count['files'] += 1
        before, after = before.decode('utf-8'), after.decode('utf-8')
        words_before, words_after = SPLIT.findall(before), SPLIT.findall(after)
        # 1. Between the words nothing changed, 2. a changed word is the US form of the old one.
        if SPLIT.sub('\0', before) != SPLIT.sub('\0', after) or len(words_before) != len(words_after):
            bad.append(f'more than words changed: {name}')
            continue
        for one, other in zip(words_before, words_after):
            if one != other:
                count['words'] += 1
                if american(one) != other:
                    bad.append(f'{name}: {one} -> {other}')
        if not name.endswith('.py'):
            continue
        # 3. The program is the same, apart from the listed names and texts.
        shape = [[(type(node).__name__, getattr(node, 'lineno', 0)) for node in ast.walk(ast.parse(text))] for text in (before, after)]
        if shape[0] != shape[1]:
            bad.append(f'the program differs: {name}')
        for kind, start, _, old, new in parts(before):
            if kind == 'name':
                names[old, new] += 1
            elif kind == 'text':
                texts.append(f'{name}:{before.count(chr(10), 0, start) + 1}  {old[:150]!r}')
    print(dict(count))
    print('names:', *(f'  {one} -> {other} ({times})' for (one, other), times in sorted(names.items())), sep='\n')
    print('texts:', *('  ' + text for text in texts), sep='\n')
    print('NOT ONLY WORDS:' if bad else 'only words changed', *bad, sep='\n')
    return len(bad)


if __name__ == '__main__':
    top = pathlib.Path(sys.argv[1]).resolve()
    if '--proof' in sys.argv:
        sys.exit(1 if proof(top, pathlib.Path(sys.argv[2]).resolve()) else 0)
    if '--change' in sys.argv:
        for path in files(top, sys.argv[sys.argv.index('--change') + 1:]):
            before = read(path)
            after = changed(path, before)
            if after != before:
                with open(path, 'w', encoding='utf-8', newline='') as target:
                    target.write(after)
                print(path.relative_to(top))
        sys.exit()
    sys.exit(1 if look(top) else 0)
