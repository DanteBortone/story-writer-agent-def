#!/usr/bin/env python3
"""Run one round of auditors over a story, each in its own container.

    python3 shared_resources/run_round.py <story folder> [--print] [--only NAME]

**On your Mac:** on the host, from this repository. It starts one container per agent
folder in the story, all of them at once, waits for them, and then merges their audits
into `findings_register.md` at the top of the story.

Each container gets only what that auditor may see: this repository's shared rules and
its own type's rules read-only, the manuscript read-only at the commit the round starts
from, the other auditors' documents read-only, its own folder and its own document
read-write. The write boundary is the image's own guard, as on the cluster; this script
decides what is bound, not what may be written inside it.

`--print` writes no container: it prints the command for each auditor, which is how the
binds are read before anything runs. `--only NAME` runs one auditor.

A round refuses to start while the story has uncommitted changes: the containers read
the working folder, and a check on what comes back compares it against the commit the
round started from. `author_commit.py` commits the author's own edits and
`commit_round.py` each agent's folder; `--uncommitted` starts anyway.

The sign-in token is read from `system/story_token`, or from the file STORY_TOKEN names,
and passed in the environment as CLAUDE_CODE_OAUTH_TOKEN. The file is bound into no
container. With no token the script stops and says so, because five containers would each
stop at a sign-in prompt no one is watching.

Nothing here needs a package the laptop has not got: the layout says which agents there
are, which folder each writes and which it reads, so there is no file to parse.
"""
import argparse
import os
import pathlib
import shlex
import subprocess
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import author_commit  # noqa: E402
import merge_audits  # noqa: E402

HERE = pathlib.Path(__file__).resolve().parents[1]     # the domain repository
WORKDIR = "/work"
# The folder holding the author's decisions, beside the manuscript. It is a folder and
# not a file at the top of the story because the editor writes it: see `binds`.
DECISIONS = "decisions"
# What an auditor may call. `dontAsk` denies a call this list does not cover rather
# than asking, and nobody is watching to answer: an auditor that cannot write is an
# auditor that reports nothing.
TOOLS = "Read,Write,Edit,Glob,Grep,LS,TodoWrite"
PROMPT = ("Read comms/inbox/ in your own folder first and act on any item that "
          "carries a brief the author approved, then "
          "audit the manuscript at ../manuscript/ against the document you maintain, "
          "following your own rules and ../shared_resources/audit_workflow.md. Write "
          "what you find into output/{name}_audit.md in the table that workflow gives. "
          "You may also write output/{name}.md, the document you maintain, and "
          "output/commit_message.txt saying why you changed it. Write nothing else, "
          "and run no Git command.")


def fail(message):
    sys.exit(f"run_round: {message}")


def token_path(root):
    """Where the sign-in token is kept, which is the machine's business and not this
    repository's: STORY_TOKEN names the file, or `system/story_token` is it. Only what
    the file holds is passed to a container; the file itself is bound nowhere."""
    named = os.environ.get("STORY_TOKEN")
    return pathlib.Path(named) if named else root / "system" / "story_token"


def agents(story):
    """Every agent of this story, by the name of the folder it works in. A folder that
    holds `output/` is an agent's, and the domain has a folder of the same name holding
    that type's rules: the layout is the whole of it, and no table repeats it. A folder
    the domain has no type for stops the round rather than running with no rules, which
    is what a misspelled folder name looks like."""
    found = [d.name for d in sorted(story.iterdir()) if (d / "output").is_dir()]
    if not found:
        fail(f"{story} has no agent folder: one folder per agent, each with an output/")
    for name in found:
        if not (HERE / name / "rules" / "AGENT_TYPE_RULES.md").is_file():
            fail(f"{story}/{name}/ is an agent folder and {HERE.name}/{name}/ is not a "
                 f"type, so that agent would start with no rules")
    return found


def auditors(story):
    """The agents a round runs: the ones that maintain a document and audit the
    manuscript against it. An auditor's document carries the name of the agent that
    keeps it, `world_rules/output/world_rules.md`, so an agent folder with no such file
    is one that audits nothing, which the editor is."""
    return [name for name in agents(story)
            if (story / name / "output" / f"{name}.md").is_file()]


