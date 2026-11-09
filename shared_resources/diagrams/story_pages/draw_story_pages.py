#!/usr/bin/env python3
"""Draw a page from each data file an auditor keeps: a timeline, or the tension curve.

    python3 shared_resources/diagrams/story_pages/draw_story_pages.py <story> [FILE ...]

**On your Mac:** on the host, from the domain repository. It writes one SVG and one PDF
per data file into `pages/` at the top of the story, and prints each page with the
number of rows it drew.

A data file is a file in an auditor's `output/` that is neither the document it
maintains nor its audit, holding one Markdown table under a title line whose first three
columns are an order key, the chapter and the paragraph code (`STO-A10`). Nothing here
reads the auditor's document: the data file governs where the two disagree, which is the
author's ruling, so the page is drawn from the file alone.

Two kinds of page cover every file. A file with a `Tension` column is the curve: the
chapter rows draw the line, and the moments and reveals are marked where they land. Any
other file is a timeline: the chapter axis shows where each strand has rows, and the rows
themselves follow in order-key order with their paragraph codes.

Where the pages go, and why they are not in the auditor's folder. A page drawn from a
file is regenerable from the file, so tracking it would commit a snapshot that goes stale
the moment the file changes, which is what the two pages of this domain already avoid
(`META-D09`). Worse, inside an auditor's folder `commit_round.py` would commit it as that
auditor's work, and no auditor drew it: the round does, outside the containers, because a
round gives an auditor no shell. So the pages sit in `pages/` at the top of the story and
the story's ignore list keeps them out of Git. The round redraws them after every audit,
so a page is never older than the file it came from.
"""
import argparse
import pathlib
import re
import sys

try:
    import cairosvg
except ImportError:                                  # the SVG is still written
    cairosvg = None

W = 1180
MARGIN = 40
LANE_COLOURS = ["#0b5394", "#1d6f42", "#7a3e9d", "#9a6700", "#a33b3b", "#176b6b",
                "#5c5c8a", "#7d5a2b"]
TENSION_Y = {"high": 0, "medium": 1, "low": 2}
MARK_COLOUR = {"chapter": "#0b5394", "moment": "#555555", "reveal": "#a33b3b"}

CHAPTER = re.compile(r"^C(\d+)")


def esc(s):
    return (s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
             .replace('"', "&quot;"))


def shorten(s, n):
    """A label the page has room for, cut at a word rather than mid-word."""
    if len(s) <= n:
        return s
    cut = s[:n].rsplit(" ", 1)[0]
    return (cut or s[:n]).rstrip(",;:") + "…"


def read(path):
    """The title line, the paragraph under it, the header and the rows of one data file.

    The first table in the file is the data; anything after it is skipped, so an auditor
    may write a closing note without it reaching the page."""
    title, blurb, header, rows = path.stem.replace("_", " "), "", [], []
    for line in path.read_text().splitlines():
        if line.startswith("# ") and title == path.stem.replace("_", " "):
            title = line[2:].strip()
            continue
        if line.startswith("|"):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if set("".join(cells)) <= set("-: "):
                continue                              # the header's rule
            if not header:
                header = cells
            elif len(cells) >= 3:
                rows.append(cells)
            continue
        if line.strip() and not blurb and not header and not line.startswith("#"):
            blurb = line.strip()
        if rows and not line.strip():
            continue
    return title, blurb, header, rows


def is_data_file(path, agent):
    """Whether this file in an auditor's output folder is one of its data files."""
    if path.suffix != ".md" or path.name in (f"{agent}.md", f"{agent}_audit.md"):
        return False
    if path.stem.endswith("_assessment") or path.stem.endswith("_readback"):
        return False
    _, _, header, rows = read(path)
    if len(header) < 4 or not rows:
        return False
    first = [h.lower() for h in header[:3]]
    return first[0].startswith("order") and "chapter" in first[1] and "paragraph" in first[2]


