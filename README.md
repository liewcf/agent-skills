# Agent Skills

Reusable agent skills for Codex and compatible agent tools.

Each skill lives in its own folder with a `SKILL.md` entrypoint.

## Current status

Available skills:

| Name | Description |
| --- | --- |
| `codex-reset-credit` | Checks Codex reset credit status from local Codex auth and reports a safe summary. |

## Skill layout

Use one top-level folder per skill:

```text
agent-skills/
├── README.md
└── codex-reset-credit/
    ├── README.md
    ├── SKILL.md
    └── scripts/
```

Only `SKILL.md` is required. Add `references/`, `scripts/`, `examples/`, or `templates/` only when the skill needs them.

## Add a skill

1. Create a top-level folder for the skill.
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

Install this repo with the skills CLI:

```bash
npx skills add https://github.com/liewcf/agent-skills.git
```

For local development, copy or link one skill folder into your agent's skill directory. For Codex, that is usually:

```text
~/.codex/skills/
```

Example:

```bash
cp -R codex-reset-credit ~/.codex/skills/
```

## Use

After installing `codex-reset-credit`, ask Codex:

```text
show my Codex reset credits
```

or:

```text
check reset credit expiry
```

The skill reads local Codex auth, calls the reset credit endpoint, and reports only the safe summary. It must not print access tokens, account IDs, credit IDs, email addresses, or profile image URLs.

## License

MIT