def skills_folder(root):
    """Where the shared skills live: in the Meta-Agent's repository beside this one,
    whose clone may be called either `meta-agent` or `meta`. STORY_SKILLS names the
    folder on a machine that keeps it anywhere else. The domain keeps no copy: one
    source, read-only to every agent that reads it."""
    named = os.environ.get("STORY_SKILLS")
    if named:
        return pathlib.Path(named)
    for clone in ("meta-agent", "meta"):
        folder = (root / clone / "agent_def" / "shared_resources"
                  / "skills" / "repo" / "core")
        if folder.is_dir():
            return folder
    return None


def binds(story, name):
    """Source, destination and mode, in the order the container reads them."""
    folder = story / name
    rows = [(HERE / "shared_resources", f"{WORKDIR}/shared_resources", "ro"),
            # The two shared skills the domain's rules import, at the path they name.
            (skills_folder(story.parent.parent), "/skills/core", "ro"),
            (HERE / name / "rules", f"{WORKDIR}/rules", "ro"),
            (story / "PROJECT_RULES.md", f"{WORKDIR}/PROJECT_RULES.md", "ro"),
            (story / "manuscript", f"{WORKDIR}/manuscript", "ro"),
            (folder, f"{WORKDIR}/{name}", "rw")]
    for other in sorted(d.name for d in story.iterdir() if (d / "output").is_dir()):
        mode = "rw" if other == name else "ro"
        rows.append((story / other / "output", f"{WORKDIR}/story_sources/{other}", mode))
    # What this type carries for every story, beside its rules: a procedure it follows,
    # read-only, and the one document it keeps across stories, which it writes. Both are
    # folders rather than files, for the reason the author's decisions are in a folder
    # too: a file bound read-write does not survive being written.
    for carried in sorted(d for d in (HERE / name).iterdir()
                          if d.is_dir() and d.name != "rules"):
        mode = "rw" if carried.name == "general" else "ro"
        rows.append((carried, f"{WORKDIR}/{carried.name}", mode))
    for carried in sorted((HERE / name).glob("*.md")):
        rows.append((carried, f"{WORKDIR}/{carried.name}", "ro"))
    for name_ in ("findings_register.md", "author_locks.md"):
        beside = story / name_
        if beside.is_file():
            rows.append((beside, f"{WORKDIR}/{name_}", "ro"))
    # The author's decisions, read-only to every agent and read-write to the editor,
    # which writes two of the four tables from what the author settles with it
    # (`EDI-W01`). The folder is what makes that possible. A file bound read-write is
    # replaced by the first write, because the editing tools write a new file and rename
    # it over the old one, and the container is then left holding a bind to an inode the
    # Mac no longer has: the write succeeds, the agent reports the row as written, and
    # the author never sees it. A folder bind has no such trap, and the guard marks it
    # the way it marks every other writable folder.
    decisions = story / DECISIONS
    if decisions.is_dir():
        rows.append((decisions, f"{WORKDIR}/{DECISIONS}",
                     "rw" if name == "editor" else "ro"))
    # The editor is the one agent that hands work to the others, and an inbox is the
    # channel for it: it writes there and nowhere else in another agent's folder.
    if name == "editor":
        for other in sorted(d.name for d in story.iterdir() if (d / "output").is_dir()):
            if other == name:
                continue
            inbox = story / other / "comms" / "inbox"
            inbox.mkdir(parents=True, exist_ok=True)
            rows.append((inbox, f"{WORKDIR}/inbox/{other}", "rw"))
    return rows


def mark(rows):
    """The image's guard refuses to start when a folder bound read-write holds no
    `.allow_agent_work`: it is how a container is told that the folder is the agent's to
    write, and the Meta-Agent's own launcher writes it the same way."""
    for src, _, mode in rows:
        if mode == "rw" and src.is_dir():
            marker = src / ".allow_agent_work"
            if not marker.exists():
                marker.touch()


def decisions_in_place(story):
    """Stop while the author's decisions are still a file at the top of the story.

    The file moved into `decisions/` so that the editor can write two of its tables, and
    every agent now reads it at that path. A story left half moved would give the five
    auditors nothing to read and the editor nothing to write, so the move is asked for
    here, once, with the command that makes it."""
    old = story / "author_decisions.md"
    if (story / DECISIONS / "author_decisions.md").is_file():
        return
    if not old.is_file():
        return
    fail(f"{old.name} is still at the top of the story, and every agent now reads it in "
         f"{DECISIONS}/. Move it, which Git follows as a rename, and commit it with your "
         f"own next commit:\n"
         f"  cd {story}\n"
         f"  mkdir -p {DECISIONS} && git mv author_decisions.md {DECISIONS}/")


