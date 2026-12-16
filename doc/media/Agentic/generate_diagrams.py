"""Generate the Agentic class diagrams from the single source classes.mmd.

Every class of classes.mmd is tagged with a classDef (class Name:::group). The
script renders:

  classes.png          every class
  classes_base.png     only the classes of the base group
  classes_<group>.png  the base classes plus the classes of one other group

In a group view, a class of another non-base group that is directly related to
a class of the shown group is drawn as a stub: its name, its <<abstract>>
annotation if any, and its colour, without members. Relations between a base
class and a group that is not shown are omitted, so that base does not pull
every group into every view.

The groups are read from the classDef lines, so a new classDef yields a new
image without changes to this script. Rendering requires mermaid-cli (mmdc) on
PATH. Usage: python generate_diagrams.py
"""

import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCE = HERE / "classes.mmd"
BASE = "base"
WIDTH, HEIGHT = "2800", "2200"

CLASS_RE = re.compile(r"^\s*class\s+(\w+):::(\w+)\s*(\{)?\s*$")
CLASSDEF_RE = re.compile(r"^\s*classDef\s+(\w+)\s")
RELATION_RE = re.compile(
    r'^\s*(\w+)\s*(?:"[^"]*"\s*)?'
    r"(?:<\|--|--\|>|<\|\.\.|\.\.\|>|\*--|--\*|o--|--o|-->|<--|\.\.>|<\.\.|--|\.\.)"
    r'\s*(?:"[^"]*"\s*)?(\w+)'
)


def parse(text):
    """Split the source into an ordered list of (kind, payload, lines) entries."""
    entries, groups, classes = [], [], {}
    lines = text.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        m = CLASS_RE.match(line)
        if m:
            name, group = m.group(1), m.group(2)
            block = [line]
            if m.group(3):
                while not lines[i].strip() == "}":
                    i += 1
                    block.append(lines[i])
            classes[name] = {
                "group": group,
                "abstract": any("<<abstract>>" in l for l in block),
            }
            entries.append(("class", name, block))
        elif CLASSDEF_RE.match(line):
            groups.append(CLASSDEF_RE.match(line).group(1))
            entries.append(("other", None, [line]))
        elif RELATION_RE.match(line) and not line.strip().startswith(("classDiagram", "direction")):
            r = RELATION_RE.match(line)
            entries.append(("relation", (r.group(1), r.group(2)), [line]))
        else:
            entries.append(("other", None, [line]))
        i += 1
    for name, info in classes.items():
        if info["group"] not in groups:
            sys.exit(f"class {name} uses undefined classDef {info['group']}")
    return entries, groups, classes


def view(entries, classes, group):
    """Return the Mermaid source of the base classes plus those of group (None: base only)."""
    shown = {n for n, c in classes.items() if c["group"] in (BASE, group)}
    stubs = set()
    if group is not None:
        for kind, ends, _ in entries:
            if kind != "relation":
                continue
            a, b = ends
            for x, y in ((a, b), (b, a)):
                if classes[x]["group"] == group and y not in shown:
                    if classes[y]["group"] != BASE:
                        stubs.add(y)

    def kept(a, b):
        if a in shown and b in shown:
            return True
        # a stub is linked only to classes of the shown group
        for x, y in ((a, b), (b, a)):
            if x in stubs and classes[y]["group"] == group:
                return True
        return False

    out = []
    for kind, payload, block in entries:
        if kind == "class":
            if payload in shown:
                out.extend(block)
            elif payload in stubs:
                info = classes[payload]
                indent = re.match(r"\s*", block[0]).group(0)
                if info["abstract"]:
                    out += [f"{indent}class {payload}:::{info['group']} {{",
                            f"{indent}    <<abstract>>", f"{indent}}}"]
                else:
                    out.append(f"{indent}class {payload}:::{info['group']}")
        elif kind == "relation":
            if kept(*payload):
                out.extend(block)
        else:
            out.extend(block)
    # collapse runs of blank lines left by dropped entries
    text = re.sub(r"\n\s*\n(\s*\n)+", "\n\n", "\n".join(out))
    return text + "\n"


def render(mmdc, source_text, target, workdir):
    src = workdir / (target.stem + ".mmd")
    png = workdir / target.name
    src.write_text(source_text, encoding="utf-8")
    subprocess.run(
        [mmdc, "-q", "-i", str(src), "-o", str(png), "--width", WIDTH, "--height", HEIGHT],
        check=True,
    )
    # rendered aside and copied, because writing in place can fail on a locked file
    shutil.copyfile(png, target)
    print(f"generated {target.relative_to(HERE)}")


def main():
    mmdc = shutil.which("mmdc")
    if mmdc is None:
        sys.exit("mmdc (mermaid-cli) not found on PATH")
    text = SOURCE.read_text(encoding="utf-8")
    entries, groups, classes = parse(text)
    if BASE not in groups:
        sys.exit(f"classes.mmd defines no classDef {BASE}")
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        render(mmdc, text, HERE / "classes.png", work)
        render(mmdc, view(entries, classes, None), HERE / f"classes_{BASE}.png", work)
        for group in groups:
            if group != BASE:
                render(mmdc, view(entries, classes, group), HERE / f"classes_{group}.png", work)


if __name__ == "__main__":
    main()
