#!/usr/bin/env python3
"""What the story repository holds, what it ignores, and whose commit holds each file.

    python3 shared_resources/diagrams/story_commits/draw_story_commits.py <story> [-o OUT.pdf]

**On your Mac:** on the host, from the domain repository. It writes the PDF beside this
script and prints where it went.

This page is a measurement, not a design: every row is read from the repository at the
moment it runs, so it is re-drawn rather than edited. It answers three questions in the
order they are asked: which files Git holds and whose name is on the commit that put
them there, which files Git is told to ignore and why, and what is uncommitted right now
with the one command that commits it.

Who commits what is the whole point of the three names. An agent's folder is committed
as that agent by `commit_round.py`, the author's own edits as the author by
`author_commit.py`, and the pages the Meta-Agent writes as the Meta-Agent. A check on a
returned manuscript reads those names to tell a mark the author removed from a mark an
agent dropped, so a commit under the wrong name is a check that cannot be made.
"""
import argparse
import datetime
import pathlib
import subprocess
import sys

import cairosvg

HERE = pathlib.Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[2]))
import author_commit  # noqa: E402

AUTHOR = "author"      # the author's own commit
AGENT = "agent"        # one agent's folder, committed as that agent
META = "meta"          # the Meta-Agent, which writes the pages and the rules
NONE = "none"          # Git is told to ignore it: no commit holds it

COLOUR = {AUTHOR: "#7a3e9d", AGENT: "#1d6f42", META: "#0b5394", NONE: "#9a6700"}
LABEL = {AUTHOR: "committed as the author, by author_commit.py",
         AGENT: "committed as that agent, by commit_round.py",
         META: "committed as the Meta-Agent, by hand",
         NONE: "in no commit: Git is told to ignore it"}

W = 612
LEFT, TOP, LINE = 28, 78, 13.2
NOTE_X = 334
WIDE_X = 250


def git(story, *args):
    done = subprocess.run(["git", "-C", str(story), *args],
                          capture_output=True, text=True)
    return done.stdout


def whose(name, agents):
    """Which of the three names a commit carries, from the name on it. An agent's name
    is its folder's, which is how `commit_round.py` writes it."""
    if name in agents:
        return AGENT
    if "Meta" in name:
        return META
    return AUTHOR


def tracked(story, agents):
    """Every file Git holds, with the name on the last commit that touched it and how
    many commits have. A file whose last commit is an agent's and whose folder is not
    that agent's would show here as the wrong colour in the wrong place."""
    rows = []
    for path in git(story, "ls-files").splitlines():
        if not path.strip():
            continue
        name = git(story, "log", "-1", "--format=%an", "--", path).strip()
        when = git(story, "log", "-1", "--format=%ad", "--date=short", "--", path).strip()
        count = len([l for l in git(story, "log", "--format=%h", "--", path).splitlines()
                     if l.strip()])
        rows.append((path, whose(name, agents), f"{name}, {when}, {count} commit(s)"))
    return rows


def ignored(story):
    """Each ignore rule, with how many files on disk it is keeping out. The rule itself
    is read from the repository rather than copied here, so a rule added to the story
    appears on this page at the next drawing."""
    files = [p for p in git(story, "ls-files", "--others", "--ignored",
                            "--exclude-standard").splitlines() if p.strip()]
    told = subprocess.run(["git", "-C", str(story), "check-ignore", "-v", "--stdin"],
                          input="\n".join(files), capture_output=True, text=True).stdout
    # Each line is `file:line:rule<TAB>path`, and the rule is what this counts by.
    count = {}
    for line in told.splitlines():
        head = line.split("\t", 1)[0]
        parts = head.split(":")
        if len(parts) < 3:
            continue
        rule = ":".join(parts[2:]).strip()
        count[rule] = count.get(rule, 0) + 1
    return sorted(count.items(), key=lambda kv: (-kv[1], kv[0])), len(files)


