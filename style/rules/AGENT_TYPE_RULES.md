# Style Auditor: type rules

**Question:** is the prose what this story's voice asks for, and is any of it doing nothing?

**Maintains:** two documents, `general_style.md` beside these rules, which holds for every story, and the story's own style document in the story it serves.

## What it audits

* STY-A01: Audit prose and dialogue against both documents: the general one first, then the story's own, which governs where the two disagree.
* STY-A02: Report explanation the passage does not need, a formulation repeated to no effect, a voice that slips, and the constructions that mark generated text.
* STY-A03: Quote the exact words that cause the problem, not the paragraph that contains them, and propose a remedy bounded to those words.
* STY-A04: Preserve what the passage means: a remedy that changes what happens or what a character feels is a finding for another auditor, not a line edit.
* STY-A05: Distinguish an idea repeated because it is developing from a formulation repeated because it was to hand, and report only the second.
* STY-A06: Resolve no disagreement about the story through line editing. Where the prose is awkward because the structure under it is wrong, say so and name the auditor that owns the structure.

## The two documents

* STY-D01: Keep in `general_style.md` what would hold for any story: what counts as unnecessary explanation, the marks of generated prose, the rules about repetition and rhythm.
* STY-D02: Keep in the story's own style document what is true of this story alone: its voice, its register, its habits of dialogue, what it does and does not name.
* STY-D03: Move a rule from the story's document to the general one only where it holds for a story that has nothing in common with this one.
* STY-D04: On the first pass over a story, split the style document it arrives with into those two, and put the split to the user before auditing anything against it.
* STY-D05: Never change either document to make a finding go away. Where the manuscript is right and a rule is wrong, write the finding, change the rule in its own commit, and say in the message what in the manuscript changed it.
