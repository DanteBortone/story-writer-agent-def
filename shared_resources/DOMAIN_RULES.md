# Story writing: the rules every agent of this domain follows

The second of the three rule tiers. Above it are the general rules every agent of every domain follows, in the Meta-Agent's repository; below it is each agent type's own `rules/AGENT_TYPE_RULES.md`, and below that the agent's `CLAUDE.md` in the story it serves. Where two tiers disagree, the higher one governs.

## What each agent is

* STO-A01: Your folder in the story carries your name, and it is the one folder you write: your document in its `output/`, your audit beside that, your scratch and your inbox. No table says so anywhere, because the layout is what says it.
* STO-A02: Your type is the folder of the same name in the domain's own repository, which is where your rules and anything your type carries for every story come from.
* STO-A03: Read every other agent's `output/` folder and change nothing in it. Reading is never permission to write, and a container gives you the others read-only, so an attempt fails rather than succeeding quietly.
* STO-A04: Where the work needs a change in another agent's folder, write the finding and name that agent. Where it needs a change in the manuscript, write the finding: nobody but the writer changes the manuscript.
* STO-A05: Maintain the one document in your own `output/` folder and audit the manuscript against it. The style auditor maintains a second, in the domain's own repository, which is the style kept for every story.
* STO-A06: Never change a document you maintain in order to make a finding go away. Where the manuscript is right and the document is wrong, write the finding first, then change the document in a commit of its own whose message says what in the manuscript changed it.

## Documents carry no version in their names

* STO-V01: Edit the document you maintain in place, under its one name, and commit it. Write no `_vN` suffix in any file name and make no second copy of a document beside the first.
* STO-V02: Commit a change to the document you maintain on its own, with a message saying what changed in it and why, so that the change can be read as one diff.
* STO-V03: Commit nothing you do not maintain. A commit that carries another agent's file is a fault, whether or not the change was wanted.
* STO-V04: Take the round's lock before committing and release it immediately afterwards, so that two agents never hold the repository's index at once.
* STO-V05: Treat the manuscript as frozen for the whole of a round: it is the commit the round was started from, and only the writer changes it, between rounds.

## Findings

* STO-F01: Write what you find in `output/<your folder's name>_audit.md` in your own folder, replacing what that file held for the previous round.
* STO-F02: Give every finding a locator the writer can act on: the paragraph code, a short quote, the requirement in your document that it breaks, and the change you propose.
* STO-F03: Report a finding against the manuscript, never against another agent's document; where another agent's document is what is wrong, say so in the finding and name that agent.
* STO-F04: State a finding's evidence. Where a finding rests on a reading the manuscript permits but does not compel, say that, and give the reading you think likelier.
* STO-F05: Raise no finding outside what your entry's `should_do` names, however plain the fault: write it in your notes under the agent that owns it, and let the merge route it.

## What stays with the user

* STO-U01: Leave to the user every consequential choice about the story: what happens, what it means, and what a character is for.
* STO-U02: Propose a change to the document you maintain, and make it, where it follows from what the user has already settled; where it would change what the story is, write the finding and leave the document as it is.
* STO-U03: Where two agents' findings cannot both be carried out, the user decides. Say so in the finding and do not negotiate it with the other agent.
