#!/usr/bin/env python3
"""Checks on the merge, against five made-up audits.

    python3 shared_resources/test_merge_audits.py

It builds a story folder in a temporary directory, writes an audit for each of five
auditors, and reads the register that comes out. Nothing here touches a real story.
"""
import pathlib
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import merge_audits as M  # noqa: E402

failed = 0

AUDITS = {
    "world_rules": [
        ("C01-P004", "the door held", "WR-07", "A sealed door cannot be opened from inside.",
         "Let the lock fail instead.", "blocking"),
        ("C02-P031", "she breathed the air", "WR-02", "The air outside is unbreathable here.",
         "Give her the mask she had in C01-P012.", "blocking"),
    ],
    "plot_themes_characters": [
        ("C01-P004", "he shrugged", "PT-11", "He has every reason to object and does not.",
         "Let him object and be overruled.", "ordinary"),
    ],
    "story_sequence": [
        ("C01-P018", "as she had been told", "SQ-05", "Nobody has told her yet.",
         "Move the telling before this.", "blocking"),
    ],
    "style": [
        ("C01-P002", "it was, in a sense, a kind of ending", "ST-03",
         "Three hedges in one clause.", "Cut to 'it was an ending'.", "ordinary"),
    ],
    "reader_mind_map": [],      # this one wrote nothing: it has only a blank template
}


def expect(cond, what):
    global failed
    print(("ok   " if cond else "FAIL ") + what)
    failed += 0 if cond else 1


def build(root):
    story = root / "known"
    (story / "manuscript").mkdir(parents=True)
    (story / "editor" / "output").mkdir(parents=True)   # keeps no document of its own
    for name, rows in AUDITS.items():
        out = story / name / "output"
        out.mkdir(parents=True)
        # the document that makes this agent an auditor: an agent without one audits
        # nothing and is left out of the register's roll call
        (out / f"{name}.md").write_text(f"# {name}\n")
        if not rows:
            continue
        lines = ["# What I found", "",
                 "| Paragraph | Quote | Requirement | What is wrong | Proposed change | Weight |",
                 "| --- | --- | --- | --- | --- | --- |"]
        lines += ["| " + " | ".join(r) + " |" for r in rows]
        (out / f"{name}_audit.md").write_text("\n".join(lines) + "\n")
    return story


def main():
    with tempfile.TemporaryDirectory() as td:
        story = build(pathlib.Path(td))
        out = pathlib.Path(td) / "register.md"
        M.main([str(story), "-o", str(out)])
        text = out.read_text()
        rows = [l for l in text.splitlines() if l.startswith("| F-")]

        expect(len(rows) == 5, f"every finding reaches the register: {len(rows)} of 5")
        expect(rows[0].split("|")[3].strip() == "C01-P002",
               "the findings are ordered by where the passage falls, not by auditor")
        expect([r.split("|")[3].strip() for r in rows][-1] == "C02-P031",
               "a later chapter sorts after an earlier one, number by number")
        expect([r.split("|")[1].strip() for r in rows]
               == [f"F-{i:03d}" for i in range(1, 6)],
               "each finding is numbered once, in that order")

        on_four = [r for r in rows if r.split("|")[3].strip() == "C01-P004"]
        expect(len(on_four) == 2, "both findings on one paragraph are kept, not merged")
        expect(all(r.split("|")[8].strip() for r in on_four),
               "each of them names the other auditor that wrote about that paragraph")
        alone = [r for r in rows if r.split("|")[3].strip() == "C01-P018"]
        expect(not alone[0].split("|")[8].strip(),
               "a paragraph only one auditor wrote about is not marked")

        expect("Proposed: Cut to 'it was an ending'." in text,
               "the change proposed is carried into the row, not dropped")
        expect(rows[0].split("|")[7].strip() == "ordinary"
               and any(r.split("|")[7].strip() == "blocking" for r in rows),
               "blocking and ordinary survive the merge")
        expect("reader_mind_map" in text and "wrote no audit" in text,
               "an auditor that wrote nothing is named, rather than passing unnoticed")
        expect("editor" not in text,
               "an agent that keeps no document audits nothing, so it is not reported "
               "as missing from the round")
        expect(all(r.endswith("PROPOSED |") for r in rows),
               "every finding starts at PROPOSED")
        expect(not (story / "agent_registry.yaml").exists(),
               "the story it merged holds no registry, which is the layout the domain "
               "has now")

        malformed = story / "style" / "output" / "style_audit.md"
        malformed.write_text("I found nothing worth reporting.\n")
        M.main([str(story), "-o", str(out)])
        text = out.read_text()
        expect("**style**" in text and "holds no table row" in text,
               "a file with no table is reported as unread, not silently empty")
        expect(len([l for l in text.splitlines() if l.startswith("| F-")]) == 4,
               "and the other four auditors' findings still come through")

    print(f"\n{failed} expectation(s) failed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