def waiting(story):
    """What is uncommitted at this moment, split the way the two commit scripts split
    it: an agent's folder is that agent's, and everything else is the author's."""
    mine, theirs = author_commit.split(story, author_commit.status(story))
    return mine, theirs


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def page(story, rows, rules, ignored_count, mine, theirs, when):
    body, y = [], TOP
    head = (f'<text x="{LEFT}" y="30" font-family="Helvetica" font-size="15" '
            f'font-weight="bold" fill="#111111">The story repository: what Git holds, '
            f'and whose commit holds it</text>'
            f'<text x="{LEFT}" y="47" font-family="Helvetica" font-size="9.5" '
            f'fill="#555555">{esc("/".join(story.parts[-2:]))}, read at {esc(when)}. '
            f'Colour is the name on the commit that holds the file.</text>'
            f'<text x="{LEFT}" y="61" font-family="Helvetica" font-size="9.5" '
            f'fill="#555555">python3 shared_resources/diagrams/story_commits/'
            f'draw_story_commits.py ../stories/{esc(story.name)}</text>')
    body.append(head)

    def section(title, note=""):
        nonlocal y
        y += 13
        body.append(f'<line x1="{LEFT}" y1="{y - 10}" x2="{W - LEFT}" y2="{y - 10}" '
                    f'stroke="#cccccc" stroke-width="0.7"/>')
        body.append(f'<text x="{LEFT}" y="{y + 4}" font-family="Helvetica" '
                    f'font-size="11" font-weight="bold" fill="#111111">{esc(title)}'
                    f'</text>')
        if note:
            body.append(f'<text x="{WIDE_X + 10}" y="{y + 4}" font-family="Helvetica" '
                        f'font-size="8.6" fill="#555555">{esc(note)}</text>')
        y += 19

    def row(text, kind, note, mono=True):
        nonlocal y
        family = "Courier" if mono else "Helvetica"
        size = 8.8 if mono else 9.2
        body.append(f'<text x="{LEFT}" y="{y}" font-family="{family}" '
                    f'font-size="{size}" fill="{COLOUR[kind]}">{esc(text)}</text>')
        if note:
            body.append(f'<text x="{NOTE_X}" y="{y}" font-family="Helvetica" '
                        f'font-size="8.6" fill="#555555">{esc(note)}</text>')
        y += LINE

    section(f"Git holds these {len(rows)} files", "the name on the last commit, and how "
                                                  "many commits that file has")
    for path, kind, note in rows:
        row(path, kind, note)

    section(f"Git is told to ignore {ignored_count} files on disk",
            "the rule, and how many files it is keeping out; a rule matching "
            "nothing here is left out")
    for rule, count in rules:
        row(rule, NONE, f"{count} file(s)")

    section("Uncommitted at this moment",
            "a round still running puts its work here; read this section again "
            "when it ends")
    if theirs:
        row(f"{len(theirs)} path(s) an agent wrote: commit_round.py commits them as "
            f"that agent", AGENT, "", mono=False)
        for path in theirs:
            row("  " + path, AGENT, "")
    if mine:
        row(f"{len(mine)} path(s) outside every agent's folder, or a document in a "
            f"folder with nothing else waiting: yours", AUTHOR, "", mono=False)
        for path in mine:
            row("  " + path, AUTHOR, "")
    if not (mine or theirs):
        row("nothing: every file Git tracks is in a commit", META, "", mono=False)

    section("Colours")
    for kind in (AUTHOR, AGENT, META, NONE):
        body.append(f'<rect x="{LEFT}" y="{y - 7}" width="9" height="9" '
                    f'fill="{COLOUR[kind]}"/>')
        body.append(f'<text x="{LEFT + 15}" y="{y}" font-family="Helvetica" '
                    f'font-size="9" fill="#333333">{esc(LABEL[kind])}</text>')
        y += 14

    height = int(y + 18)
    top = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{height}" '
           f'viewBox="0 0 {W} {height}"><rect width="{W}" height="{height}" '
           f'fill="#ffffff"/>')
    return top + "\n".join(body) + "</svg>"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("story", help="the story's folder, which holds manuscript/")
    ap.add_argument("-o", "--out", default=str(HERE.parent / "STORY_COMMITS.pdf"))
    a = ap.parse_args(argv)
    story = pathlib.Path(a.story).resolve()
    if not (story / ".git").exists():
        sys.exit(f"draw_story_commits: {story} is not a repository")
    agents = [d.name for d in sorted(story.iterdir()) if (d / "output").is_dir()]
    rows = tracked(story, agents)
    rules, count = ignored(story)
    mine, theirs = waiting(story)
    # The reader works in Eastern time, and the machine this runs on is set to it.
    when = (datetime.datetime.now().strftime("%-I:%M %p Eastern on %-d %B %Y")
            .replace("AM", "am").replace("PM", "pm"))
    body = page(story, rows, rules, count, mine, theirs, when)
    out = pathlib.Path(a.out)
    out.with_suffix(".svg").write_text(body)
    cairosvg.svg2pdf(bytestring=body.encode("utf-8"), write_to=str(out))
    print(f"{out}  ({len(rows)} tracked, {count} ignored, "
          f"{len(mine) + len(theirs)} uncommitted)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
