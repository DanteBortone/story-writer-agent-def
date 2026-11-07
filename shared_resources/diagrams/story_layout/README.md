# The layout page

What the folders of a story writing domain look like on a Mac, and who may write each one. It is a design document: it draws the layout as decided, so that the layout can be read and argued with before any of it is created, and it measures nothing. Redraw it when the layout changes.

**In an agent session:** from the top of this repository. It writes `STORY_LAYOUT.pdf` and `STORY_LAYOUT.svg` beside this file, neither of which Git tracks, and prints how many paths and binds it drew.

```bash
python3 shared_resources/diagrams/story_layout/draw_story_layout.py
```

The three sections of the page are the folders beneath the layout root, the one set of folders an auditor sees inside its container with the mode of each bind, and the colour of each repository.
