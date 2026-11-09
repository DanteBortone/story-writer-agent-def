# The story writing domain

How each agent that works on a story does its job, whatever the story is. The stories themselves are elsewhere: one repository each, under `stories/` beside this folder.

This repository takes the shape every domain's definitions take, which the Meta-Agent's `docs/domain_layout.md` states and `tools/domain_layout.py` checks.

```text
shared_resources/     what every agent of this domain reads or runs
  DOMAIN_RULES.md       the rules of the domain, under the general rules and over a type's
  audit_workflow.md     what a round is, from the commit it starts at to the writer's reply
  findings_register_template.md   the shape of the merged note list
  run_round.py          starts one container per auditor and waits for them
  test_binds.py         checks what each container is given, and in which mode
  test_draw_story_pages.py  checks the pages drawn from the data files
  merge_audits.py       collects their audits into the register, with its own checks
  check_manuscript.py   checks the manuscript the writer returns, with its own checks
  commit_round.py       commits each agent's folder after a round, with its own checks
  marks.py              reads the author's marks, and says which are malformed
  author_commit.py      commits the author's own edits, outside a round
  author_decisions_template.md  the shape of a story's author_decisions.md
  diagrams/story_layout/  the folders, drawn as they were decided
  diagrams/story_pages/   a page from each data file an auditor keeps, drawn by every round
  diagrams/story_commits/  what a story's repository holds, and whose commit holds it
<type>/rules/AGENT_TYPE_RULES.md  one folder per agent type, eight of them
reader_mind_map/reader_knowledge_procedure.md   the five passes that auditor makes
editor/brief_template.md                        the shape of a plan for one change
style/general/general_style.md                  the style that holds for every story
QUESTIONS.yaml        this domain's decisions, each with what prompted it
```

Five agent types audit a manuscript, each maintaining one document named after it and auditing the manuscript against that document: world rules, plot and themes and characters, story sequence, the reader's mind map, and style. The editor is the one agent that reads the whole story at once: it turns an idea of the author's into a plan for the others and writes no part of the story itself. The writer changes the manuscript, which for "Known" is outside this system. The meta type is what the Meta-Agent adds when it works on this domain.

A round runs the auditors, which are the agents whose folder holds a document of their own name. The editor has none, so it is driven rather than run.

**On your Mac:** on the host, from this folder. It prints what each auditor's container would be given and starts nothing.

```bash
python3 shared_resources/run_round.py ../stories/known --print
```

Four ways to run an agent, all from the same script: with no flag it starts every auditor unattended and merges their audits; `--only NAME` runs one; `--talk` is a session you type into, which starts there and then when `--only` names one agent; `--remote` is a session you also reach from a browser or a phone. A session you sit with signs in from its own Claude home, because Claude Code refuses Remote Control to a session a setup token authenticated.
