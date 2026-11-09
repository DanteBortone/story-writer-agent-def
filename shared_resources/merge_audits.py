#!/usr/bin/env python3
"""Collect one round's audits into the findings register the user rules on.

    python3 shared_resources/merge_audits.py <story folder> [-o FILE]

**On your Mac:** on the host, from this repository, or through `run_round.py`, which
calls it when the auditors have finished. It prints how many findings it collected, from
how many auditors, and how many paragraphs more than one auditor wrote about.

Each auditor writes `output/<its folder's name>_audit.md` holding a table, one finding
per row: the paragraph code, a quote, the requirement it breaks, what is wrong, the
change proposed, and `blocking` or `ordinary`. This reads those tables, sorts the
findings by where the passage falls in the manuscript, numbers them, and writes
`findings_register.md` at the top of the story.

What it does not do is decide anything. Where two auditors have written about one
paragraph it marks the overlap, because two findings on a paragraph often sit happily
together and telling the difference means reading what each one asks for. The user rules
on those rows; nothing here reads the story.
"""
import argparse
import pathlib
import re
import sys

COLUMNS = ["paragraph", "quote", "requirement", "wrong", "proposed", "weight"]
HEADER = ("| Finding | Auditor | Paragraph | Quote | Requirement | "
          "What is wrong, and the change proposed | Weight | Also on this paragraph | Status |")
RULE = "| --- | --- | --- | --- | --- | --- | --- | --- | --- |"
NUMBERS = re.compile(r"\d+")


# What a column may be called. An auditor writes its own table, and four of them wrote
# four shapes: a leading number column, "Rank" for the weight, "Change proposed" either
# way round, and one that put what is wrong and the change into a single column. The
# merge reads the header rather than counting positions, because a row read by position
# puts the row number where the paragraph code should be and nothing says so.
HEADINGS = {
    "paragraph": "paragraph", "paragraph code": "paragraph", "locator": "paragraph",
    "quote": "quote", "locator and quote": "quote",
    "requirement": "requirement", "rule": "requirement", "requirement broken": "requirement",
    "what is wrong": "wrong", "issue": "wrong", "problem": "wrong",
    "what is wrong, and the change proposed": "wrong",
    "issue and recommended direction": "wrong",
    "proposed change": "proposed", "change proposed": "proposed",
    "proposed": "proposed", "proposed fix": "proposed", "suggested fix": "proposed",
    "weight": "weight", "rank": "weight", "severity": "weight",
    "#": None, "no": None, "n": None, "finding": None,      # a number column, dropped
}
NEEDED = ("paragraph", "wrong")

# Why an audit holds no finding, where the table it holds is one this can read.
NOTHING = "raised no finding"


def table_cells(line):
    """One Markdown table row as its cells, or None where the line is not one."""
    line = line.strip()
    if not line.startswith("|"):
        return None
    cells = [c.strip() for c in line.strip("|").split("|")]
    if not any(cells) or all(set(c) <= set("-: ") for c in cells):
        return None                                   # a blank row, or a header's rule
    return cells


def header_map(cells):
    """What each column of a header row holds, by the name written above it. None where
    the header names something this does not know, which is reported rather than
    guessed at."""
    mapped, seen = [], set()
    for cell in cells:
        key = HEADINGS.get(cell.strip().lower().rstrip(":"), False)
        if key is False:
            return None
        mapped.append(key)
        if key:
            seen.add(key)
    return mapped if all(n in seen for n in NEEDED) else None


def findings_in(text):
    """The findings one audit holds, read by its own header, and why where none are.

    An audit may hold several tables, and anything between them is skipped, so an
    auditor may explain itself around its table without the explanation reaching the
    register.
    """
    found, mapped, saw_table = [], None, False
    for line in text.splitlines():
        cells = table_cells(line)
        if cells is None:
            continue
        saw_table = True
        header = header_map(cells)
        if header:
            mapped = header
            continue
        if mapped is None:
            continue                       # rows before any header this can read
        finding = {k: "" for k in COLUMNS}
        for key, cell in zip(mapped, cells):
            if key and not finding[key]:
                finding[key] = cell
        if finding["paragraph"]:
            found.append(finding)
    if found:
        return found, None
    if not saw_table:
        return [], "holds no table row"
    if mapped is not None:
        return [], NOTHING
    return [], ("holds a table whose header this does not know: name the columns as the "
                "round's workflow gives them")


