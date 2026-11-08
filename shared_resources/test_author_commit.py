#!/usr/bin/env python3
"""Checks on the author's own commit, against a made-up story.

    python3 shared_resources/test_author_commit.py

It builds a repository in a temporary directory with three agent folders, changes the
author's files and the agents' files in turn, and reads what was committed and under
whose name. Nothing here touches a real story.
"""
import pathlib
import subprocess
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import author_commit as A  # noqa: E402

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
    (story / "author_decisions.md").write_text("# The author's decisions\n")
    (story / ".gitignore").write_text("*_audit.md\nsession.log\nscratch/\ncomms/\n")
    git(story, "init", "-q")
    git(story, "add", "-A")
    git(story, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "first")
    git(story, "config", "user.name", "Dante")
    git(story, "config", "user.email", "dante@known.local")
    return story


def run(story, *args):
    """What it prints and the code it ends with, since a refusal is an exit."""
    done = subprocess.run([sys.executable, str(HERE / "author_commit.py"),
                           str(story), *args], capture_output=True, text=True)
    return done.stdout + done.stderr, done.returncode


def main():
    with tempfile.TemporaryDirectory() as td:
        story = build(pathlib.Path(td))

        out, code = run(story, "-m", "nothing yet")
        expect(code == 0 and "nothing of yours" in out,
               "a clean story commits nothing and says so")

        # the author marks the manuscript, rules on a decision, and edits one agent's
        # document: all three are the author's to commit
        (story / "manuscript" / "known.md").write_text(
            "# KNOWN\n\n**[C01-P001]** A <!-- exact -->line<!-- /exact -->.\n")
        (story / "author_decisions.md").write_text("# The author's decisions\n| a |\n")
        (story / "style" / "output" / "style.md").write_text("# style\nST-03\n")

        out, code = run(story, "-m", "marked C01", "--dry-run")
        expect(code == 0 and "nothing committed" in out,
               "a dry run says what it would commit and commits nothing")
        expect(git(story, "log", "--oneline").count("\n") == 1,
               "and the history is where it was")
        expect("style/output/style.md" in out and "manuscript/known.md" in out
               and "author_decisions.md" in out,
               f"it names all three of the author's paths: {out}")

        out, code = run(story, "-m", "marked C01")
        expect(code == 0 and "committed as Dante" in out,
               f"the commit carries the name Git is set up with: {out}")
        expect("marked C01" in git(story, "log", "-1", "--format=%s"),
               "and the message the author gave")
        expect(git(story, "log", "-1", "--format=%an").strip() == "Dante",
               "the author is the commit's author, not an agent")
        expect(not A.status(story), "and nothing of the author's is left uncommitted")

        # an agent writes its audit, its message and its document: none of it is the
        # author's, and an audit is ignored by Git so the round shows as the other two
        (story / "world_rules" / "output" / "world_rules_audit.md").write_text("| a |\n")
        (story / "world_rules" / "output" / "commit_message.txt").write_text("the door")
        (story / "world_rules" / "output" / "world_rules.md").write_text("# w\nWR-07\n")
        out, code = run(story, "-m", "my own edits")
        expect(code != 0, "an uncommitted round stops the author's commit")
        expect("world_rules/output/commit_message.txt" in out,
               f"and the paths that are the agent's are named: {out}")
        expect("commit_round.py" in out,
               "with the command that commits them as that agent")
        expect(git(story, "log", "--oneline").count("\n") == 2,
               "nothing was committed by that run")
        expect("world_rules_audit.md" not in out,
               "an ignored file is not reported, since Git does not see it")

        mine, theirs = A.split(story, A.status(story))
        expect(theirs == ["world_rules/output/commit_message.txt",
                          "world_rules/output/world_rules.md"],
               f"a document in a folder with other uncommitted work is the agent's "
               f"too, since a round changed it: {theirs}")
        expect(not mine, f"and nothing in that folder is the author's: {mine}")

        # the same document, in a folder with nothing else uncommitted, is the author's
        edited = {"style/output/style.md"}
        mine, theirs = A.split(story, list(edited))
        expect(mine == ["style/output/style.md"] and not theirs,
               f"an agent's document on its own is the author's to commit: {mine}")

        # with the round committed, the author's own edit goes through again
        subprocess.run([sys.executable, str(HERE / "commit_round.py"), str(story)],
                       capture_output=True, text=True)
        (story / "manuscript" / "known.md").write_text("# KNOWN\n\n**[C01-P001]** Two.\n")
        out, code = run(story, "-m", "rewrote the opening")
        expect(code == 0 and "committed as Dante" in out,
               f"the author commits once the round is committed: {out}")
        expect(git(story, "log", "-1", "--format=%an").strip() == "Dante"
               and git(story, "log", "-2", "--format=%an").count("world_rules") == 1,
               "and the two commits carry one name each, the agent's and the author's")

        # a chapter the author adds is theirs, untracked though it is
        (story / "manuscript" / "chapter_18.md").write_text("**[C18-P001]** New.\n")
        out, code = run(story, "-m", "chapter 18")
        expect(code == 0 and "chapter_18.md" in out,
               f"a new file of the author's is committed as the author's: {out}")

    print(f"\n{failed} expectation(s) failed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
