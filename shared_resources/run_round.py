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
import merge_audits  # noqa: E402

HERE = pathlib.Path(__file__).resolve().parents[1]     # the domain repository
WORKDIR = "/work"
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


def binds(story, name):
    """Source, destination and mode, in the order the container reads them."""
    folder = story / name
    rows = [(HERE / "shared_resources", f"{WORKDIR}/shared_resources", "ro"),
            (HERE / name / "rules", f"{WORKDIR}/rules", "ro"),
            (story / "PROJECT_RULES.md", f"{WORKDIR}/PROJECT_RULES.md", "ro"),
            (story / "manuscript", f"{WORKDIR}/manuscript", "ro"),
            (folder, f"{WORKDIR}/{name}", "rw")]
    for other in sorted(d.name for d in story.iterdir() if (d / "output").is_dir()):
        mode = "rw" if other == name else "ro"
        rows.append((story / other / "output", f"{WORKDIR}/story_sources/{other}", mode))
    # What this type carries for every story, beside its rules: a procedure it follows,
    # read-only, and the one document it keeps across stories, which it writes. Both are
    # folders rather than files, because the guard marks a writable bind by the file it
    # finds inside it and a bind of one file has no inside.
    for carried in sorted(d for d in (HERE / name).iterdir()
                          if d.is_dir() and d.name != "rules"):
        mode = "rw" if carried.name == "general" else "ro"
        rows.append((carried, f"{WORKDIR}/{carried.name}", mode))
    for carried in sorted((HERE / name).glob("*.md")):
        rows.append((carried, f"{WORKDIR}/{carried.name}", "ro"))
    for name_ in ("findings_register.md", "author_decisions.md", "author_locks.md"):
        beside = story / name_
        if beside.is_file():
            rows.append((beside, f"{WORKDIR}/{name_}", "ro"))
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
    cmd = ["docker", "run", "--rm", "-i" if not (remote or talk) else "-it",
           "-v", f"{story.parent.parent}/system/homes/{name}:/claude_home:rw"]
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

    if (a.talk or a.remote) and len(names) == 1:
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
            started[name] = (subprocess.Popen(cmd, stdout=log,
                                              stderr=subprocess.STDOUT), log)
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
    return merge_audits.main([str(story)])


if __name__ == "__main__":
    sys.exit(main())
