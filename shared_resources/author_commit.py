#!/usr/bin/env python3
"""Commit the author's own edits to a story, outside a round.

    python3 shared_resources/author_commit.py <story folder> -m "what you changed"

**On your Mac:** on the host, after marking or editing anything yourself. It prints what
it committed, as you.

The author edits anywhere: the manuscript, any of the five documents, the marks in
either. An agent's commit carries one agent's folder and is authored by that agent
(`commit_round.py`); this carries whatever the author changed and is authored by the
author, which is what lets a check tell a mark the author removed from a mark an agent
dropped.

Run it before starting a round, so that the round's checks compare against a state you
put there. It refuses to commit while an agent's audit is newer than the last round's
register, which is what an unfinished round looks like from here.
"""
import argparse
import pathlib
import subprocess
import sys


def git(story, *args, check=True):
    done = subprocess.run(["git", "-C", str(story), *args],
                          capture_output=True, text=True)
    if check and done.returncode:
        sys.exit(f"author_commit: git {' '.join(args)}: {done.stderr.strip()}")
    return done.stdout


def who(story):
    """The name and address Git is set up with, or the author's own fallback: a commit
    has to carry someone, and these commits are the ones that are not an agent's."""
    name = git(story, "config", "user.name", check=False).strip()
    mail = git(story, "config", "user.email", check=False).strip()
    return name or "author", mail or "author@known.local"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("story")
    ap.add_argument("-m", "--message", required=True,
                    help="what you changed, in a line")
    ap.add_argument("--dry-run", action="store_true",
                    help="say what would be committed and commit nothing")
    a = ap.parse_args(argv)
    story = pathlib.Path(a.story).resolve()
    if not (story / ".git").exists():
        sys.exit(f"author_commit: {story} is not a repository")

    changed = [line[3:].strip() for line in
               git(story, "status", "--porcelain").splitlines() if line.strip()]
    if not changed:
        print("nothing has changed since the last commit")
        return 0
    print(f"{len(changed)} path(s):")
    for path in sorted(changed)[:20]:
        print(f"  {path}")
    if len(changed) > 20:
        print(f"  and {len(changed) - 20} more")
    if a.dry_run:
        print("\nnothing committed: this was a dry run")
        return 0

    name, mail = who(story)
    git(story, "add", "-A")
    git(story, "-c", f"user.name={name}", "-c", f"user.email={mail}",
        "commit", "-q", "-m", f"{a.message}\n\nThe author's own edit, outside a round.")
    print(f"\ncommitted as {name}: {a.message}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
