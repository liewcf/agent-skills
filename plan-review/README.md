# Plan Review

Manual multi-model review for implementation plans.

This skill helps a user run the same plan through several manually selected models, then use one model as judge and another as final verifier. It does not route models or call external model APIs.

## Coding Agent Workflow

After installing the skill, use it from any coding agent that can read the
skill files and run shell commands, such as Codex, Claude Code, or another local
agent.

Use natural language to trigger the skill. The agent should follow `SKILL.md`
and run the Python CLI in this package. Real `/plan-review ...` slash commands
are not part of the MVP yet.

The skill is manual. It does not call other model APIs and it does not switch
models for you. Switch the active coding agent or model yourself, then ask that
agent to run the next plan-review step.

The workflow has five phases:

1. Start a run from the plan file.
2. Collect two or more reviewer outputs from different models.
3. Ask one judge model to merge the reviews into a final revised plan.
4. Ask one verifier model to approve, reject, or block the final revised plan.
5. Check status and use the final revised plan for implementation.

### 1. Start The Run

Ask the first agent:

```text
Use the plan-review skill to review docs/my-plan.md
```

The agent should run:

```bash
python3 scripts/plan_review.py start docs/my-plan.md
```

This creates a run under `plan-review-runs/` and saves a copy of the input plan.

### 2. Run Reviewer Models

Switch to the first reviewer model, then ask:

```text
Continue the current plan-review run as reviewer qwen
```

The agent should run:

```bash
python3 scripts/plan_review.py prepare-review --id qwen
```

Then the agent should:

1. Read the prompt file printed by the command.
2. Answer the prompt using the active model.
3. Save the answer:

```bash
python3 scripts/plan_review.py save-review --id qwen
```

Repeat this step with at least one more model:

```text
Continue the current plan-review run as reviewer deepseek
```

```bash
python3 scripts/plan_review.py prepare-review --id deepseek
python3 scripts/plan_review.py save-review --id deepseek
```

### 3. Run The Judge

After at least two reviews, switch to the judge model and ask:

```text
Continue the current plan-review run as judge gpt-5-5
```

The agent should run:

```bash
python3 scripts/plan_review.py prepare-judge --id gpt-5-5
```

Then the agent should read the prompt, answer it, and save the judge output:

```bash
python3 scripts/plan_review.py save-judge --id gpt-5-5
```

The judge output must include the final revised plan between these markers:

```text
BEGIN_FINAL_REVISED_PLAN
...final revised plan...
END_FINAL_REVISED_PLAN
```

The skill saves that marked section to `judge/final-revised-plan.md`.

### 4. Run The Verifier

Switch to the verifier model and ask:

```text
Continue the current plan-review run as verifier glm
```

The agent should run:

```bash
python3 scripts/plan_review.py prepare-verify --id glm
```

Then the agent should read the prompt, answer it, and save the verifier output:

```bash
python3 scripts/plan_review.py save-verify --id glm
```

The verifier output must include one verdict line:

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

### 5. Check Status

```text
Show plan-review status
```

The agent should run:

```bash
python3 scripts/plan_review.py status
```

When the verdict is `approved`, use `plan-review-runs/<run-id>/judge/final-revised-plan.md`
as the implementation handoff.

If the verdict is `needs_revision`, update the plan and start a new run. If the
verdict is `blocked`, fix the blocker before implementation.

## CLI Commands

Start a run:

```bash
python3 scripts/plan_review.py start docs/my-plan.md
```

Prepare a reviewer prompt:

```bash
python3 scripts/plan_review.py prepare-review --id qwen
```

After the active model answers, save the answer:

```bash
python3 scripts/plan_review.py save-review --id qwen --content-file review-qwen.md
```

Repeat with other models. Then prepare and save the judge output:

```bash
python3 scripts/plan_review.py prepare-judge --id qwen-max
python3 scripts/plan_review.py save-judge --id qwen-max --content-file judge-output.md
```

Then prepare and save verification:

```bash
python3 scripts/plan_review.py prepare-verify --id glm
python3 scripts/plan_review.py save-verify --id glm --content-file verify-output.md
```

Check progress:

```bash
python3 scripts/plan_review.py status
python3 scripts/plan_review.py list
```

The save commands can also read from stdin when `--content-file` is omitted:

```bash
python3 scripts/plan_review.py save-review --id qwen
```

Use `--base-dir` when the run output should be written somewhere other than the current working directory:

```bash
python3 scripts/plan_review.py --base-dir /path/to/project start docs/plan.md
```

Use `--run <run-id>` to operate on a run that is not the current one (applies to `prepare-*`, `save-*`, and `status`):

```bash
python3 scripts/plan_review.py status --run 2026-07-09-001
```

Use `--overwrite` to replace an existing review, judge, or verifier entry that shares the same `--id`:

```bash
python3 scripts/plan_review.py save-review --id qwen --overwrite
```

## Output

Runs are saved in the current working directory:

```text
plan-review-runs/
  current
  2026-07-09-001/
    input-plan.md
    metadata.json
    reviews/
    judge/
      final-revised-plan.md
    verify/
    .tmp/
```

Generated run content is ignored by this skill package by default.

## Limits

- The user must switch models manually.
- The skill does not call model APIs.
- Slash command support depends on the host app. The Python CLI is the base interface.

## Run Tests

```bash
python3 -m unittest tests.test_plan_review
```

Run a single test:

```bash
python3 -m unittest tests.test_plan_review.PlanReviewCliTest.test_review_judge_verify_workflow
```
