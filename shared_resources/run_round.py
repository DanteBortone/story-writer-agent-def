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

import yaml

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


def config(root):
    """The machine's settings, which hold the token's path and nothing this repository
    should carry: a machine is not a domain."""
    path = root / "system" / "config.yaml"
    if not path.is_file():
        fail(f"{path} is missing, so the token's path is not known")
    return yaml.safe_load(path.read_text()) or {}


def auditors(story):
    """The agents of this story that maintain a document and audit the manuscript, by the
    name of the folder each one works in. The folder is read from the document the entry
    may change, `story_sources/<folder>/<document>`, rather than from the entry's own key,
    because the key names the role and the folder names the place."""
    doc = yaml.safe_load((story / "agent_registry.yaml").read_text())
    found = {}
    for entry in (doc.get("agents") or {}).values():
        for path in entry.get("can_modify") or []:
            parts = str(path).split("/")
            if parts[0] == "story_sources" and len(parts) >= 3:
                found[parts[1]] = entry
    if not found:
        fail(f"{story}/agent_registry.yaml names no agent that maintains a source document")
    for name in found:
        if not (story / name).is_dir():
            fail(f"{story}/{name} is missing, and the registry gives an agent a document in it")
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
    extra = HERE / name
    for carried in sorted(p for p in extra.glob("*.md")):
        rows.append((carried, f"{WORKDIR}/{carried.name}", "rw" if name == "style" else "ro"))
    return rows


def command(story, name, token, image):
    rows = binds(story, name)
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
        token_path = ((config(root).get("story") or {}).get("token") or "")
        if not token_path or not pathlib.Path(token_path).is_file():
            fail("system/config.yaml names no readable story.token, and five containers "
                 "would each stop at a sign-in no one is watching")
        token = pathlib.Path(token_path).read_text().strip()

    started = {}
    for name in names:
        cmd = command(story, name, token or "${CLAUDE_CODE_OAUTH_TOKEN}", a.image)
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
