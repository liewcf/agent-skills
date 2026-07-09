# Plan Review

Manual multi-model review for implementation plans.

This skill helps a user run the same plan through several manually selected models, then use one model as judge and another as final verifier. It does not route models or call external model APIs.

## Coding Agent Workflow

Use natural language to trigger the skill. Real `/plan-review ...` slash commands are not part of the MVP yet.

Start with:

```text
Use plan-review to review docs/my-plan.md
```

or:

```text
Start a plan-review run for docs/my-plan.md
```

The coding agent should run:

```bash
python3 scripts/plan_review.py start docs/my-plan.md
```

Then switch to the first reviewer model and ask:

```text
Run plan-review reviewer as qwen
```

The agent should:

1. Run `python3 scripts/plan_review.py prepare-review --id qwen`.
2. Read the prompt file printed by the command.
3. Answer the prompt using the active model.
4. Save the answer with `python3 scripts/plan_review.py save-review --id qwen`.

Repeat with another manually selected model:

```text
Run plan-review reviewer as deepseek
```

After at least two reviews, switch to the judge model and ask:

```text
Run plan-review judge as gpt-5-5
```

The agent should prepare the judge prompt, answer it, and save it. The judge output must include:

```text
BEGIN_FINAL_REVISED_PLAN
...final revised plan...
END_FINAL_REVISED_PLAN
```

Then switch to the verifier model and ask:

```text
Run plan-review verifier as glm
```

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

Check progress with:

```text
Show plan-review status
```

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
