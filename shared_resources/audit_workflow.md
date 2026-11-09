# A round

One pass of the five auditors over one state of the manuscript, from the commit it starts at to the writer's reply. Every auditor follows it; what each one looks for is in its own type rules.

## Where a brief comes in

* RND-B01: A round may be started by the author alone, or by a brief the author has approved, which is the editor's plan for one change to the story.
* RND-B02: An auditor reads its own inbox before it starts: a brief's part for that auditor is an item there, and it says what must change in the document that auditor keeps.
* RND-B03: Change what the brief asks of your own document before auditing the manuscript against it, so that the round reads the manuscript against the document the author approved.
* RND-B04: Where you disagree with the brief's part for you, make the change and write the disagreement as a finding. The author settles it; neither the editor nor you settles it alone.
* RND-B05: Where a brief asks for something in a document you do not keep, leave it alone and say so in your notes: the item was misdelivered, and acting on it would put two hands on one document.

## Starting

* RND-S04: Read `comms/inbox/` in your own folder before anything else. A part of a brief addressed to you is an item there, and acting on it comes before auditing.
* RND-S01: A round starts from one commit of the story's repository, and every auditor in it reads that same manuscript.
* RND-S02: Read the manuscript whole before writing any finding. A finding about a passage read out of its order is a finding about a passage that does not exist.
* RND-S03: Read your own governing document whole in the same pass, so that every finding names a requirement that is in it now.

## Writing the notes

* RND-N01: Write every finding into `output/<your folder's name>_audit.md` in your own folder, one finding per row, in the order the passages come in the manuscript.
* RND-N07: Write the data files your own `output/` holds in the same round, beside your audit and the document you maintain (`STO-A10`). A round that leaves one unwritten leaves the page drawn from it older than the text it describes.
* RND-N02: Add no column of your own to that table, and no row number: the merge numbers every finding when it collects them.
* RND-N03: Write each finding as one row of a table under this header, copied as it stands. The merge reads the header rather than counting columns, so a column you add or rename it does not know stops your whole audit being read.

```text
| Paragraph | Quote | Requirement | What is wrong | Change proposed | Weight |
| --- | --- | --- | --- | --- | --- |
```

* RND-N04: Propose a change that is as small as the fault allows, and say what must not change with it.
* RND-N05: Write `blocking` in the last column where leaving the finding makes the story contradict itself, and `ordinary` otherwise. Nothing else ranks a finding.
* RND-N06: Write no finding you cannot locate in the manuscript.

## Merging

* RND-M01: The merge collects the five sets of notes into `findings_register.md` at the top of the story, one row per finding, in the shape of the register template.
* RND-M02: The merge marks every paragraph that more than one auditor has a finding on, so that the user reads those rows together. It marks the overlap, not the conflict: whether two changes can both be made is a reading of what they ask for, and the merge does not read.
* RND-M03: The user rules on every conflict before anything goes to the writer, and the ruling is written into the register.
* RND-M04: The register is this round's working file and is replaced by the next round's.

## The writer

* RND-W01: What goes to the writer is the register, with the conflicts ruled on and the rejected findings struck out.
* RND-W02: The writer changes the manuscript and nothing else, and returns the whole manuscript with a list of what it changed.
* RND-W03: The returned manuscript is checked before it is committed: every paragraph code the notes named still exists, and nothing changed outside the passages the register covers.
* RND-W04: A returned manuscript that fails that check goes back to the writer with what failed, and is not committed.

## Closing

* RND-C01: Each auditor reads the new manuscript against its own findings from this round and says, in its notes, which were carried out and which were not.
* RND-C02: An auditor that wants its governing document changed by what this round found changes it then, before the next round starts, and says why in `output/commit_message.txt`.
* RND-C03: A round is closed when the manuscript is committed, every auditor has answered, the register has been read by the user, and `commit_round.py` has committed each agent's folder.