def committed(story, blocking=True, allow=False):
    """Stop a round that would read text no commit holds.

    A container reads the manuscript and the documents from the working folder rather
    than from a commit, so an uncommitted edit of the author's is text the register
    points at and the history does not hold, and an uncommitted change of an agent's is
    a round nobody has committed. Either way a check on what came back has no state to
    compare against. The author's own edits go in with `author_commit.py`, an agent's
    folder with `commit_round.py`, and this says which of the two is waiting.
    """
    mine, theirs = author_commit.split(story, author_commit.status(story))
    if not (mine or theirs):
        return
    # One command at a time, in the order they run: committing the round carries the
    # document an agent changed as well, so what is left of the author's is only known
    # after that. The author's own commit refuses while an agent's folder is uncommitted,
    # which is the same order said twice.
    if theirs:
        lines = [f"{len(theirs)} path(s) an agent wrote and nobody has committed: "
                 + ", ".join(theirs[:4]),
                 f"  python3 shared_resources/commit_round.py {story}",
                 "then start the round again: that commit may carry an agent's "
                 "document too, and what is left is yours."]
    else:
        lines = [f"{len(mine)} path(s) of your own, uncommitted: "
                 + ", ".join(mine[:4]),
                 f'  python3 shared_resources/author_commit.py {story} '
                 f'-m "what you changed"']
    text = "\n".join(lines)
    if allow or not blocking:
        print("note: the story has uncommitted changes, so this session reads text no "
              "commit holds\n" + text)
        return
    fail("the story has uncommitted changes, so a round would audit text no commit "
         "holds:\n" + text + "\n--uncommitted runs it anyway.")


def command(story, name, token, image, write_markers=True, remote=None, talk=False):
    """The one `docker run` for an agent.

    `talk` is a session you type into, and `remote` one you also reach from a phone or a
    browser. Both are given a terminal and no prompt, and neither is passed the setup
    token: Claude Code refuses the Remote Control bridge to a session that token
    authenticated, and a session you sit with signs in from its own /claude_home anyway.
    With neither, it is the unattended run of a round.
    """
    rows = binds(story, name)
    if write_markers:
        mark(rows)
    cmd = ["docker", "run", "--rm",
           "-v", f"{story.parent.parent}/system/homes/{name}:/claude_home:rw"]
    if remote or talk:
        # A session the author types into needs the terminal. An unattended one is
        # given neither `-i` nor a terminal: with `-i` the container's standard input
        # is a pipe from whatever started the round, Claude Code in print mode reads a
        # pipe to its end before it begins, and the end never comes, so the round waits
        # on the author's terminal until they press Ctrl-D.
        cmd.insert(3, "-it")
    for src, dst, mode in rows:
        cmd += ["-v", f"{src}:{dst}:{mode}"]
    if not (remote or talk):
        cmd += ["--env", f"CLAUDE_CODE_OAUTH_TOKEN={token}"]
    cmd += [
            "--env", f"AGENT_WORKDIR={WORKDIR}/{name}",
            # The agent works in its own folder, where its CLAUDE.md is: a session
            # started a level up reads no rule file at all.
            "-w", f"{WORKDIR}/{name}", image]
    if remote:
        cmd += ["--remote-control", f"{remote}{name}"]
    elif talk:
        pass                      # a session you type into takes no prompt and no flags
    else:
        cmd += ["-p", PROMPT.format(name=name), "--permission-mode", "dontAsk",
                "--allowedTools", TOOLS]
    return cmd


