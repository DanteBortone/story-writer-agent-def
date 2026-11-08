#!/usr/bin/env python3
"""The folders a story writing domain has on a Mac, and who may write each one.

    python3 shared_resources/diagrams/story_layout/draw_story_layout.py [-o OUT.pdf]

This is a design document, not a measurement: it draws the layout as decided, so that
the layout can be read and argued with before any of it is created. The page that
measures what is actually on a machine is the Meta-Agent's filesystem map.

What it draws: the three repositories beside each other, the five auditors' folders
inside the story, each auditor's own source document in the folder it writes, and the
one set of folders an auditor sees inside its container, assembled from two of the
repositories by its binds.
"""
import argparse
import pathlib
import cairosvg

# One row of the page: how deep it sits, what it says, which colour it takes, and the
# note that goes in the right-hand column.
DEF = "def"        # story-writer-agent-def: how an agent works, whatever the story
STORY = "story"    # stories/known: what this story is
META = "meta"      # meta-agent: the agent that maintains the system
MACHINE = "mach"   # outside every repository: this machine only
PLAIN = "plain"    # a folder that is no repository

COLOUR = {DEF: "#1d6f42", STORY: "#7a3e9d", META: "#0b5394",
          MACHINE: "#9a6700", PLAIN: "#444444"}
LABEL = {DEF: "story-writer-agent-def", STORY: "stories/known",
         META: "meta-agent", MACHINE: "on disk, and Git does not track it",
         PLAIN: "a plain folder, no repository of its own"}

ROWS = [
    (0, "~/Documents/Personal/agent_work/", MACHINE, "the layout root"),
    (1, "meta-agent/", META, "this agent, and the general rules every agent reads"),
    (1, "story-writer-agent-def/", DEF, "how each agent works, whatever the story"),
    (2, "shared_resources/", DEF, "what every agent of this domain reads or runs"),
    (3, "DOMAIN_RULES.md", DEF, "reading, editing, routing, permission"),
    (3, "audit_workflow.md", DEF, "what a round does, step by step"),
    (3, "findings_register_template.md", DEF, "the shape of the merged note list"),
    (3, "run_round.py", DEF, "starts the five auditors and waits for them"),
    (3, "merge_audits.py", DEF, "collects their audits into the register"),
    (3, "check_manuscript.py", DEF, "checks what the writer returns before it is kept"),
    (3, "commit_round.py", DEF, "commits each agent's folder, one diff each"),
    (3, "diagrams/story_layout/", DEF, "this page"),
    (2, "world_rules/rules/AGENT_TYPE_RULES.md", DEF, "one folder per agent type, eight of them"),
    (2, "plot_themes_characters/rules/", DEF, ""),
    (2, "story_sequence/rules/", DEF, ""),
    (2, "reader_mind_map/", DEF, ""),
    (3, "rules/AGENT_TYPE_RULES.md", DEF, ""),
    (3, "reader_knowledge_procedure.md", DEF, "how reader knowledge is audited"),
    (2, "style/", DEF, ""),
    (3, "rules/AGENT_TYPE_RULES.md", DEF, ""),
    (3, "general/general_style.md", DEF, "kept for every story: the style auditor writes it"),
    (2, "editor/", DEF, ""),
    (3, "rules/AGENT_TYPE_RULES.md", DEF, ""),
    (3, "brief_template.md", DEF, "the shape of a plan for one change"),
    (2, "writer/rules/AGENT_TYPE_RULES.md", DEF, "what you paste to the writer"),
    (2, "meta/rules/AGENT_TYPE_RULES.md", DEF, "this agent, when it works on the domain"),
    (2, "QUESTIONS.yaml", DEF, "the domain's decisions, with what prompted each"),
    (1, "stories/", PLAIN, "one repository per story under it"),
    (2, "known/", STORY, "this story, and its own Git history"),
    (3, "PROJECT_RULES.md", STORY, "what holds for every agent of this story"),
    (3, "README.md", STORY, "what is in the story, and where"),
    (3, "manuscript/known.md", STORY, "one file: Git holds every version of it"),
    (3, "findings_register.md", MACHINE, "this round's audits, merged; the next round replaces it"),
    (3, "decisions/author_decisions.md", STORY, "the author's rulings; the editor writes two of its four tables"),
    (3, "world_rules/", STORY, "one folder per auditor, five of them"),
    (4, "CLAUDE.md", STORY, "imports the four rule layers, holds nothing itself"),
    (4, "THIS_AGENTS_RULES.md", STORY, "empty: this agent's own to write"),
    (4, "output/world_rules.md", STORY, "the document it keeps, named after it"),
    (4, "output/world_rules_audit.md", MACHINE, "what it found this round, with paragraph codes"),
    (4, "output/commit_message.txt", STORY, "why it changed its document, which the commit takes"),
    (4, "comms/inbox/", MACHINE, "a one-time instruction you leave it"),
    (4, "scratch/", MACHINE, "deletable, and Git ignores it"),
    (3, "plot_themes_characters/", STORY, "the same four things inside"),
    (3, "story_sequence/", STORY, ""),
    (3, "reader_mind_map/", STORY, "its source document is still the blank template"),
    (3, "style/", STORY, "writes story style here, general style in the domain"),
    (3, "editor/", STORY, "reads everything, writes only its briefs"),
    (4, "output/<idea>.md", STORY, "a brief: what each agent must change, in what order"),
    (1, "system/", MACHINE, "this machine only, in no repository"),
    (2, "config.yaml", MACHINE, "the layout root, the domain, the token's path"),
    (2, "homes/<agent>/", MACHINE, "one sign-in and transcript store per agent"),
    (2, "locks/<agent>.lock", MACHINE, "held while that auditor commits"),
]

