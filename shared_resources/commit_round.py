#!/usr/bin/env python3
"""Commit what a round changed, one commit per agent, from outside the containers.

    python3 shared_resources/commit_round.py <story folder> [--dry-run]

**On your Mac:** on the host, after a round or a session you drove. It prints one line
per commit it made and per agent that changed nothing.

No agent commits anything itself. A container is given its own folder and the other
agents' documents read-only, and the repository is bound nowhere, so Git is not reachable
from inside one. That is on purpose: an agent that could write the history could make its
own change look settled. The work happens in the container and the commit happens out
here, which is what the Meta-Agent's own repository does too.

Each commit carries one agent's folder and nothing else, so one agent's change reads as
one diff and is authored by that agent. The message is the agent's own where it left one
in `output/commit_message.txt`, which is the one file it writes for this, and a plain
list of what changed where it did not.
"""
import argparse
import pathlib
import subprocess
import sys

MESSAGE = "output/commit_message.txt"


def git(story, *args, check=True):
    done = subprocess.run(["git", "-C", str(story), *args],
                          capture_output=True, text=True)
    if check and done.returncode:
        sys.exit(f"commit_round: git {' '.join(args)}: {done.stderr.strip()}")
    return done.stdout


def agents(story):
    """A folder holding `output/` is an agent's, which is the rule the round uses."""
    return [d.name for d in sorted(story.iterdir()) if (d / "output").is_dir()]


def changed(story, name):
    """What Git sees as changed inside one agent's folder, ignored files left out."""
    out = git(story, "status", "--porcelain", "--", name)
    return [line[3:].strip() for line in out.splitlines() if line.strip()]


def message_for(story, name, files):
    """The agent's own message where it left one, and a plain one where it did not."""
    own = story / name / MESSAGE
    if own.is_file() and own.read_text().strip():
        text = own.read_text().strip()
        return text if text.startswith(f"{name}:") else f"{name}: {text}"
    kept = sorted(pathlib.Path(f).name for f in files
                  if f != f"{name}/{MESSAGE}")
    what = ", ".join(kept) or "its folder"
    return (f"{name}: {what}\n\nCommitted by commit_round.py, which runs outside the "
            f"containers. This agent left no message of its own.")


def commit(story, name, files, dry_run):
    message = message_for(story, name, files)
    if dry_run:
        print(f"  {name}: would commit {len(files)} path(s): {message.splitlines()[0]}")
        return 0
    git(story, "add", "--", name)
    git(story, "-c", f"user.name={name}", "-c", f"user.email={name}@known.local",
        "commit", "-q", "-m", message)
    print(f"  {name}: {len(files)} path(s), {message.splitlines()[0]}")
    return 1


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("story")
    ap.add_argument("--dry-run", action="store_true",
                    help="say what would be committed and commit nothing")
    a = ap.parse_args(argv)
    story = pathlib.Path(a.story).resolve()
    if not (story / ".git").exists():
        sys.exit(f"commit_round: {story} is not a repository")

    made = 0
    theirs = set()
    for name in agents(story):
        files = changed(story, name)
        if not files:
            print(f"  {name}: nothing changed")
            continue
        theirs.update(files)
        made += commit(story, name, files, a.dry_run)

    # What is left for the author. On a dry run nothing has been committed yet, so the
    # paths this run would have taken are taken out here, or they would be reported as
    # the author's as well as the agents'.
    rest = [line[3:].strip() for line in
            git(story, "status", "--porcelain").splitlines() if line.strip()]
    rest = [path for path in rest if path not in theirs]
    if rest:
        print(f"\n{len(rest)} path(s) outside any agent's folder, which are yours to "
              f"commit: {', '.join(sorted(rest)[:6])}")
        # The whole command, with the message it refuses to run without. Naming the
        # paths and leaving the reader to assemble the line cost three tries one
        # morning, and `run_round.py` already prints it this way.
        print(f"  python3 shared_resources/author_commit.py {a.story} "
              f'-m "what you changed"')
    print(f"\n{made} commit(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
