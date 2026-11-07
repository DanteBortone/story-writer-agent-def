#!/usr/bin/env python3
"""Run one round of auditors over a story, each in its own container.

    python3 shared_resources/run_round.py <story folder> [--print] [--only NAME]

**On your Mac:** on the host, from this repository. It starts one container per auditor
named in the story's `agent_registry.yaml`, all five at once, waits for them, and then
merges their notes into `findings_register.md` at the top of the story.

Each container gets only what that auditor may see: this repository's shared rules and
its own type's rules read-only, the manuscript read-only at the commit the round starts
from, the other auditors' documents read-only, its own folder and its own document
read-write. The write boundary is the image's own guard, as on the cluster; this script
decides what is bound, not what may be written inside it.

`--print` writes no container: it prints the command for each auditor, which is how the
binds are read before anything runs. `--only NAME` runs one auditor.

The sign-in token is read from the path `system/config.yaml` names as `story.token`, a
file no container binds, and passed in the environment as CLAUDE_CODE_OAUTH_TOKEN. With
no token the script stops and says so, because five containers would each stop at a
sign-in prompt no one is watching.
"""
import argparse
import os
import pathlib
import shlex
import subprocess
import sys

try:
    import yaml
except ModuleNotFoundError:          # a Mac's own Python carries no PyYAML
    yaml = None

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import merge_audits  # noqa: E402

HERE = pathlib.Path(__file__).resolve().parents[1]     # the domain repository
WORKDIR = "/work"
# What an auditor may call. `dontAsk` denies a call this list does not cover rather
# than asking, and nobody is watching to answer: an auditor that cannot write is an
# auditor that reports nothing.
TOOLS = "Read,Write,Edit,Glob,Grep,LS,TodoWrite"
PROMPT = ("Audit the manuscript at ../manuscript/ against the document you maintain, "
          "following your own rules and ../shared_resources/audit_workflow.md, and "
          "write what you find into output/{name}_audit.md in the table that "
          "workflow gives. Change nothing else, and commit nothing.")


def fail(message):
    sys.exit(f"run_round: {message}")


def token_path(root):
    """Where the sign-in token is kept, which is the machine's business and not this
    repository's. STORY_TOKEN names the file, or `system/story_token` is it, or, where
    this machine's Python has PyYAML, `system/config.yaml` names it as story.token. The
    file itself is bound into no container: only what it holds is passed in."""
    named = os.environ.get("STORY_TOKEN")
    if named:
        return pathlib.Path(named)
    beside = root / "system" / "story_token"
    if beside.is_file():
        return beside
    settings = root / "system" / "config.yaml"
    if yaml and settings.is_file():
        doc = yaml.safe_load(settings.read_text()) or {}
        named = (doc.get("story") or {}).get("token")
        if named:
            return pathlib.Path(named)
    return beside


def from_registry(story):
    """The auditors the story's registry names, by the folder each works in: the folder
    is read from the document the entry may change, `story_sources/<folder>/<document>`,
    because the entry's key names the role and the folder names the place."""
    doc = yaml.safe_load((story / "agent_registry.yaml").read_text())
    found = {}
    for entry in (doc.get("agents") or {}).values():
        for path in entry.get("can_modify") or []:
            parts = str(path).split("/")
            if parts[0] == "story_sources" and len(parts) >= 3:
                found[parts[1]] = entry
    return found


def from_folders(story):
    """The same list read from the story itself: a folder that holds `output/` is an
    agent's. It is what runs where this machine's Python has no PyYAML, and it can
    include a folder the registry has not got, which the caller is told about."""
    return {d.name: {} for d in sorted(story.iterdir()) if (d / "output").is_dir()}


def auditors(story):
    on_disk = from_folders(story)
    if not yaml:
        print("note: this Python has no PyYAML, so the auditors are read from the "
              "story's folders rather than from its registry")
        found = on_disk
    else:
        found = from_registry(story)
        for name in sorted(set(on_disk) - set(found)):
            print(f"note: {name}/ holds an output folder and the registry gives it no "
                  f"document, so it is not run")
    if not found:
        fail(f"{story} has no agent that maintains a source document")
    for name in found:
        if name not in on_disk:
            fail(f"{story}/{name}/output is missing, and an agent's document belongs in it")
    return found


def binds(story, name):
    """Source, destination and mode, in the order the container reads them."""
    folder = story / name
    rows = [(HERE / "shared_resources", f"{WORKDIR}/shared_resources", "ro"),
            (HERE / name / "rules", f"{WORKDIR}/rules", "ro"),
            (story / "agent_registry.yaml", f"{WORKDIR}/agent_registry.yaml", "ro"),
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


def command(story, name, token, image, write_markers=True):
    rows = binds(story, name)
    if write_markers:
        mark(rows)
    cmd = ["docker", "run", "--rm", "-i",
           "-v", f"{story.parent.parent}/system/homes/{name}:/claude_home:rw"]
    for src, dst, mode in rows:
        cmd += ["-v", f"{src}:{dst}:{mode}"]
    cmd += ["--env", f"CLAUDE_CODE_OAUTH_TOKEN={token}",
            "--env", f"AGENT_WORKDIR={WORKDIR}/{name}",
            # The agent works in its own folder, where its CLAUDE.md is: a session
            # started a level up reads no rule file at all.
            "-w", f"{WORKDIR}/{name}", image,
            "-p", PROMPT.format(name=name), "--permission-mode", "dontAsk",
            "--allowedTools", TOOLS]
    return cmd


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("story", help="the story's folder, which holds agent_registry.yaml")
    ap.add_argument("--print", dest="show", action="store_true",
                    help="print each container's command and start nothing")
    ap.add_argument("--only", help="run the one auditor of this name")
    # The same image the Meta-Agent's own launcher starts, which AGENT_IMAGE names on
    # a machine that has moved off the default tag.
    ap.add_argument("--image", default=os.environ.get("AGENT_IMAGE", "agent_base:0.1.21"))
    a = ap.parse_args(argv)

    story = pathlib.Path(a.story).resolve()
    if not (story / "agent_registry.yaml").is_file():
        fail(f"{story} holds no agent_registry.yaml, so it is not a story folder")
    root = story.parent.parent
    names = sorted(auditors(story))
    if a.only:
        if a.only not in names:
            fail(f"{a.only} is not one of {', '.join(names)}")
        names = [a.only]

    token = ""
    if not a.show:
        path = token_path(root)
        if not path.is_file():
            fail(f"no sign-in token at {path}: make one with `claude setup-token`, write "
                 f"it there, and a container will stop at a sign-in nobody is watching "
                 f"until you do (STORY_TOKEN names it elsewhere)")
        token = path.read_text().strip()

    started = {}
    for name in names:
        cmd = command(story, name, token or "${CLAUDE_CODE_OAUTH_TOKEN}", a.image,
                      write_markers=not a.show)
        if a.show:
            print(f"\n# {name}\n" + " \\\n  ".join(shlex.quote(c) for c in cmd))
            continue
        log = (story / name / "output" / "session.log").open("w")
        started[name] = (subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT), log)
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
