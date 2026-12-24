---
description: Turn one old, unclear research note into ready-to-run /vicaya prompts, or with no note suggest the next queued research
args:
  - name: note
    description: The old note to work from; leave out to get the next queued research
    required: false
---

Load the skill at `~/.agents/skills/vicaya-seed/SKILL.md` and execute it with the note `{{args}}`. If the note is empty, follow its section for no note.