def data_files(story):
    """Every data file of the story, by the auditor that keeps it."""
    out = []
    for folder in sorted(d for d in story.iterdir() if (d / "output").is_dir()):
        for path in sorted((folder / "output").glob("*.md")):
            if is_data_file(path, folder.name):
                out.append((folder.name, path))
    return out


def chapters_of(rows, whole=()):
    """The chapters to put on the axis, in story order, with anything unnumbered last.

    The axis is the book's chapters and not the file's, so that where a strand is silent
    is as plain as where it is busy: a file whose rows stop at chapter 17 should show
    five empty chapters after it rather than end there. `whole` is the manuscript's own
    chapter list; a chapter the rows name and the manuscript has not got is kept, because
    the disagreement is worth seeing."""
    seen = {r[1] for r in rows if len(r) > 1} | set(whole)
    numbered = sorted((c for c in seen if CHAPTER.match(c)),
                      key=lambda c: int(CHAPTER.match(c).group(1)))
    return numbered + sorted(c for c in seen if not CHAPTER.match(c))


def story_chapters(story):
    """Every chapter the manuscript carries, read from its paragraph codes."""
    found = set()
    for path in sorted((story / "manuscript").glob("*.md")):
        found.update(m.group(1) for m in
                     re.finditer(r"\[(C\d+)-P[A-Za-z0-9]+\]", path.read_text()))
    return sorted(found, key=lambda c: int(CHAPTER.match(c).group(1)))


def head(title, blurb, agent, path, height):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{height}" '
            f'viewBox="0 0 {W} {height}"><rect width="{W}" height="{height}" '
            f'fill="#ffffff"/>'
            f'<text x="{MARGIN}" y="38" font-family="Helvetica" font-size="20" '
            f'fill="#111111">{esc(title)}</text>'
            f'<text x="{MARGIN}" y="58" font-family="Helvetica" font-size="10" '
            f'fill="#666666">{esc(shorten(blurb, 180))}</text>'
            f'<text x="{MARGIN}" y="74" font-family="Helvetica" font-size="9" '
            f'fill="#999999">drawn from {esc(agent)}/output/{esc(path.name)}, which '
            f'that auditor keeps; redrawn by every round</text>')


