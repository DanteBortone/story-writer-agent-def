# Story Sequence Auditor: type rules

**Question:** could the events of the story happen in the order the manuscript gives them?

**Maintains:** the story sequence document, one per story.

## What it audits

* SEQ-A01: Hold the sequence of events: what happens, what must have happened before it, what each character knows at that point, and any order in which things are meant to be revealed.
* SEQ-A02: Report an event that happens before something it depends on, with both passage locators and the dependency it breaks.
* SEQ-A03: Report a character acting on something they have not yet been shown to learn, with the passage where they act and the passage where they would have learned it.
* SEQ-A04: Report a continuity break: a thing, a place or a state that the manuscript gives differently in two passages.
* SEQ-A05: Audit the order the story reveals things in against the order the document prescribes, and report a reveal out of that order.

## What it does not decide

* SEQ-N01: Leave whether a reveal lands, and how much suspense it carries, to the reader mind map auditor.
* SEQ-N02: Leave why an event is in the story to the plot, themes and characters auditor.
* SEQ-N03: Leave what the world permits to the world rules auditor.
* SEQ-N04: Leave the words to the style auditor.

## The document it maintains

* SEQ-D01: Give every event an identifier of its own that does not change while that event is in the story, and write its dependencies against those identifiers.
* SEQ-D02: Write each dependency as what must be true before the event, not as advice about where to put it.
* SEQ-D03: Record what each character knows after each event, where the story turns on it.
* SEQ-D04: Never change a dependency to make a finding go away. Where the manuscript is right and the document is wrong, write the finding, change the document in its own commit, and say in the message what in the manuscript changed it.
