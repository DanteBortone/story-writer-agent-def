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

Two absences and one change are reported and are not faults. A paragraph the register
asked to have removed is gone because it was asked for, which an auditor says by
writing `remove` as the first word of the change it proposes. A paragraph that changed
to carry words the author's locked table quotes changed the way the author wrote down,
and a row in that table carries the force of an `exact` mark. A new paragraph with a
code of its own, and a paragraph the register named and the writer did not change, are
reported for the same reason: the first is how the story grows, and the second is how
the writer says a finding was rejected.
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


def removals_in(register):
    """The paragraph codes the register asked the writer to take out.

    An auditor whose proposed change is to remove a paragraph writes `remove` as the
    first word of that change (`STO-F06`), so the signal is a word in a known place
    rather than a reading of a sentence. The absence of such a paragraph is then what
    the register asked for, and reporting it as a fault made the author ignore the whole
    list."""
    out = set()
    for line in register.splitlines():
        if not line.strip().startswith("| F-"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 9 or cells[8].upper() == "REJECTED":
            continue
        proposed = cells[5]
        if "Proposed:" in proposed:
            proposed = proposed.split("Proposed:", 1)[1]
        if proposed.strip().lower().startswith("remove"):
            out.add(cells[2])
    return out


LOCKED_QUOTE = re.compile(r'"([^"]{8,})"')


def locked_words(decisions):
    """Every run of words the author's locked table quotes.

    A row there carries the force of an `exact` mark (`STO-W04`), and where it quotes
    the words, those words are the author's record of what the passage must say. A
    paragraph that changed to carry one of them changed the way the author wrote down,
    which is as asked for as a change a finding named."""
    out, inside = set(), False
    for line in decisions.splitlines():
        if line.startswith("## "):
            inside = "lock" in line.lower()
            continue
        if inside and line.strip().startswith("|"):
            out.update(m.group(1).strip() for m in LOCKED_QUOTE.finditer(line))
    return {q for q in out if q}


def check(before, after, asked, removals=frozenset(), locked=frozenset()):
    """Every fault, then everything worth saying that is not a fault."""
    old, old_order, old_twice = paragraphs(before)
    new, new_order, new_twice = paragraphs(after)
    faults, notes = [], []

    for code in old_twice + new_twice:
        faults.append(f"the code {code} is used by more than one paragraph")
    for code in old_order:
        if code not in new:
            if code in removals:
                notes.append(f"the paragraph {code} is gone, which the register asked for")
            else:
                faults.append(f"the paragraph {code} is gone from the returned manuscript")
    changed = [c for c in old_order if c in new and old[c] != new[c]]
    for code in changed:
        if code in asked:
            continue
        brought = [q for q in locked if q in new[code] and q not in old[code]]
        if brought:
            notes.append(f"the paragraph {code} changed to carry what the author locked: "
                         f"\u201c{brought[0]}\u201d")
        else:
            faults.append(f"the paragraph {code} changed, and no accepted finding named it")

    added = [c for c in new_order if c not in old]
    for code in added:
        notes.append(f"the paragraph {code} is new")
    for code in sorted(asked):
        if code not in new:
            if code in removals:
                continue          # already said, as the removal the register asked for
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
    ap.add_argument("--decisions", default="decisions/author_decisions.md",
                    help="the author's own file, whose locked table says what a passage "
                         "must say")
    a = ap.parse_args(argv)

    story = pathlib.Path(a.story).resolve()
    before = story / a.manuscript
    register = story / a.register
    returned = pathlib.Path(a.returned).resolve()
    for path in (before, returned):
        if not path.is_file():
            sys.exit(f"check_manuscript: {path} is missing")
    text = register.read_text() if register.is_file() else ""
    asked = named_by(text) if text else set()
    removals = removals_in(text) if text else set()
    if not asked:
        print(f"note: {register} names no accepted finding, so every change is unasked")
    decisions = story / a.decisions
    locked = locked_words(decisions.read_text()) if decisions.is_file() else set()

    faults, notes, old_n, new_n, changed = check(
        before.read_text(), returned.read_text(), asked, removals, locked)
    print(f"{old_n} paragraph(s) before, {new_n} after, {changed} changed, "
          f"{len(asked)} named by the register, {len(removals)} of them to remove, "
          f"{len(locked)} passage(s) the author locked word for word")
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
