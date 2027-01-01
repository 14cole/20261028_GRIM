"""Do the buttons and groups that GRIM's guides name in bold still exist? guide_names.py CHECKOUT

Takes every **bold** phrase of the guides, cuts paths such as "Geometry & Units → SENTRi El→GRIM" at the arrows that
stand between blanks, and prints each part that no text in the program has. Many bold phrases are no names of the
window, so the list wants a look.
"""
import ast
import collections
import pathlib
import re
import sys

root = pathlib.Path(sys.argv[1]).resolve()
said = set()
for path in [*root.glob("GRIM_Backend/**/*.py"), *root.glob("tools/**/*.py")]:
    if "tests" in path.parts:
        continue
    try:
        tree = ast.parse(path.read_text(encoding="utf-8-sig"))
    except SyntaxError:
        continue
    said |= {node.value for node in ast.walk(tree) if isinstance(node, ast.Constant) and isinstance(node.value, str)}
plain = lambda text: re.sub(r"[\s&]+", " ", re.sub(r"[….:,;]+$", "", text.replace("&&", "&").strip())).strip().lower()  # noqa: E731
known = "\n".join(plain(each) for each in said)
guides = [*root.glob("GRIM_Backend/docs/*.md"), *root.glob("GRIM_Backend/**/README.md"), *root.glob("tools/*/*.md"), root / "README.md"]
count = 0
for guide in sorted(set(guides)):
    if not guide.exists():
        continue
    text = guide.read_text(encoding="utf-8").replace("\r\n", "\n")
    text = re.sub(r"^```.*?^```|`[^`\n]*`", lambda code: re.sub(r"[^\n`]", "·", code[0]), text, flags=re.S | re.M)  # code can hold ** too
    missing = collections.OrderedDict()
    for hit in re.finditer(r"\*\*(.+?)\*\*", text, re.S):
        for part in re.split(r"\s(?:→|>|›)\s", re.sub(r"\s+", " ", hit[1])):
            count += 1
            name = plain(part.strip("`\"' "))
            if name and name not in known:
                missing.setdefault(part, []).append(text.count("\n", 0, hit.start()) + 1)
    if missing:
        print(f"== {guide.relative_to(root)}")
        for part, lines in missing.items():
            print(f"   {part[:110]}  (line {', '.join(map(str, lines[:6]))})")
print(f"=== {count} bold phrases looked up")
