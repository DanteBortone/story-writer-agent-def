#!/usr/bin/env python3
"""Checks on the manuscript check, against a made-up manuscript of six paragraphs.

    python3 shared_resources/test_check_manuscript.py

Each case changes one thing about what the writer returned and reads what comes back.
Nothing here touches a real story.
"""
import pathlib
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import check_manuscript as C  # noqa: E402

failed = 0

BEFORE = """# KNOWN

## 1. THE WRONG SIGNAL

**[C01-P001]** The first sign was a door he had been told not to use.

**[C01-P002]** "Stay right there."

**[C01-P003]** He froze with one hand on the door.

## 2. THE SECOND DAY

**[C02-P001]** The trace returned to baseline overnight.

**[C02-P002]** Nobody had touched the machine.

**[C02-P003]** She wrote the number down anyway.
"""

REGISTER = """# Findings register: known

| Finding | Auditor | Paragraph | Quote | Requirement | What is wrong | Weight | Also | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| F-001 | world_rules | C01-P003 | "he froze" | WR-07 | A sealed door. | blocking |  | ACCEPTED |
| F-002 | style | C02-P002 | "nobody had" | ST-03 | Flat. | ordinary |  | REJECTED |
"""


def expect(cond, what):
    global failed
    print(("ok   " if cond else "FAIL ") + what)
    failed += 0 if cond else 1


def run(after, register=REGISTER, decisions=""):
    with tempfile.TemporaryDirectory() as td:
        story = pathlib.Path(td) / "known"
        (story / "manuscript").mkdir(parents=True)
        (story / "manuscript" / "known.md").write_text(BEFORE)
        (story / "findings_register.md").write_text(register)
        returned = pathlib.Path(td) / "returned.md"
        returned.write_text(after)
        return C.check(BEFORE, after, C.named_by(register),
                       C.removals_in(register), C.locked_words(decisions))


# A row that asks for a paragraph to go, and the author's own table of locked wording.
REMOVE_ROW = ("| F-003 | story_sequence | C01-P002 | \"stay right\" | SQ-02 | The order "
              "comes too early. Proposed: remove the paragraph and let C01-P003 carry "
              "the moment. | blocking |  | ACCEPTED |\n")
DECISIONS = """# The author's decisions

## Findings I have rejected

| Date | Locator | Finding | Why |
| --- | --- | --- | --- |
| 2026-11-08 | C01-P001 | "that the door is too early" | the reader is meant to be ahead |

## Passages and entries I have locked

| Date | Locator | What is locked |
| --- | --- | --- |
| 2026-11-08 | The last line of chapter 2 | "She wrote the number down anyway, twice.", word for word |
"""


def main():
    asked = C.named_by(REGISTER)
    expect(asked == {"C01-P003"},
           "the register's accepted row is what the writer was asked to change")
    expect("C02-P002" not in asked,
           "a rejected row is not a passage the writer may change")

    faults, notes, *_ = run(BEFORE.replace(
        "He froze with one hand on the door.", "He stood still, his hand on the door."))
    expect(not faults, "a change to the paragraph a finding named is no fault")

    faults, _, _, _, changed = run(BEFORE.replace(
        "Nobody had touched the machine.", "Nobody went near the machine."))
    expect(any("C02-P002" in f and "no accepted finding" in f for f in faults),
           "a change to a paragraph whose finding was rejected is a fault")
    expect(changed == 1, "and the count of changed paragraphs is what changed")

    faults, *_ = run(BEFORE.replace('**[C01-P002]** "Stay right there."\n\n', ""))
    expect(any("C01-P002" in f and "gone" in f for f in faults),
           "a paragraph that disappears is a fault, not a silent loss")

    faults, notes, _, after_n, _ = run(BEFORE.replace(
        "**[C02-P003]** She wrote",
        "**[C02-P004]** She looked at the clock.\n\n**[C02-P003]** She wrote"))
    expect(not faults and any("C02-P004" in n and "new" in n for n in notes),
           "a new paragraph with a code of its own is reported and allowed")
    expect(after_n == 7, "and it is counted")

    faults, *_ = run(BEFORE.replace(
        "**[C02-P003]** She wrote",
        "**[C01-P001]** She looked at the clock.\n\n**[C02-P003]** She wrote"))
    expect(any("C01-P001" in f and "more than one paragraph" in f for f in faults),
           "a new paragraph reusing an existing code is a fault")

    faults, *_ = run(BEFORE, register=REGISTER.replace("C01-P003", "C09-P099"))
    expect(any("C09-P099" in f for f in faults),
           "a register naming a paragraph the manuscript has not got is a fault")

    faults, notes, *_ = run(BEFORE)
    expect(not faults and any("C01-P003" in n and "unchanged" in n for n in notes),
           "a finding the writer did not act on is reported and is no fault")

    # A removal the register asked for. Eight faults came out of one pass that did
    # exactly what a blocking row told it to do, which is a list the author is told to
    # ignore, and a check whose output is ignored has stopped checking.
    with_removal = REGISTER + REMOVE_ROW
    expect(C.removals_in(with_removal) == {"C01-P002"},
           "a row whose proposed change begins with remove is read as a removal")
    expect(C.removals_in(REGISTER) == set(),
           "and a row that proposes anything else is not")
    first_rejected = with_removal.replace("| blocking |  | ACCEPTED |\n",
                                          "| blocking |  | REJECTED |\n", 1)
    expect(C.removals_in(first_rejected) == {"C01-P002"},
           "and rejecting another row does not change which removals stand")

    gone = BEFORE.replace('**[C01-P002]** "Stay right there."\n\n', "")
    faults, notes, *_ = run(gone, register=with_removal)
    expect(not faults, "a paragraph the register asked to have removed is no fault")
    expect(any("C01-P002" in n and "asked for" in n for n in notes),
           "and its absence is reported as the removal the register asked for")
    expect(not any("has not got" in f for f in faults),
           "and it is not also reported as a paragraph the register names and the "
           "manuscript has not got")

    faults, *_ = run(gone)
    expect(any("C01-P002" in f and "gone" in f for f in faults),
           "while a paragraph that disappears with no such row is still a fault")

    # A change the author wrote into their own locked table.
    expect(C.locked_words(DECISIONS) == {"She wrote the number down anyway, twice."},
           "the locked table's quoted words are read, and no other table's")
    locked_change = BEFORE.replace("She wrote the number down anyway.",
                                   "She wrote the number down anyway, twice.")
    faults, notes, *_ = run(locked_change, decisions=DECISIONS)
    expect(not faults, "a paragraph that changed to carry what the author locked is no "
                       "fault, though no finding named it")
    expect(any("C02-P003" in n and "locked" in n for n in notes),
           "and the note says the author's own record is why")
    faults, *_ = run(locked_change)
    expect(any("C02-P003" in f and "no accepted finding" in f for f in faults),
           "while the same change with no such row in the author's file is a fault")

    print(f"\n{failed} expectation(s) failed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