def setup_token(root, image):
    """Make the token in a container and write it where a round looks for it.

    `claude setup-token` is Claude Code's own command, and Claude Code is in the image
    rather than on the Mac. The guard refuses to start unless the working folder is a
    read-write mount carrying the marker, so this gives it a throwaway one and a home of
    its own: the token is the account's, and nothing of an agent's should be touched to
    make it.
    """
    work = root / "system" / "scratch" / "token_work"
    home = root / "system" / "homes" / "_token"
    for folder in (work, home):
        folder.mkdir(parents=True, exist_ok=True)
    (work / ".allow_agent_work").touch()
    cmd = ["docker", "run", "--rm", "-it",
           "-v", f"{home}:/claude_home:rw", "-v", f"{work}:/work:rw",
           "--env", "AGENT_WORKDIR=/work", "-w", "/work", image, "setup-token"]
    print("opening the sign-in: follow what it prints, then copy the token it gives you")
    try:
        subprocess.run(cmd, check=False)
    except FileNotFoundError:
        fail("docker is not on PATH: start Docker Desktop, or run this on the host "
             "rather than inside a container")
    token = input("\npaste the token here, then press return: ").strip()
    if len(token) < 20:
        fail(f"that is {len(token)} characters, which is not a token; nothing written")
    path = root / "system" / "story_token"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(token + "\n")
    path.chmod(0o600)
    print(f"written to {path}, {len(token)} characters, readable only by you")
    print("it covers every agent's unattended runs, and lasts about a year")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("story", help="the story's folder, which holds manuscript/")
    ap.add_argument("--print", dest="show", action="store_true",
                    help="print each container's command and start nothing")
    ap.add_argument("--only", action="append", metavar="NAME",
                    help="run this agent rather than every auditor; repeat it to name "
                         "several, which run together and are merged once")
    ap.add_argument("--skip", action="append", default=[], metavar="NAME",
                    help="leave this agent out, which is how a round runs without an "
                         "auditor whose document is not ready; repeat it for several")
    ap.add_argument("--setup-token", action="store_true", dest="setup_token",
                    help="make the sign-in token the unattended runs use, in a "
                         "container, and write it where they look for it")
    ap.add_argument("--talk", action="store_true",
                    help="a session you type into: with --only it starts there and then, "
                         "and without one it prints a command per agent, since each "
                         "wants a terminal of its own")
    ap.add_argument("--remote", nargs="?", const="Known-", metavar="PREFIX",
                    help="print the command for a session you drive from a phone or a "
                         "browser, one per auditor, each named with this prefix; it "
                         "starts nothing, because each one wants a terminal of its own")
    # The same image the Meta-Agent's own launcher starts, which AGENT_IMAGE names on
    # a machine that has moved off the default tag.
    ap.add_argument("--uncommitted", action="store_true",
                    help="start although the story has uncommitted changes, which "
                         "leaves the checks on what comes back nothing to compare "
                         "against")
    ap.add_argument("--image", default=os.environ.get("AGENT_IMAGE", "agent_base:0.1.21"))
    a = ap.parse_args(argv)

    story = pathlib.Path(a.story).resolve()
    if not (story / "manuscript").is_dir():
        fail(f"{story} holds no manuscript/, so it is not a story folder")
    root = story.parent.parent
    names = agents(story) if (a.remote or a.talk) else auditors(story)
    if a.only:
        unknown = [n for n in a.only if n not in names]
        if unknown:
            fail(f"{', '.join(unknown)} is not one of {', '.join(names)}")
        names = [n for n in names if n in a.only]
    if a.skip:
        unknown = [n for n in a.skip if n not in agents(story)]
        if unknown:
            fail(f"{', '.join(unknown)} is not an agent of this story")
        names = [n for n in names if n not in a.skip]
    if not names:
        fail("every agent was left out, so there is nothing to run")

    if a.setup_token:
        return setup_token(story.parent.parent, a.image)

    # Before any container starts: a round reads the working folder, so what it reads
    # has to be what the history holds. A session the author sits with is told rather
    # than stopped, because they are there to see it.
    # The domain's rules import two skills by path, so a container started without
    # them reads an import that reaches nothing and nobody is told.
    if skills_folder(root) is None:
        fail(f"the shared skills are not under {root}/meta-agent/ or {root}/meta/, and "
             f"every agent's rules import them: name the folder in STORY_SKILLS or put "
             f"the Meta-Agent's clone beside this domain")

    if not a.show:
        decisions_in_place(story)
        committed(story, blocking=not (a.talk or a.remote), allow=a.uncommitted)

    # `--print` prints and starts nothing, including here: a session the author would
    # have typed into is a command to read like any other.
    if (a.talk or a.remote) and len(names) == 1 and not a.show:
        one = names[0]
        cmd = command(story, one, "", a.image, talk=a.talk,
                      remote=a.remote if a.remote else None)
        where = ("in this terminal, and on claude.ai as "
                 f"{a.remote}{one}" if a.remote else "in this terminal")
        print(f"starting {one} {where}: type to it, and /exit when you are done")
        try:
            os.execvp(cmd[0], cmd)    # its terminal becomes this one
        except FileNotFoundError:
            fail("docker is not on PATH: start Docker Desktop, or run this on the host "
                 "rather than inside a container")

    if a.remote or a.talk:
        for name in names:
            cmd = command(story, name, "", a.image,
                          remote=a.remote if a.remote else None, talk=a.talk)
            # One line, however long: a command broken over several lines does not
            # survive being pasted, and these are meant to be pasted into a terminal
            # each.
            print(f"\n# {name}, in a terminal of its own\n"
                  + " ".join(shlex.quote(c) for c in cmd))
        return 0

    token = ""
    if not a.show:
        path = token_path(root)
        if not path.is_file():
            fail(f"no sign-in token at {path}: make one with `claude setup-token`, write "
                 f"it there, and a container will stop at a sign-in nobody is watching "
                 f"until you do (STORY_TOKEN names it elsewhere)")
        token = path.read_text().strip()
        # A setup token is long-lived but not forever, and the failure when it expires
        # is five containers refusing to authenticate at once. The file's age is the
        # only thing readable from here, so it is what gets reported.
        days = int((time.time() - path.stat().st_mtime) / 86400)
        if days > 300:
            print(f"note: the token in {path} was written {days} days ago; if a "
                  f"container cannot authenticate, make a new one with "
                  f"`claude setup-token`")

    started = {}
    for name in names:
        cmd = command(story, name, token or "${CLAUDE_CODE_OAUTH_TOKEN}", a.image,
                      write_markers=not a.show)
        if a.show:
            print(f"\n# {name}\n" + " \\\n  ".join(shlex.quote(c) for c in cmd))
            continue
        log = (story / name / "output" / "session.log").open("w")
        try:
            # Standard input is closed as well as unbound: either alone stops the
            # wait, and both together mean no way of starting a round can reintroduce it.
            started[name] = (subprocess.Popen(cmd, stdout=log,
                                              stderr=subprocess.STDOUT,
                                              stdin=subprocess.DEVNULL), log)
        except FileNotFoundError:
            log.close()
            fail("docker is not on PATH: start Docker Desktop, or run this on the host "
                 "rather than inside a container")
    if a.show:
        return 0

    bad = []
    for name, (process, log) in started.items():
        code = process.wait()
        log.close()
        print(f"{name}: exit {code}")
        if code:
            bad.append(name)
    if bad:
        fail(f"{len(bad)} auditor(s) ended badly: {', '.join(bad)}; "
             f"each one's output/session.log says what happened")
    print(f"{len(started)} auditor(s) finished")
    # The register is written even when an auditor wrote nothing: it names the auditor
    # that did, which is the only place that absence is visible.
    code = merge_audits.main([str(story)])
    draw_pages(story)
    return code


def draw_pages(story):
    """Redraw the page of every data file an auditor keeps, after the audits.

    A round gives an auditor no shell (`STO-K04`), so the drawing happens out here, and
    it happens at the end of every round so that a page is never older than the file it
    came from. It is not part of the round's result: a drawing that fails leaves the
    audits and the register as they are and says so, because a page is made again from a
    file that is still there."""
    script = (HERE / "shared_resources" / "diagrams" / "story_pages"
              / "draw_story_pages.py")
    print("\nthe pages drawn from the data files the auditors keep:")
    try:
        done = subprocess.run([sys.executable, str(script), str(story)],
                              capture_output=True, text=True, timeout=300)
    except (OSError, subprocess.SubprocessError) as why:
        print(f"  no page was drawn: {why}")
        return
    for line in (done.stdout + done.stderr).splitlines():
        print(f"  {line}" if not line.startswith("  ") else line)
    if done.returncode:
        print(f"  the drawing ended badly, exit {done.returncode}; the audits and the "
              f"register are unaffected and the pages are made again by the next round, "
              f"or by running that script on its own")


if __name__ == "__main__":
    sys.exit(main())
