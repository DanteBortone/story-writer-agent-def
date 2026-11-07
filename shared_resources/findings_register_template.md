# The findings register

One round's audits, merged into one table for the user to rule on and the writer to work from. `merge_audits.py` writes it at the top of the story from each auditor's `output/<name>_audit.md`, and the next round replaces it. Git does not track it.

| Finding | Auditor | Paragraph | Quote | Requirement | What is wrong, and the change proposed | Weight | Also on this paragraph | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| F-001 | world_rules | C01-P004 | "the door held" | WR-07 | A sealed door cannot be opened from inside. Proposed: let the lock fail instead. | blocking | plot_themes_characters | PROPOSED |

The rows are ordered by where the passage falls in the manuscript, so two auditors writing about one paragraph sit next to each other. The column before the status names the other auditors that wrote about that same paragraph: the merge marks the overlap, not the conflict, because whether two changes can both be made is a reading of what they ask for.

The statuses run `PROPOSED` to `ACCEPTED` or `REJECTED`, then `IMPLEMENTED`, then `VERIFIED`. The user accepts or rejects, and rules on each marked paragraph. The writer marks a row implemented when the returned manuscript carries it. The auditor that raised it marks it verified. A rejected row stays in the table with its reason.

An auditor that wrote no audit, or whose file holds no table, is named under the table rather than passing unnoticed.
