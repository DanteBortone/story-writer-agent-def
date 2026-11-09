#!/usr/bin/env python3
"""Checks on the commit after a round, against a made-up story.

    python3 shared_resources/test_commit_round.py

It builds a repository in a temporary directory with three agent folders, changes some
of them, and reads what the commits say. Nothing here touches a real story.
"""
import contextlib
import io
import pathlib
import subprocess
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import commit_round as C  # noqa: E402

failed = 0


def expect(cond, what):
    global failed
    print(("ok   " if cond else "FAIL ") + what)
    failed += 0 if cond else 1


def git(story, *args):
    return subprocess.run(["git", "-C", str(story), *args],
                          capture_output=True, text=True).stdout


def build(root):
    story = root / "known"
    for name in ("world_rules", "style", "editor"):
        (story / name / "output").mkdir(parents=True)
        (story / name / "output" / f"{name}.md").write_text(f"# {name}\n")
    (story / "manuscript").mkdir()
    (story / "manuscript" / "known.md").write_text("# KNOWN\n\n**[C01-P001]** A line.\n")
    # The same rules the real story has: an audit, a session log and an agent's own
    # commit message are not tracked, so a commit carries none of them.
    (story / ".gitignore").write_text(
        "*_audit.md\nscratch/\nsession.log\ncommit_message.txt\n")
    git(story, "init", "-q")
    git(story, "add", "-A")
    git(story, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "first")
    return story


def main():
    with tempfile.TemporaryDirectory() as td:
        story = build(pathlib.Path(td))

        # one agent changes its document and says why; one changes its document and says
        # nothing; one changes nothing; and an ignored file is written by both.
        (story / "world_rules" / "output" / "world_rules.md").write_text("# world\nWR-07\n")
        (story / "world_rules" / "output" / "commit_message.txt").write_text(
            "the sealed door rule, after the manuscript proved it wrong")
        (story / "world_rules" / "output" / "world_rules_audit.md").write_text("| a | b |\n")
        (story / "style" / "output" / "style.md").write_text("# style\nST-03\n")
        (story / "style" / "output" / "style_audit.md").write_text("| a | b |\n")

        said = io.StringIO()
        with contextlib.redirect_stdout(said):
            C.main([str(story), "--dry-run"])
        said = said.getvalue()
        print(said, end="")
        expect(git(story, "log", "--oneline").count("\n") == 1,
               "a dry run commits nothing")
        expect("world_rules.md" not in said.split("outside any agent")[-1],
               "and does not report a path it would commit as the author's as well")
        C.main([str(story)])
        log = git(story, "log", "--format=%an|%s")
        lines = [l for l in log.splitlines() if l.strip()]
        expect(len(lines) == 3, f"one commit per agent that changed something: {len(lines)}")
        expect(any(l.startswith("world_rules|") for l in lines),
               "the commit is authored by the agent whose folder it carries")
        expect(any("the sealed door rule" in l for l in lines),
               "the agent's own message is the commit's subject")
        expect(any(l.startswith("style|style: style.md") for l in lines),
               "an agent that left no message gets its changed file named")
        expect(not any(l.startswith("editor|") for l in lines),
               "an agent that changed nothing has no commit")

        files = git(story, "show", "--name-only", "--format=", "HEAD")
        expect("world_rules/" not in files or "style/" not in files,
               "a commit carries one agent's folder and not another's")
        expect("_audit.md" not in git(story, "log", "--name-only"),
               "an ignored file is in no commit")
        expect("commit_message.txt" not in git(story, "log", "--name-only"),
               "an agent's message file is in no commit, though the commit carries "
               "its words")
        expect(C.changed(story, "world_rules") == [],
               "nothing of that agent's is left uncommitted")

        (story / "manuscript" / "known.md").write_text("# KNOWN\n\n**[C01-P001]** Two.\n")
        said = io.StringIO()
        with contextlib.redirect_stdout(said):
            C.main([str(story)])
        said = said.getvalue()
        print(said, end="")
        # The remedy is the whole command. Naming the paths and leaving the author to
        # assemble the line ends in a refusal for the message it cannot run without.
        expect("author_commit.py" in said and '-m "what you changed"' in said,
               "and the line it leaves for the author is the whole command, message and "
               "all")
        expect("known.md" in git(story, "status", "--porcelain")
               and len(git(story, "log", "--oneline", "--", "manuscript").split("\n")) == 2,
               "a change outside every agent's folder is left for the author, so the "
               "manuscript is still only in the commit it arrived in")

    print(f"\n{failed} expectation(s) failed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