def timeline(title, blurb, header, rows, agent, path, whole=()):
    """The chapter axis with one band per strand, and the rows under it in order."""
    chaps = chapters_of(rows, whole)
    lane_name = header[3] if len(header) > 3 else "Strand"
    lanes = []
    for r in rows:
        if len(r) > 3 and r[3] not in lanes:
            lanes.append(r[3])
    colour = {l: LANE_COLOURS[i % len(LANE_COLOURS)] for i, l in enumerate(lanes)}

    left = MARGIN + 190
    span = W - MARGIN - left
    step = span / max(len(chaps), 1)
    x_of = {c: left + step * (i + 0.5) for i, c in enumerate(chaps)}

    body, y = [], 110
    body.append(f'<text x="{MARGIN}" y="{y - 14}" font-family="Helvetica" '
                f'font-size="11" fill="#333333">Where each {esc(lane_name.lower())} '
                f'has rows, chapter by chapter</text>')
    for c in chaps:
        body.append(f'<text x="{x_of[c]:.1f}" y="{y}" font-family="Helvetica" '
                    f'font-size="8" fill="#888888" text-anchor="middle">'
                    f'{esc(c.replace("C", ""))}</text>')
    y += 10
    axis_top = y
    for i, lane in enumerate(lanes):
        if i % 2 == 0:
            body.append(f'<rect x="{left - 6}" y="{y - 2}" width="{span + 12}" '
                        f'height="16" fill="#f6f6f6"/>')
        body.append(f'<text x="{MARGIN}" y="{y + 10}" font-family="Helvetica" '
                    f'font-size="9" fill="{colour[lane]}">'
                    f'{esc(shorten(lane, 30))}</text>')
        for c in chaps:
            n = sum(1 for r in rows if len(r) > 3 and r[3] == lane and r[1] == c)
            if n:
                radius = 2.5 + min(n - 1, 3) * 1.1
                body.append(f'<circle cx="{x_of[c]:.1f}" cy="{y + 6}" r="{radius:.1f}" '
                            f'fill="{colour[lane]}"/>')
        y += 16
    body.append(f'<line x1="{left - 6}" y1="{axis_top - 4}" x2="{left - 6}" '
                f'y2="{y - 4}" stroke="#dddddd"/>')

    y += 18
    body.append(f'<text x="{MARGIN}" y="{y}" font-family="Helvetica" font-size="11" '
                f'fill="#333333">Every row, in order</text>')
    y += 14
    last_chapter = None
    for r in rows:
        chap = r[1] if len(r) > 1 else ""
        if chap != last_chapter:
            y += 8
            body.append(f'<text x="{MARGIN}" y="{y}" font-family="Helvetica" '
                        f'font-size="10" fill="#111111">{esc(chap)}</text>')
            body.append(f'<line x1="{MARGIN + 34}" y1="{y - 4}" x2="{W - MARGIN}" '
                        f'y2="{y - 4}" stroke="#eeeeee"/>')
            y += 12
            last_chapter = chap
        lane = r[3] if len(r) > 3 else ""
        text = " · ".join(c for c in r[4:] if c)
        body.append(f'<text x="{MARGIN + 34}" y="{y}" font-family="Helvetica" '
                    f'font-size="8" fill="#999999">{esc(r[2])}</text>')
        body.append(f'<text x="{MARGIN + 120}" y="{y}" font-family="Helvetica" '
                    f'font-size="8" fill="{colour.get(lane, "#555555")}">'
                    f'{esc(shorten(lane, 24))}</text>')
        body.append(f'<text x="{MARGIN + 265}" y="{y}" font-family="Helvetica" '
                    f'font-size="9" fill="#333333">{esc(shorten(text, 135))}</text>')
        y += 13
    height = int(y + MARGIN)
    return head(title, blurb, agent, path, height) + "".join(body) + "</svg>", len(rows)


