#!/usr/bin/env python3
"""Checks on the drawing of a page from a data file, against a made-up story.

    python3 shared_resources/test_draw_story_pages.py

It builds a story folder in a temporary directory with one auditor, its document, its
audit and two data files, and reads what the drawing writes. Nothing here touches a real
story and nothing is committed.
"""
import pathlib
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "diagrams" / "story_pages"))
import draw_story_pages as D  # noqa: E402

failed = 0

TIMELINE = """# Ruth's illness

What the record says, and where.

| Order key | Chapter | Paragraph | Stage | Fact |
| --- | --- | --- | --- | --- |
| R010 | C04 | C04-P018 | Before | Lasagna in the freezer |
| R020 | C13 | C13-P009 | Conversion | Her Q source is gone |
| R030 | C13 | C13-P014 | After | "Eight, maybe" |

Anything after the table is the auditor's own note and does not reach the page.
"""

CURVE = """# The tension curve

How hard the reader is pulled.

| Order | Chapter | Paragraph | Mark | Tension | Label | Points to |
| --- | --- | --- | --- | --- | --- | --- |
| 0010 | C01 | C01-P001 | chapter | medium | The wrong signal | RM-L01 |
| 0020 | C01 | C01-P011 | moment | medium | A person near a resonator | RM-G01 |
| 0030 | C04 | C04-P002 | chapter | low | The sky they subtracted | RM-L04 |
| 0040 | C04 | C04-P009 | reveal | low | The sky was ON everywhere | RM-REV01 |
| 0050 | C04 | C04-P020 | chapter | high | And again, which forks the line | RM-L04 |
"""


def expect(cond, what, got=""):
    global failed
    print(("ok   " if cond else "FAIL ") + what)
    if not cond and got:
        print(f"     {got}")
    failed += 0 if cond else 1


def build(root):
    story = root / "known"
    (story / "manuscript").mkdir(parents=True)
    (story / "manuscript" / "known.md").write_text(
        "**[C01-P001]** One.\n\n**[C04-P018]** Four.\n\n**[C13-P009]** Thirteen.\n")
    out = story / "story_sequence" / "output"
    out.mkdir(parents=True)
    (out / "story_sequence.md").write_text("# The sequence\n\nSEQ-01: a requirement.\n")
    (out / "story_sequence_audit.md").write_text(
        "| Paragraph | Quote | Requirement | What is wrong | Change proposed | Weight |\n"
        "| --- | --- | --- | --- | --- | --- |\n")
    (out / "ruths_illness.md").write_text(TIMELINE)
    reader = story / "reader_mind_map" / "output"
    reader.mkdir(parents=True)
    (reader / "reader_mind_map.md").write_text("# The map\n")
    (reader / "reader_mind_map_tension.md").write_text(CURVE)
    return story


def main():
    with tempfile.TemporaryDirectory() as td:
        story = build(pathlib.Path(td))
        found = D.data_files(story)
        names = sorted(p.name for _, p in found)
        expect(names == ["reader_mind_map_tension.md", "ruths_illness.md"],
               f"the data files are found and nothing else is: {names}")
        expect(all(p.name not in ("story_sequence.md", "story_sequence_audit.md")
                   for _, p in found),
               "the document an auditor maintains and its audit are not data files")

        title, blurb, header, rows = D.read(story / "story_sequence" / "output"
                                            / "ruths_illness.md")
        expect(title == "Ruth's illness" and blurb.startswith("What the record"),
               f"the title line and the line under it are read: {title!r}")
        expect(len(rows) == 3,
               f"every row of the first table is read and the note after it is not: "
               f"{len(rows)}")

        expect(D.story_chapters(story) == ["C01", "C04", "C13"],
               f"the axis comes from the manuscript's own chapters: "
               f"{D.story_chapters(story)}")
        chaps = D.chapters_of(rows, D.story_chapters(story))
        expect(chaps == ["C01", "C04", "C13"],
               f"so a chapter the file never names is still on it, which is where the "
               f"strand is silent: {chaps}")

        out_dir = pathlib.Path(td) / "pages"
        kind, n, svg = D.draw("story_sequence", story / "story_sequence" / "output"
                              / "ruths_illness.md", out_dir, D.story_chapters(story))
        expect(kind == "timeline" and n == 3, f"a file with no tension column is a "
                                              f"timeline: {kind}, {n} row(s)")
        body = svg.read_text()
        expect(body.startswith("<svg") and body.rstrip().endswith("</svg>"),
               "and what it wrote is one SVG document")
        expect("C13-P014" in body and "Eight, maybe" in body,
               "with the paragraph code and the row's own words on it")
        expect("ruths_illness.md" in body,
               "and the file it was drawn from named on the page")

        kind, n, svg = D.draw("reader_mind_map", story / "reader_mind_map" / "output"
                              / "reader_mind_map_tension.md", out_dir,
                              D.story_chapters(story))
        body = svg.read_text()
        expect(kind == "curve" and n == 5,
               f"a file with a tension column is the curve: {kind}, {n} row(s)")
        expect("<polyline" in body, "which draws a line through the chapter rows")
        expect("The sky was ON everywhere" in body,
               "and lists the reveals by what they are")
        expect("forks" in body and "C04" in body,
               "and says which chapter carries two chapter rows, rather than drawing "
               "the fork and leaving it unexplained")

        expect((out_dir / "ruths_illness.svg").exists()
               and (out_dir / "reader_mind_map_tension.svg").exists(),
               "both pages are written where they were asked for, outside every "
               "agent's folder")
        expect(not list(story.rglob("*.svg")),
               "and nothing was written inside the story, where a commit would carry "
               "it as an agent's work")

    print(f"\n{failed} expectation(s) failed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
