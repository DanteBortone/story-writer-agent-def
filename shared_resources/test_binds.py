#!/usr/bin/env python3
"""Checks on what each agent's container is given, and in which mode.

    python3 shared_resources/test_binds.py

The binds are the permission: nothing inside a container stops an agent writing a folder
it was given, so a mode in the wrong column is the whole of a boundary gone. These
checks cover the author's decisions, which the editor alone writes, and the refusal that
stops a round while that file is still at the top of the story.
"""
import pathlib
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import run_round as R  # noqa: E402

failed = 0


def expect(cond, what):
    global failed
    print(("ok   " if cond else "FAIL ") + what)
    failed += 0 if cond else 1


def story_folder(root, decisions=True):
    """A story laid out as a round reads it: a manuscript, two agent folders, and the
    author's decisions, either where they now live or where they used to."""
    story = root / "stories" / "known"
    (story / "manuscript").mkdir(parents=True)
    (story / "manuscript" / "known.md").write_text("**[C01-P001]** A line.\n")
    (story / "PROJECT_RULES.md").write_text("# This story\n")
    for name in ("editor", "world_rules"):
        (story / name / "output").mkdir(parents=True)
    if decisions:
        (story / R.DECISIONS).mkdir()
        (story / R.DECISIONS / "author_decisions.md").write_text("# The author's\n")
    else:
        (story / "author_decisions.md").write_text("# The author's\n")
    return story


def mode_of(rows, ending):
    for _, dst, mode in rows:
        if dst.endswith(ending):
            return mode
    return None


def refusal(story):
    """What `decisions_in_place` says about this story, or nothing where it passes."""
    try:
        R.decisions_in_place(story)
    except SystemExit as stop:
        return str(stop)
    return ""


def main():
    with tempfile.TemporaryDirectory() as tmp:
        story = story_folder(pathlib.Path(tmp))

        editor = R.binds(story, "editor")
        other = R.binds(story, "world_rules")
        expect(mode_of(editor, "/decisions") == "rw",
               "the editor is given the author's decisions read-write")
        expect(mode_of(other, "/decisions") == "ro",
               "and every other agent read-only")
        expect(mode_of(editor, "/manuscript") == "ro"
               and mode_of(other, "/manuscript") == "ro",
               "the manuscript stays read-only for both, including the editor")
        expect(mode_of(editor, "/story_sources/world_rules") == "ro",
               "the editor still only reads another agent's document")
        expect(mode_of(other, "/story_sources/editor") == "ro",
               "and an auditor only reads the editor's")
        expect([d for _, d, m in editor if m == "rw" and d.endswith("/editor")],
               "each agent still writes its own folder")
        expect(refusal(story) == "",
               "a story whose decisions are in their folder starts without a word")

    # The folder is what the bind needs, so a story that still keeps the file at its top
    # is refused, with the move to run, rather than started with nothing to read.
    with tempfile.TemporaryDirectory() as tmp:
        old = story_folder(pathlib.Path(tmp), decisions=False)
        said = refusal(old)
        expect("git mv author_decisions.md" in said,
               "a story with the file still at its top is refused, with the move to run")
        (old / R.DECISIONS).mkdir()
        (old / R.DECISIONS / "author_decisions.md").write_text("# moved\n")
        expect(refusal(old) == "", "and once it is moved, nothing is said")

    print(f"\n{failed} expectation(s) failed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