def curve(title, blurb, header, rows, agent, path, whole=()):
    """The chapter line, with every moment and reveal marked where it lands."""
    chaps = chapters_of(rows, whole)
    cols = {h.lower(): i for i, h in enumerate(header)}
    i_mark, i_tension = cols.get("mark", 3), cols.get("tension", 4)
    i_label = cols.get("label", 5)

    left = MARGIN + 60
    span = W - MARGIN - left
    step = span / max(len(chaps), 1)
    x_of = {c: left + step * (i + 0.5) for i, c in enumerate(chaps)}
    top, lane = 120, 34

    body = []
    for name, i in (("high", 0), ("medium", 1), ("low", 2)):
        yy = top + i * lane
        body.append(f'<line x1="{left}" y1="{yy}" x2="{W - MARGIN}" y2="{yy}" '
                    f'stroke="#eeeeee"/>')
        body.append(f'<text x="{MARGIN}" y="{yy + 3}" font-family="Helvetica" '
                    f'font-size="9" fill="#888888">{name}</text>')
    for c in chaps:
        body.append(f'<text x="{x_of[c]:.1f}" y="{top + 2 * lane + 18}" '
                    f'font-family="Helvetica" font-size="8" fill="#888888" '
                    f'text-anchor="middle">{esc(c.replace("C", ""))}</text>')

    points = []
    for r in rows:
        if len(r) <= max(i_mark, i_tension):
            continue
        if r[i_mark].strip().lower() != "chapter":
            continue
        y = top + TENSION_Y.get(r[i_tension].strip().lower(), 1) * lane
        points.append((x_of.get(r[1], left), y))
    if len(points) > 1:
        line = " ".join(f"{x:.1f},{y:.1f}" for x, y in points)
        body.append(f'<polyline points="{line}" fill="none" '
                    f'stroke="{MARK_COLOUR["chapter"]}" stroke-width="2"/>')
    for x, y in points:
        body.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3" '
                    f'fill="{MARK_COLOUR["chapter"]}"/>')

    # Every moment and reveal, marked under the chapter it lands in and listed below.
    marked = [r for r in rows if len(r) > i_mark
              and r[i_mark].strip().lower() in ("moment", "reveal")]
    per_chapter = {}
    for r in marked:
        per_chapter.setdefault(r[1], []).append(r)
    y_marks = top + 2 * lane + 30
    for c, these in per_chapter.items():
        for n, r in enumerate(these):
            kind = r[i_mark].strip().lower()
            yy = y_marks + n * 7
            x = x_of.get(c, left)
            if kind == "reveal":
                body.append(f'<rect x="{x - 2.4:.1f}" y="{yy - 2.4:.1f}" width="4.8" '
                            f'height="4.8" transform="rotate(45 {x:.1f} {yy:.1f})" '
                            f'fill="{MARK_COLOUR["reveal"]}"/>')
            else:
                body.append(f'<circle cx="{x:.1f}" cy="{yy:.1f}" r="1.8" '
                            f'fill="{MARK_COLOUR["moment"]}"/>')
    y = y_marks + 7 * max((len(v) for v in per_chapter.values()), default=0) + 24
    body.append(f'<circle cx="{MARGIN + 4}" cy="{y - 3}" r="3" '
                f'fill="{MARK_COLOUR["chapter"]}"/>')
    body.append(f'<text x="{MARGIN + 14}" y="{y}" font-family="Helvetica" '
                f'font-size="9" fill="#555555">the chapter’s own pull, which the '
                f'line follows</text>')
    body.append(f'<circle cx="{MARGIN + 264}" cy="{y - 3}" r="1.8" '
                f'fill="{MARK_COLOUR["moment"]}"/>')
    body.append(f'<text x="{MARGIN + 274}" y="{y}" font-family="Helvetica" '
                f'font-size="9" fill="#555555">a moment</text>')
    body.append(f'<rect x="{MARGIN + 342}" y="{y - 5.4}" width="4.8" height="4.8" '
                f'transform="rotate(45 {MARGIN + 344.4} {y - 3})" '
                f'fill="{MARK_COLOUR["reveal"]}"/>')
    body.append(f'<text x="{MARGIN + 356}" y="{y}" font-family="Helvetica" '
                f'font-size="9" fill="#555555">a reveal</text>')
    twice = sorted({r[1] for r in rows if len(r) > i_mark
                    and r[i_mark].strip().lower() == "chapter"
                    and sum(1 for q in rows if q[1] == r[1] and len(q) > i_mark
                            and q[i_mark].strip().lower() == "chapter") > 1})
    if twice:
        y += 15
        body.append(f'<text x="{MARGIN}" y="{y}" font-family="Helvetica" '
                    f'font-size="9" fill="#a33b3b">the line forks where a chapter '
                    f'carries more than one chapter row, which is the file saying two '
                    f'things: {esc(", ".join(twice))}</text>')

    y += 26
    body.append(f'<text x="{MARGIN}" y="{y}" font-family="Helvetica" font-size="11" '
                f'fill="#333333">The reveals, in order</text>')
    y += 14
    for r in [r for r in marked if r[i_mark].strip().lower() == "reveal"]:
        body.append(f'<rect x="{MARGIN + 2}" y="{y - 5.4}" width="4.8" height="4.8" '
                    f'transform="rotate(45 {MARGIN + 4.4} {y - 3})" '
                    f'fill="{MARK_COLOUR["reveal"]}"/>')
        body.append(f'<text x="{MARGIN + 16}" y="{y}" font-family="Helvetica" '
                    f'font-size="8" fill="#999999">{esc(r[2])}</text>')
        label = r[i_label] if len(r) > i_label else ""
        body.append(f'<text x="{MARGIN + 104}" y="{y}" font-family="Helvetica" '
                    f'font-size="9" fill="#333333">{esc(shorten(label, 150))}</text>')
        y += 13

    y += 12
    body.append(f'<text x="{MARGIN}" y="{y}" font-family="Helvetica" font-size="11" '
                f'fill="#333333">Every chapter, with the moments under it</text>')
    y += 14
    for c in chaps:
        rows_here = [r for r in rows if r[1] == c]
        pull = next((r[i_tension] for r in rows_here
                     if r[i_mark].strip().lower() == "chapter"), "")
        body.append(f'<text x="{MARGIN}" y="{y}" font-family="Helvetica" '
                    f'font-size="10" fill="#111111">{esc(c)}</text>')
        body.append(f'<text x="{MARGIN + 40}" y="{y}" font-family="Helvetica" '
                    f'font-size="9" fill="{MARK_COLOUR["chapter"]}">'
                    f'{esc(pull)}</text>')
        first = next((r for r in rows_here
                      if r[i_mark].strip().lower() == "chapter"), None)
        if first and len(first) > i_label:
            body.append(f'<text x="{MARGIN + 100}" y="{y}" font-family="Helvetica" '
                        f'font-size="9" fill="#333333">'
                        f'{esc(shorten(first[i_label], 120))}</text>')
        y += 13
        for r in rows_here:
            if r[i_mark].strip().lower() == "chapter":
                continue
            kind = r[i_mark].strip().lower()
            body.append(f'<text x="{MARGIN + 116}" y="{y}" font-family="Helvetica" '
                        f'font-size="8" fill="#999999">{esc(r[2])}</text>')
            label = r[i_label] if len(r) > i_label else ""
            body.append(f'<text x="{MARGIN + 196}" y="{y}" font-family="Helvetica" '
                        f'font-size="8" fill="{MARK_COLOUR[kind]}">'
                        f'{esc(shorten(label, 140))}</text>')
            y += 11
        y += 4
    height = int(y + MARGIN)
    return head(title, blurb, agent, path, height) + "".join(body) + "</svg>", len(rows)


