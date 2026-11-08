#!/usr/bin/env python3
"""The author's marks: where they are in a text, and whether they are well formed.

    python3 shared_resources/marks.py FILE [FILE ...]

**On your Mac:** on the host. It prints every mark it found, with the line it sits on,
and one line per mark that is malformed. It exits 1 where any is malformed.

The author locks text by marking it, and the marks are HTML comments so that a rendered
page never shows them and every agent does:

    <!-- exact -->the words that must not change<!-- /exact -->
    <!-- gist: what must survive -->a passage that may be reworded<!-- /gist -->
    <!-- removed: the line about the dog, which gave away chapter 9 -->

This reads them and says what is there. What is done about a change inside one is the
checks', which build on this: the rules are `STO-M01` to `STO-M07` in the domain's rules.
"""
import pathlib
import re
import sys

OPEN = re.compile(r"<!--\s*(exact|gist)\s*(?::\s*(.*?))?\s*-->", re.S)
CLOSE = re.compile(r"<!--\s*/\s*(exact|gist)\s*-->")
REMOVED = re.compile(r"<!--\s*removed\s*:\s*(.*?)\s*-->", re.S)
ANY = re.compile(r"<!--\s*/?\s*(exact|gist|removed)\b.*?-->", re.S)


class Mark:
    """One mark: its kind, the note the author wrote on it, the text it holds, and where
    it is. A `removed` mark holds no text: it stands where text was taken out."""

    def __init__(self, kind, note, text, start, end, line):
        self.kind, self.note, self.text = kind, note, text
        self.start, self.end, self.line = start, end, line

    def __repr__(self):
        held = self.text if self.kind != "removed" else self.note
        return f"<{self.kind} line {self.line}: {held[:40]!r}>"


def _line_of(text, position):
    return text.count("\n", 0, position) + 1


def find_marks(text):
    """Every mark in the text, in the order they appear, and every fault found reading
    them: an opener with no close, a close with no opener, and a gist with no note."""
    marks, faults = [], []
    open_at = None
    for m in sorted(list(OPEN.finditer(text)) + list(CLOSE.finditer(text)),
                    key=lambda m: m.start()):
        kind = m.group(1)
        closing = m.re is CLOSE
        if not closing:
            if open_at is not None:
                faults.append((_line_of(text, m.start()),
                               f"a {kind} mark opens inside an unclosed "
                               f"{open_at.group(1)} mark"))
                continue
            open_at = m
            continue
        if open_at is None:
            faults.append((_line_of(text, m.start()),
                           f"a {kind} mark closes where none is open"))
            continue
        if open_at.group(1) != kind:
            faults.append((_line_of(text, m.start()),
                           f"a {kind} mark closes a {open_at.group(1)} mark"))
            open_at = None
            continue
        note = (open_at.group(2) or "").strip()
        if kind == "gist" and not note:
            faults.append((_line_of(text, open_at.start()),
                           "a gist mark says nothing about what must survive"))
        marks.append(Mark(kind, note, text[open_at.end():m.start()],
                          open_at.start(), m.end(), _line_of(text, open_at.start())))
        open_at = None
    if open_at is not None:
        faults.append((_line_of(text, open_at.start()),
                       f"a {open_at.group(1)} mark is never closed"))

    for m in REMOVED.finditer(text):
        note = m.group(1).strip()
        if not note:
            faults.append((_line_of(text, m.start()),
                           "a removed mark says nothing about what was there"))
        marks.append(Mark("removed", note, "", m.start(), m.end(),
                          _line_of(text, m.start())))
    marks.sort(key=lambda mark: mark.start)
    return marks, sorted(faults)


def without_marks(text):
    """The text with every mark taken out, which is what two versions are compared by
    where the question is whether the words changed rather than whether a mark moved."""
    return ANY.sub("", text)


def main(argv=None):
    paths = argv if argv is not None else sys.argv[1:]
    if not paths:
        sys.exit("marks: name a file to read")
    bad = 0
    for name in paths:
        path = pathlib.Path(name)
        marks, faults = find_marks(path.read_text())
        kinds = {}
        for mark in marks:
            kinds[mark.kind] = kinds.get(mark.kind, 0) + 1
        said = ", ".join(f"{n} {k}" for k, n in sorted(kinds.items())) or "no marks"
        print(f"{path}: {said}")
        for line, why in faults:
            print(f"  line {line}: {why}")
        bad += len(faults)
    if bad:
        print(f"\n{bad} malformed mark(s)")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
