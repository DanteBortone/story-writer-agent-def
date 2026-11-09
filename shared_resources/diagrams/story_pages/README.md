# The pages drawn from the data files

`draw_story_pages.py` reads the data files the auditors keep and writes one page from each, into `pages/` at the top of the story. It is a measurement of those files and nothing else: no page is edited by hand, and a page that disagrees with its file is a page that needs running again.

**On your Mac:** on the host, from the domain repository. It writes an SVG and a PDF per data file and prints each page with the number of rows it drew. Every round runs it at the end, so this is for drawing them between rounds.

```bash
cd ~/Documents/Personal/agent_work/story-writer-agent-def
python3 shared_resources/diagrams/story_pages/draw_story_pages.py ../stories/known
```

Two kinds of page cover every file.

* **A timeline**, for a file whose columns are the order key, the chapter, the paragraph code, a strand and what happened. The chapter axis runs across the whole book, taken from the manuscript's own paragraph codes, so where a strand is silent is as plain as where it is busy; under it every row follows in order-key order, with its paragraph code, its strand and its words.
* **The curve**, for a file with a `Tension` column. The rows marked `chapter` draw the line, the rows marked `moment` and `reveal` are marked under the chapter they land in, the reveals are listed in order, and every chapter follows with its moments under it. Where a chapter carries more than one `chapter` row the line forks, and the page says which chapter, because that is the file saying two things rather than the page getting it wrong.

A data file is any file in an auditor's `output/` that is neither the document it maintains nor its audit, holding one Markdown table under a title line whose first three columns are the order key, the chapter and the paragraph code (`STO-A10`). Nothing here reads the auditor's document: the data file governs where the two disagree, which is the author's own ruling (`STO-A11`).

**Where the pages live, and why they are not in the auditor's folder.** A page is made again from a file this system holds, so a committed page is a snapshot that goes stale the moment its file changes, which is what the two other pages of this domain already avoid (`META-D09`). Inside an auditor's folder it would be worse: `commit_round.py` commits that folder as that auditor, and no auditor drew the page, since a round gives an auditor no shell (`STO-K04`). So the pages sit in `pages/` at the top of the story, the story's ignore list keeps them out of Git, and the round redraws them after every audit.

`shared_resources/test_draw_story_pages.py` holds its checks: what counts as a data file, what the axis is taken from, the two kinds of page, and that nothing is written inside the story.