def draw(agent, path, out_dir, whole=()):
    """One page from one data file, as an SVG and, where cairosvg is here, a PDF."""
    title, blurb, header, rows = read(path)
    kind = "curve" if any(h.lower() == "tension" for h in header) else "timeline"
    maker = curve if kind == "curve" else timeline
    svg, n = maker(title, blurb, header, rows, agent, path, whole)
    out_dir.mkdir(parents=True, exist_ok=True)
    svg_path = out_dir / f"{path.stem}.svg"
    svg_path.write_text(svg)
    if cairosvg is not None:
        cairosvg.svg2pdf(bytestring=svg.encode("utf-8"),
                         write_to=str(out_dir / f"{path.stem}.pdf"))
    return kind, n, svg_path


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("story", help="the story's folder, which holds manuscript/")
    ap.add_argument("files", nargs="*", help="the data files to draw (default: all)")
    ap.add_argument("-o", "--out", help="where the pages go (default: <story>/pages)")
    a = ap.parse_args(argv)
    story = pathlib.Path(a.story).resolve()
    if not (story / "manuscript").is_dir():
        sys.exit(f"draw_story_pages: {story} holds no manuscript/, so it is not a story")
    out_dir = pathlib.Path(a.out) if a.out else story / "pages"

    if a.files:
        wanted = [pathlib.Path(f).resolve() for f in a.files]
        found = [(ag, p) for ag, p in data_files(story) if p in wanted]
        missed = [p for p in wanted if p not in [q for _, q in found]]
        for p in missed:
            print(f"  not a data file, so nothing was drawn from it: {p}")
    else:
        found = data_files(story)
    if not found:
        print("no data file found: an auditor keeps one in its own output/, one table "
              "under a title line, the order key, the chapter and the paragraph first")
        return 0
    if cairosvg is None:
        print("note: cairosvg is not here, so the SVG is written and the PDF is not")
    whole = story_chapters(story)
    for agent, path in found:
        kind, n, svg_path = draw(agent, path, out_dir, whole)
        print(f"  {svg_path.name:<44} {kind:<8} {n:>3} row(s)  from {agent}")
    print(f"{len(found)} page(s) in {out_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
