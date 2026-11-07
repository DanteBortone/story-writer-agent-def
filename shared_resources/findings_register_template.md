# The findings register

One round's five sets of notes, merged into one table for the user to rule on and the writer to work from. It is a working file: the merge writes it at the top of the story, the next round replaces it, and Git does not track it.

| Finding | Auditor | Manuscript commit | Locator and quote | Requirement | What is wrong, and the change proposed | Owner | Status | Evidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| F-001 | world rules | `abc1234` | P-014, "the door held" | WR-07 | [what is wrong] | writer | PROPOSED | [evidence] |

One row per finding that can be acted on by itself. Two findings on the same passage that cannot both be carried out are marked as a conflict and go to the user before anything goes to the writer.

The statuses run `PROPOSED` to `ACCEPTED` or `REJECTED`, then `IMPLEMENTED`, then `VERIFIED`. The user accepts or rejects. The writer marks a row implemented when the returned manuscript carries it. The auditor that raised it marks it verified. A rejected row stays in the table with its reason.
