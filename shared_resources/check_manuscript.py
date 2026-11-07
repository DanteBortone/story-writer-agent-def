#!/usr/bin/env python3
"""Check the manuscript the writer returns before it is committed.

    python3 shared_resources/check_manuscript.py <story folder> <returned file>

**On your Mac:** on the host, from this repository, with the file the writer sent back.
It prints one line per fault and exits 1 where it found any, so a returned manuscript
that fails it is not committed.

It compares the returned manuscript against the one the round was read at, which is the
committed `manuscript/known.md`, and against `findings_register.md`, which says which
passages the writer was asked to change. Four faults stop a manuscript:

* a paragraph that was there and is gone, which loses whatever it carried;
* a paragraph whose text changed although no accepted finding named it, which is the
  writer making a change nobody asked for;
* a paragraph code used twice, which makes every later locator ambiguous;
* a new paragraph carrying a code an earlier paragraph has already used.

A new paragraph with a code of its own, and a paragraph the register named and the
writer did not change, are both reported and neither is a fault: the first is how the
story grows, and the second is how the writer says a finding was rejected.
"""
import argparse
import pathlib
import re
import sys

CODE = re.compile(r"\*{0,2}\[([A-Za-z0-9]+-[A-Za-z0-9]+)\]\*{0,2}")


def paragraphs(text):
    """Every paragraph that carries a code, as code to text, in the order they appear,
    with the codes that appear more than once named separately."""
    found, order, twice = {}, [], []
    current = None
    for line in text.splitlines():
        match = CODE.search(line)
        if match:
            current = match.group(1)
            if current in found:
                twice.append(current)
            else:
                order.append(current)
                found[current] = []
            found[current].append(CODE.sub("", line).strip())
        elif current is not None:
            found[current].append(line.strip())
    return {c: " ".join(p).strip() for c, p in found.items()}, order, twice


def named_by(register):
    """The paragraph codes the register asked the writer to change, less the rows the
    user rejected: a rejected row is one the writer was told to leave alone."""
    asked = set()
    for line in register.splitlines():
        if not line.strip().startswith("| F-"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 9 or cells[8].upper() == "REJECTED":
            continue
        asked.add(cells[2])
    return asked


def check(before, after, asked):
    """Every fault, then everything worth saying that is not a fault."""
    old, old_order, old_twice = paragraphs(before)
    new, new_order, new_twice = paragraphs(after)
    faults, notes = [], []

    for code in old_twice + new_twice:
        faults.append(f"the code {code} is used by more than one paragraph")
    for code in old_order:
        if code not in new:
            faults.append(f"the paragraph {code} is gone from the returned manuscript")
    changed = [c for c in old_order if c in new and old[c] != new[c]]
    for code in changed:
        if code not in asked:
            faults.append(f"the paragraph {code} changed, and no accepted finding named it")

    added = [c for c in new_order if c not in old]
    for code in added:
        notes.append(f"the paragraph {code} is new")
    for code in sorted(asked):
        if code not in new:
            faults.append(f"the register names {code}, which the returned manuscript "
                          f"has not got")
        elif code not in changed:
            notes.append(f"the paragraph {code} was named by a finding and is unchanged")
    kept = [c for c in old_order if c in new]
    if kept != [c for c in new_order if c in old]:
        notes.append("the paragraphs come back in a different order")
    return faults, notes, len(old_order), len(new_order), len(changed)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("story")
    ap.add_argument("returned", help="the manuscript the writer sent back")
    ap.add_argument("--manuscript", default="manuscript/known.md",
                    help="the manuscript in the story that the round was read at")
    ap.add_argument("--register", default="findings_register.md")
    a = ap.parse_args(argv)

    story = pathlib.Path(a.story).resolve()
    before = story / a.manuscript
    register = story / a.register
    returned = pathlib.Path(a.returned).resolve()
    for path in (before, returned):
        if not path.is_file():
            sys.exit(f"check_manuscript: {path} is missing")
    asked = named_by(register.read_text()) if register.is_file() else set()
    if not asked:
        print(f"note: {register} names no accepted finding, so every change is unasked")

    faults, notes, old_n, new_n, changed = check(
        before.read_text(), returned.read_text(), asked)
    print(f"{old_n} paragraph(s) before, {new_n} after, {changed} changed, "
          f"{len(asked)} named by the register")
    for note in notes:
        print(f"  note:  {note}")
    for fault in faults:
        print(f"  FAULT: {fault}")
    if faults:
        print(f"\n{len(faults)} fault(s): send it back to the writer with this list, "
              f"and do not commit it")
        return 1
    print("\nno fault: this manuscript can be committed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
