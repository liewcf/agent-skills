# Plan Review Skill Implementation Plan

## Goal

Build a `plan-review` agent skill for manual multi-model review of implementation plans.

The skill must stay model-agnostic. It must not choose models, switch models, call OpenRouter, call model APIs, or manage API keys. The user manually switches models. The active agent handles only the current step.

## Correct Skill Layout

This repository uses one top-level folder per skill. The public package layout is:

```text
plan-review/
  SKILL.md
  README.md
  prompts/
    review.md
    judge.md
    verify.md
  scripts/
    plan_review.py
  tests/
    test_plan_review.py
```

Do not use `.agent-skills/plan-review/skill.md`.

## MVP Command Surface

The MVP acceptance path is the Python CLI and the natural-language skill trigger.

Slash commands such as `/plan-review start ...` are optional future convenience only. Do not make slash commands part of MVP acceptance unless the host environment supports real custom slash commands.

Use:

```bash
python3 scripts/plan_review.py start <plan-file.md>
python3 scripts/plan_review.py prepare-review --id <reviewer-name>
python3 scripts/plan_review.py save-review --id <reviewer-name> --content-file <file>
python3 scripts/plan_review.py prepare-judge --id <judge-name>
python3 scripts/plan_review.py save-judge --id <judge-name> --content-file <file>
python3 scripts/plan_review.py prepare-verify --id <verifier-name>
python3 scripts/plan_review.py save-verify --id <verifier-name> --content-file <file>
python3 scripts/plan_review.py status
python3 scripts/plan_review.py list
```

Each save command may also read content from stdin when `--content-file` is omitted.

## Path Rules

Prompt templates live under the installed skill folder:

```text
prompts/review.md
prompts/judge.md
prompts/verify.md
```

Review run outputs must be created under the user’s current project or workdir, not inside the installed skill folder.

By default, the CLI writes runs under:

```text
<current-working-directory>/plan-review-runs/
```

Support `--base-dir <path>` for tests and explicit output location:

```bash
python3 scripts/plan_review.py --base-dir /path/to/project start docs/plan.md
```

## Private Data Protection

Generated review runs may contain private plans, model reviews, client data, or implementation details.

Rules:

1. Generated `plan-review-runs/` must be ignored by git by default.
2. Keep only necessary public package files in the skill repo.
3. Keep a placeholder only when needed, such as `plan-review-runs/.gitkeep`.
4. Do not commit generated run content unless the user explicitly asks.

## Workflow

1. Start a run from any `.md` or `.markdown` file.
2. Ask the user to switch to the first reviewer model.
3. Run `prepare-review --id <name>`.
4. The active model answers the generated prompt.
5. Save the answer with `save-review --id <name>`.
6. Repeat review with each manually selected model.
7. Require at least two reviews before judging.
8. Ask the user to switch to the judge model.
9. Run `prepare-judge --id <name>`.
10. The judge model outputs accepted issues, rejected issues, a final plan, and a coding-agent handoff.
11. Save the judge output with `save-judge --id <name>`.
12. Ask the user to switch to the verifier model.
13. Run `prepare-verify --id <name>`.
14. Save the verification with `save-verify --id <name>`.

## Judge Extraction Rule

The judge prompt must require these exact markers:

```text
BEGIN_FINAL_REVISED_PLAN
...
END_FINAL_REVISED_PLAN
```

`save-judge` must extract only the content between those markers into:

```text
judge/final-revised-plan.md
```

If either marker is missing or the extracted content is empty, fail with a clear error. Do not copy the full judge output into `final-revised-plan.md`.

## Verification Status Rule

The verifier output must include one structured verdict line:

```text
Verdict: approved
```

or:

```text
Verdict: needs_revision
```

or:

```text
Verdict: blocked
```

`save-verify` must use this line to update metadata status. Do not infer status from loose words like `High` or `Critical`.

## Metadata

Each run stores `metadata.json`:

```json
{
  "run_id": "2026-07-09-001",
  "status": "started",
  "created_at": "2026-07-09T03:30:00+08:00",
  "updated_at": "2026-07-09T03:45:00+08:00",
  "original_input_file": "docs/auth-refactor-plan.md",
  "stored_input_file": "input-plan.md",
  "reviews": [],
  "judge": null,
  "verifier": null
}
```

Supported statuses:

```text
started
reviewing
reviews_completed
judge_completed
approved
needs_revision
blocked
```

## Acceptance Criteria

The MVP is complete when this workflow works:

```bash
python3 scripts/plan_review.py start docs/sample-plan.md
python3 scripts/plan_review.py prepare-review --id model-a
python3 scripts/plan_review.py save-review --id model-a --content-file review-a.md
python3 scripts/plan_review.py prepare-review --id model-b
python3 scripts/plan_review.py save-review --id model-b --content-file review-b.md
python3 scripts/plan_review.py prepare-judge --id judge-model
python3 scripts/plan_review.py save-judge --id judge-model --content-file judge-output.md
python3 scripts/plan_review.py prepare-verify --id verifier-model
python3 scripts/plan_review.py save-verify --id verifier-model --content-file verify-output.md
python3 scripts/plan_review.py status
```

The final plan must be saved at:

```text
plan-review-runs/<run-id>/judge/final-revised-plan.md
```

Tests must cover:

1. Starting a run from Markdown.
2. Preparing and saving reviews.
3. Duplicate reviewer IDs.
4. Judge marker extraction.
5. Verifier structured verdict parsing.
6. Clear `list` output when no runs exist.