# What one auditor sees inside its container, and in which mode. The two repositories
# are assembled into one set of folders by the binds, which is why the registry's own
# paths need no root in front of them.
CONTAINER = [
    ("/work/shared_resources/", "read-only: what holds for every story agent", DEF),
    ("/skills/core/", "read-only: the writing skill and the sleep skill, from the Meta-Agent", META),
    ("/work/PROJECT_RULES.md", "read-only: what holds for every agent of this story", STORY),
    ("/work/rules/AGENT_TYPE_RULES.md", "read-only: its own type's, bound from its folder", DEF),
    ("/work/general/general_style.md", "read-write for the style auditor alone", DEF),
    ("/work/manuscript/known.md", "read-only: the commit the round was started from", STORY),
    ("/work/story_sources/<other four>/", "read-only: the other auditors' sources", STORY),
    ("/work/story_sources/<its own>/", "read-write: the one source it maintains", STORY),
    ("/work/<its own folder>/", "read-write: its notes, its scratch, its inbox", STORY),
    ("/work/inbox/<each agent>/", "read-write, the editor alone: where a brief is handed on", STORY),
    ("/work/decisions/", "read-write for the editor alone: the author's rulings", STORY),
    ("/claude_home", "read-write: its own sign-in and transcripts", MACHINE),
]

W = 612
LEFT, TOP, LINE = 28, 64, 15.2
INDENT = 13
NOTE_X = 332
# The page is as tall as its three sections make it, so a row added above never pushes
# the last colour off the bottom, which it did twice while this page was being drawn.
H = int(TOP + LINE * (len(ROWS) + len(CONTAINER)) + 14 * len(COLOUR) + 94)


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def svg():
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
         f'viewBox="0 0 {W} {H}">',
         f'<rect width="{W}" height="{H}" fill="#ffffff"/>',
         f'<text x="{LEFT}" y="30" font-family="Helvetica" font-size="15" '
         f'font-weight="bold" fill="#111111">The story writing domain on the Mac: '
         f'the folders, and who writes each one</text>',
         f'<text x="{LEFT}" y="47" font-family="Helvetica" font-size="9.5" '
         f'fill="#555555">Colour is the repository a path belongs to. A note in the '
         f'right column says what the path is for. Drawn as decided, not measured.</text>']

    y = TOP
    for depth, text, kind, note in ROWS:
        x = LEFT + depth * INDENT
        weight = "bold" if text.endswith("/") and depth <= 1 else "normal"
        o.append(f'<text x="{x}" y="{y}" font-family="Courier" font-size="9.6" '
                 f'font-weight="{weight}" fill="{COLOUR[kind]}">{esc(text)}</text>')
        if note:
            o.append(f'<text x="{NOTE_X}" y="{y}" font-family="Helvetica" '
                     f'font-size="8.6" fill="#555555">{esc(note)}</text>')
        y += LINE

    y += 14
    o.append(f'<line x1="{LEFT}" y1="{y - 10}" x2="{W - LEFT}" y2="{y - 10}" '
             f'stroke="#cccccc" stroke-width="0.7"/>')
    o.append(f'<text x="{LEFT}" y="{y + 4}" font-family="Helvetica" font-size="11" '
             f'font-weight="bold" fill="#111111">What one auditor sees inside its '
             f'container</text>')
    y += 20
    for path, mode, kind in CONTAINER:
        o.append(f'<text x="{LEFT}" y="{y}" font-family="Courier" font-size="9.2" '
                 f'fill="{COLOUR[kind]}">{esc(path)}</text>')
        o.append(f'<text x="{NOTE_X}" y="{y}" font-family="Helvetica" font-size="8.6" '
                 f'fill="#555555">{esc(mode)}</text>')
        y += LINE

    y += 16
    o.append(f'<line x1="{LEFT}" y1="{y - 10}" x2="{W - LEFT}" y2="{y - 10}" '
             f'stroke="#cccccc" stroke-width="0.7"/>')
    o.append(f'<text x="{LEFT}" y="{y + 4}" font-family="Helvetica" font-size="11" '
             f'font-weight="bold" fill="#111111">Colours</text>')
    y += 20
    for kind in (META, DEF, STORY, PLAIN, MACHINE):
        o.append(f'<rect x="{LEFT}" y="{y - 7}" width="9" height="9" '
                 f'fill="{COLOUR[kind]}"/>')
        o.append(f'<text x="{LEFT + 15}" y="{y}" font-family="Helvetica" '
                 f'font-size="9" fill="#333333">{esc(LABEL[kind])}</text>')
        y += 14

    o.append('</svg>')
    return "\n".join(o)


def main():
    ap = argparse.ArgumentParser()
    here = pathlib.Path(__file__).resolve().parent
    ap.add_argument("-o", "--out", default=str(here / "STORY_LAYOUT.pdf"))
    a = ap.parse_args()
    out = pathlib.Path(a.out)
    body = svg()
    (out.with_suffix(".svg")).write_text(body)
    cairosvg.svg2pdf(bytestring=body.encode("utf-8"), write_to=str(out))
    print(f"{out}  ({len(ROWS)} paths, {len(CONTAINER)} binds)")


if __name__ == "__main__":
    main()
