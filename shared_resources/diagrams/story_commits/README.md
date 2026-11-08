# What the story repository holds, and whose commit holds it

`draw_story_commits.py` reads a story's repository and draws one page: the files Git holds with the name on the last commit of each, the ignore rules with how many files on disk each is keeping out, and what is uncommitted at the moment it runs.

It is a measurement. Nothing in it is written by hand, so it is re-drawn rather than edited, and a page that disagrees with the repository is a page that needs running again.

**On your Mac:** on the host, from the domain repository. It writes `STORY_COMMITS.pdf` and `.svg` beside itself and prints how many files it found in each of the three sections.

```bash
cd ~/Documents/Personal/agent_work/story-writer-agent-def
python3 shared_resources/diagrams/story_commits/draw_story_commits.py ../stories/known
```

Three names can be on a commit, and the colours are those three and the files that carry none:

* the author, by `author_commit.py`, which commits what sits outside every agent's folder and a document in a folder with nothing else waiting;
* an agent, by `commit_round.py`, which commits that agent's folder as that agent;
* the Meta-Agent, by hand, for the pages and the rules it writes;
* no commit at all, for what the ignore rules keep out: the audits, the session logs, the register, the inboxes, the scratch folders and the write markers.

The last section is a moment rather than a fact about the story. A round that is still running has its agents' work in it, and reading it again after the round ends is how the page tells you the round is finished.
