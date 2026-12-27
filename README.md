# Agent Skills

Reusable agent skills for Codex and compatible agent tools.

Each skill lives in its own folder with a `SKILL.md` entrypoint.

## Available skills

The repository currently contains these active skills:

| Name | Description |
| --- | --- |
| `plan-review` | Runs a manual multi-model implementation-plan review with judge and verifier stages. |
| `codex-refresh-default-model` | Diagnoses and safely repairs stale Linux Codex models, metadata, and defaults. |
| [`github-repo-booster`](github-repo-booster/) | Audits GitHub listings, demos and installation steps to help first-time visitors get a working result. |

`codex-reset-credit` is retired and kept only as a reference. The current ChatGPT
Codex app displays usage limits and reset times directly, so do not install it
for new setups.

## Standalone skills

| Name | Description |
| --- | --- |
| [deepen](https://github.com/liewcf/deepen) | Rewrites prompts with specific methods and verification steps while preserving your goal, scope and voice. |
| [project-memory](https://github.com/liewcf/project-memory) | Records project decisions, tasks and verified results in Markdown so a new session can pick up where you left off. |
| [rate-photos](https://github.com/liewcf/rate-photos) | Rates photos in three passes or creates a shortlist without changing ratings in Apple Photos on macOS. |
| [verified-person-research](https://github.com/liewcf/verified-person-research) | Turns a LinkedIn URL or a name and workplace into a cited career brief that flags conflicting claims. |

## Skill layout

Use one top-level folder per skill:

```text
agent-skills/
├── README.md
├── codex-refresh-default-model/
│   ├── README.md
│   ├── SKILL.md
│   └── scripts/
├── codex-reset-credit/          # retired reference skill
├── github-repo-booster/
│   ├── LICENSE
│   ├── README.md
│   ├── SKILL.md
│   ├── agents/
│   └── references/
└── plan-review/
    ├── README.md
    ├── SKILL.md
    ├── prompts/
    ├── scripts/
    └── tests/
```

Only `SKILL.md` is required. Add `references/`, `scripts/`, `examples/`, or
`templates/` only when the skill needs them. The `plan-review/plan-review-runs/`
directory contains ignored runtime output.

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

For example, install the plan-review skill with:

```bash
cp -R plan-review ~/.codex/skills/
```

## Use

After installing `plan-review`, ask Codex:

```text
Use the plan-review skill to review docs/my-plan.md
```

For the Linux-only `codex-refresh-default-model` skill, follow its
[`SKILL.md`](codex-refresh-default-model/SKILL.md) safety workflow and run it
only against the intended Linux Codex installation.

## License

MIT
