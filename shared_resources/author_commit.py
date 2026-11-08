#!/usr/bin/env python3
"""Commit the author's own edits to a story, outside a round.

    python3 shared_resources/author_commit.py <story folder> -m "what you changed"

**On your Mac:** on the host, after marking or editing anything yourself. It prints what
it committed, as you.

The author edits anywhere: the manuscript, any of the five documents, the marks in
either, `decisions/author_decisions.md`. That last one is also the one file an agent may
write, the editor, in two of its four tables; `decisions/` is in no agent's folder, so
this carries it, and each row the editor wrote names itself in the row (`EDI-W04`).
An agent's commit carries one agent's folder and is
authored by that agent (`commit_round.py`); this carries what the author changed and is
authored by the author, which is what lets a check tell a mark the author removed from a
mark an agent dropped.

So it commits only what the author writes: everything outside every agent's folder, and
each agent's own document, `<agent>/output/<agent>.md`, which the author edits between
rounds. Anything else uncommitted inside an agent's folder is a round nobody has
committed, and it stops this run rather than being committed as the author's. The order
is `commit_round.py` first, which commits each agent's folder as that agent, and this
afterwards.

One case it cannot tell apart: an agent that changed its document in a round and left
no other trace, where the author has also edited that document since. `run_round.py`
refuses to start a round while anything in the story is uncommitted, which is what keeps
the two from overlapping.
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


def status(story):
    """Every path Git reports as changed, ignored files left out. A rename is reported
    as two paths with an arrow between them, and the one that matters is where the file
    is now."""
    paths = []
    for line in git(story, "status", "--porcelain").splitlines():
        if not line.strip():
            continue
        path = line[3:].strip()
        if " -> " in path:
            path = path.split(" -> ", 1)[1]
        paths.append(path.strip('"'))
    return paths


def agents(story):
    """A folder holding `output/` is an agent's, which is the rule the round uses."""
    return [d.name for d in sorted(story.iterdir()) if (d / "output").is_dir()]


def split(story, paths):
    """What of those paths is the author's to commit and what is an agent's.

    An agent's own document is the author's: they edit it between rounds, and
    `commit_round.py` has already committed whatever the agent did to it. Every other
    path inside an agent's folder is that agent's work, and a commit that carried it
    under the author's name would leave a check unable to tell one from the other."""
    names = agents(story)
    mine, theirs = [], []
    for path in paths:
        name = path.split("/", 1)[0]
        if name in names and path != f"{name}/output/{name}.md":
            theirs.append(path)
        else:
            mine.append(path)
    # A document in a folder that holds other uncommitted work was changed in a round
    # nobody has committed, so it is that agent's too. Once `commit_round.py` has run
    # the folder is clean, and a change to the document after that is the author's.
    busy = {path.split("/", 1)[0] for path in theirs}
    for path in list(mine):
        if path.split("/", 1)[0] in busy:
            mine.remove(path)
            theirs.append(path)
    return sorted(mine), sorted(theirs)


def listing(paths, limit=20):
    out = [f"  {path}" for path in paths[:limit]]
    if len(paths) > limit:
        out.append(f"  and {len(paths) - limit} more")
    return "\n".join(out)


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

    mine, theirs = split(story, status(story))
    if theirs:
        sys.exit(f"author_commit: {len(theirs)} uncommitted path(s) inside an agent's "
                 f"folder, which are that agent's and not yours:\n{listing(theirs)}\n\n"
                 f"Commit the round first, which commits each agent's folder as that "
                 f"agent, and run this again. Nothing was committed.\n"
                 f"  python3 shared_resources/commit_round.py {a.story}")
    if not mine:
        print("nothing of yours has changed since the last commit")
        return 0

    print(f"{len(mine)} path(s) of yours:")
    print(listing(mine))
    if a.dry_run:
        print("\nnothing committed: this was a dry run")
        return 0

    name, mail = who(story)
    git(story, "add", "--", *mine)
    git(story, "-c", f"user.name={name}", "-c", f"user.email={mail}",
        "commit", "-q", "-m", f"{a.message}\n\nThe author's own edit, outside a round.")
    print(f"\ncommitted as {name}: {a.message}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