def findings(story):
    """One list of findings, each knowing the auditor whose folder it was read from.

    Beside it, the auditors whose audit could not be read, and the auditors who wrote a
    table this can read and put no row in it. The third list is not the second: an audit
    with the round's own header and no findings is a round's clean result, and reporting
    it as unreadable sends the auditor looking for a fault in a file that has none.
    """
    collected, unreadable, silent = [], [], []
    for folder in sorted(d for d in story.iterdir() if (d / "output").is_dir()):
        # An agent that keeps no document of its own name audits nothing, so it is not
        # missing from a round: the editor is the one such agent today.
        if not (folder / "output" / f"{folder.name}.md").is_file():
            continue
        path = folder / "output" / f"{folder.name}_audit.md"
        if not path.is_file():
            unreadable.append((folder.name, "wrote no audit this round"))
            continue
        found, why = findings_in(path.read_text())
        if why == NOTHING:
            silent.append(folder.name)
            continue
        if why:
            unreadable.append((folder.name, f"{path.name} {why}"))
            continue
        for finding in found:
            finding["auditor"] = folder.name
            collected.append(finding)
    return collected, unreadable, silent


def in_order(finding):
    """By where the passage falls in the manuscript. A paragraph code carries one number
    per level, as `C01-P004` carries the chapter and then the paragraph, so the numbers
    are compared in order and not as text: `C01-P010` follows `C01-P009`, and a code
    with no number at all falls to the end rather than to the front."""
    numbers = tuple(int(n) for n in NUMBERS.findall(finding["paragraph"] or ""))
    return (not numbers, numbers, finding["paragraph"], finding["auditor"])


def register(story, commit, collected, unreadable, silent=()):
    shared = {}
    for finding in collected:
        shared.setdefault(finding["paragraph"], []).append(finding["auditor"])
    lines = [f"# Findings register: {story.name}", "",
             f"The manuscript this round was read at: `{commit}`.", "",
             f"{len(collected)} finding(s) from "
             f"{len({f['auditor'] for f in collected})} auditor(s). A paragraph more than "
             f"one auditor wrote about is marked in the last column but one: read those "
             f"rows together and rule on them before anything goes to the writer.", "",
             HEADER, RULE]
    for i, finding in enumerate(sorted(collected, key=in_order), start=1):
        others = [a for a in shared.get(finding["paragraph"], []) if a != finding["auditor"]]
        lines.append("| " + " | ".join([
            f"F-{i:03d}", finding["auditor"], finding["paragraph"], finding["quote"],
            finding["requirement"],
            f"{finding['wrong']} Proposed: {finding['proposed']}".strip(),
            finding["weight"] or "ordinary",
            ", ".join(sorted(set(others))) or "", "PROPOSED"]) + " |")
    if unreadable:
        lines += ["", "## What was not read", ""]
        lines += [f"* **{name}**: {why}." for name, why in unreadable]
    if silent:
        lines += ["", "## Who raised nothing", ""]
        lines += [f"* **{name}**: wrote its table and put no row in it, so it raised no "
                  f"finding this round." for name in silent]
    lines += ["", "The statuses run `PROPOSED` to `ACCEPTED` or `REJECTED`, then "
              "`IMPLEMENTED`, then `VERIFIED`. A rejected row stays here with its reason.",
              ""]
    return "\n".join(lines)


def head_commit(story):
    git = story / ".git"
    head = (git / "HEAD").read_text().strip() if (git / "HEAD").is_file() else ""
    if head.startswith("ref: "):
        ref = git / head[5:]
        return ref.read_text().strip()[:7] if ref.is_file() else "unknown"
    return head[:7] or "unknown"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("story")
    ap.add_argument("-o", "--out", help="where to write it (default: in the story)")
    a = ap.parse_args(argv)
    story = pathlib.Path(a.story).resolve()
    if not (story / "manuscript").is_dir():
        sys.exit(f"merge_audits: {story} holds no manuscript/, so it is not a story folder")

    collected, unreadable, silent = findings(story)
    out = pathlib.Path(a.out) if a.out else story / "findings_register.md"
    out.write_text(register(story, head_commit(story), collected, unreadable,
                            silent))
    shared = sum(1 for p, who in
                 {f["paragraph"]: {g["auditor"] for g in collected
                                   if g["paragraph"] == f["paragraph"]}
                  for f in collected}.items() if len(who) > 1)
    print(f"{out}: {len(collected)} finding(s) from "
          f"{len({f['auditor'] for f in collected})} auditor(s), "
          f"{shared} paragraph(s) more than one auditor wrote about")
    for name, why in unreadable:
        print(f"  not read: {name}: {why}")
    for name in silent:
        print(f"  no finding: {name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
