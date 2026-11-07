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


def run(after, register=REGISTER):
    with tempfile.TemporaryDirectory() as td:
        story = pathlib.Path(td) / "known"
        (story / "manuscript").mkdir(parents=True)
        (story / "agent_registry.yaml").write_text("agents: {}\n")
        (story / "manuscript" / "known.md").write_text(BEFORE)
        (story / "findings_register.md").write_text(register)
        returned = pathlib.Path(td) / "returned.md"
        returned.write_text(after)
        asked = C.named_by(register)
        return C.check(BEFORE, after, asked)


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

    print(f"\n{failed} expectation(s) failed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
