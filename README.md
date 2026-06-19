# Agent Skills

This is a starter repository for reusable agent skills.

The repo is empty right now. Add skills here as small, self-contained folders when they are ready to share or install.

## Current status

No skills are available yet.

## Skill layout

Use one folder per skill:

```text
agent-skills/
├── README.md
└── skills/
    └── my-skill/
        ├── SKILL.md
        ├── references/
        └── scripts/
```

Only `SKILL.md` is required. Add `references/`, `scripts/`, `examples/`, or `templates/` only when the skill needs them.

## Add a skill

1. Create a folder under `skills/`.
2. Add `SKILL.md`.
3. Keep the skill focused on one job.
4. Add only the files needed for that job.
5. Update this README with the new skill name and a short description.

Example `SKILL.md`:

```markdown
---
name: my-skill
description: Use when the agent needs to do one clear task.
---

# My Skill

Instructions for the agent go here.
```

## Install

After this repo has skills, install the repo with the skills CLI:

```bash
npx skills add https://github.com/liewcf/agent-skills.git
```

For local development, copy or link one skill folder into your agent's skill directory.

## License

MIT
