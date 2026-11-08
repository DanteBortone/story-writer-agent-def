#!/usr/bin/env python3
"""Checks on reading the author's marks.

    python3 shared_resources/test_marks.py
"""
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import marks as M  # noqa: E402

failed = 0

GOOD = """**[C01-P001]** She said <!-- exact -->nothing at all<!-- /exact --> and left.

**[C01-P002]** <!-- gist: he must not know yet -->He asked where she had
gone.<!-- /gist -->

**[C01-P003]** The room was empty. <!-- removed: the line about the dog, which gave
away chapter 9 -->
"""


def expect(cond, what):
    global failed
    print(("ok   " if cond else "FAIL ") + what)
    failed += 0 if cond else 1


def main():
    found, faults = M.find_marks(GOOD)
    expect(not faults, f"a text with the three marks reads cleanly: {faults}")
    expect([m.kind for m in found] == ["exact", "gist", "removed"],
           "the marks come back in the order they appear")
    expect(found[0].text == "nothing at all",
           "an exact mark holds the words between it and its close")
    expect(found[1].note == "he must not know yet",
           "a gist mark's note is what the author wrote after the colon")
    expect("where she had\ngone." in found[1].text,
           "a mark may run over a line break")
    expect(found[2].text == "" and "dog" in found[2].note,
           "a removed mark holds no text, and its note says what was there")
    expect(found[0].line == 1 and found[2].line == 6,
           f"each mark knows its line: {[m.line for m in found]}")

    _, faults = M.find_marks("a <!-- exact -->b and nothing closes it\n")
    expect(any("never closed" in why for _, why in faults),
           "an opener with no close is a fault")
    _, faults = M.find_marks("a <!-- /exact --> b\n")
    expect(any("closes where none is open" in why for _, why in faults),
           "a close with no opener is a fault")
    _, faults = M.find_marks("<!-- gist -->no note at all<!-- /gist -->\n")
    expect(any("says nothing about what must survive" in why for _, why in faults),
           "a gist mark with no note is a fault, which the rules call malformed")
    _, faults = M.find_marks("<!-- exact -->a<!-- /gist -->\n")
    expect(any("closes a exact mark" in why for _, why in faults),
           "a close of the wrong kind is a fault")
    _, faults = M.find_marks("<!-- removed:  -->\n")
    expect(any("says nothing about what was there" in why for _, why in faults),
           "a removed mark with no note is a fault")

    expect("<!--" not in M.without_marks(GOOD),
           "the marks can be taken out, for comparing words with words")
    expect("nothing at all" in M.without_marks(GOOD)
           and "The room was empty." in M.without_marks(GOOD),
           "and taking them out leaves every word of the text")

    expect(M.main([str(HERE / "marks.py")]) == 0,
           "a real file reads without fault, marks.py itself, whose documentation "
           "holds one of each kind")

    print(f"\n{failed} expectation(s) failed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
