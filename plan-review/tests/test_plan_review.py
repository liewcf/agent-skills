import json
import subprocess
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "plan_review.py"


def run_cli(tmp_path, *args, input_text=None):
    return subprocess.run(
        [sys.executable, str(SCRIPT), "--base-dir", str(tmp_path), *args],
        input=input_text,
        text=True,
        capture_output=True,
        check=False,
    )


class PlanReviewCliTest(unittest.TestCase):
    def setUp(self):
        import tempfile

        self.tmp = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_start_creates_run_from_markdown_plan(self):
        plan = self.tmp_path / "plan.md"
        plan.write_text("# Plan\n\nBuild the thing.\n", encoding="utf-8")

        result = run_cli(self.tmp_path, "start", str(plan))

        self.assertEqual(result.returncode, 0, result.stderr)
        run_dir = self.tmp_path / "plan-review-runs" / "current"
        run_id = run_dir.read_text(encoding="utf-8").strip()
        metadata = json.loads(
            (self.tmp_path / "plan-review-runs" / run_id / "metadata.json").read_text(
                encoding="utf-8"
            )
        )
        self.assertEqual(
            (self.tmp_path / "plan-review-runs" / run_id / "input-plan.md").read_text(
                encoding="utf-8"
            ),
            "# Plan\n\nBuild the thing.\n",
        )
        self.assertEqual(metadata["status"], "started")
        self.assertEqual(metadata["stored_input_file"], "input-plan.md")
        self.assertIn("Next:", result.stdout)

    def test_review_judge_verify_workflow(self):
        plan = self.tmp_path / "plan.md"
        plan.write_text("# Plan\n\nBuild the thing.\n", encoding="utf-8")
        self.assertEqual(run_cli(self.tmp_path, "start", str(plan)).returncode, 0)

        prompt = run_cli(self.tmp_path, "prepare-review", "--id", "GPT-5.5 Thinking")
        self.assertEqual(prompt.returncode, 0, prompt.stderr)
        self.assertIn("gpt-5-5-thinking", prompt.stdout)

        saved = run_cli(
            self.tmp_path,
            "save-review",
            "--id",
            "GPT-5.5 Thinking",
            input_text="## Top 10 Issues\n\nNone.\n",
        )
        self.assertEqual(saved.returncode, 0, saved.stderr)

        duplicate = run_cli(
            self.tmp_path,
            "save-review",
            "--id",
            "gpt-5-5-thinking",
            input_text="duplicate\n",
        )
        self.assertNotEqual(duplicate.returncode, 0)
        self.assertIn("Duplicate reviewer ID", duplicate.stderr)

        self.assertEqual(
            run_cli(
                self.tmp_path, "save-review", "--id", "qwen", input_text="Review two\n"
            ).returncode,
            0,
        )

        judge_prompt = run_cli(self.tmp_path, "prepare-judge", "--id", "judge/model")
        self.assertEqual(judge_prompt.returncode, 0, judge_prompt.stderr)
        self.assertIn("judge-model", judge_prompt.stdout)
        judge_output = """# Executive Verdict

Verdict: Ready to implement

BEGIN_FINAL_REVISED_PLAN
# Final Plan

Do it safely.
END_FINAL_REVISED_PLAN

# Coding-Agent Handoff
Ship the final plan.
"""
        self.assertEqual(
            run_cli(
                self.tmp_path, "save-judge", "--id", "judge/model", input_text=judge_output
            ).returncode,
            0,
        )

        verify_prompt = run_cli(self.tmp_path, "prepare-verify", "--id", "verifier")
        self.assertEqual(verify_prompt.returncode, 0, verify_prompt.stderr)

        verify = run_cli(
            self.tmp_path,
            "save-verify",
            "--id",
            "verifier",
            input_text="Verdict: approved\n\nApproved for implementation.\n",
        )
        self.assertEqual(verify.returncode, 0, verify.stderr)

        current = (self.tmp_path / "plan-review-runs" / "current").read_text(
            encoding="utf-8"
        ).strip()
        run_root = self.tmp_path / "plan-review-runs" / current
        self.assertTrue((run_root / "reviews" / "01-review-gpt-5-5-thinking.md").exists())
        self.assertTrue((run_root / "reviews" / "02-review-qwen.md").exists())
        self.assertEqual(
            (run_root / "judge" / "final-revised-plan.md").read_text(
                encoding="utf-8"
            ).strip(),
            "# Final Plan\n\nDo it safely.",
        )
        metadata = json.loads((run_root / "metadata.json").read_text(encoding="utf-8"))
        self.assertEqual(metadata["status"], "approved")
        self.assertEqual(metadata["verifier"]["verdict"], "approved")

    def test_verify_uses_structured_verdict_not_keyword_guessing(self):
        plan = self.tmp_path / "plan.md"
        plan.write_text("# Plan\n", encoding="utf-8")
        self.assertEqual(run_cli(self.tmp_path, "start", str(plan)).returncode, 0)
        self.assertEqual(
            run_cli(self.tmp_path, "save-review", "--id", "a", input_text="A\n").returncode,
            0,
        )
        self.assertEqual(
            run_cli(self.tmp_path, "save-review", "--id", "b", input_text="B\n").returncode,
            0,
        )
        self.assertEqual(
            run_cli(
                self.tmp_path,
                "save-judge",
                "--id",
                "judge",
                input_text="BEGIN_FINAL_REVISED_PLAN\n# Final\nEND_FINAL_REVISED_PLAN\n",
            ).returncode,
            0,
        )

        result = run_cli(
            self.tmp_path,
            "save-verify",
            "--id",
            "verifier",
            input_text="No High-risk issues found.\n",
        )

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Verdict line is required", result.stderr)

    def test_list_without_runs_is_clear(self):
        (self.tmp_path / "plan-review-runs").mkdir()

        result = run_cli(self.tmp_path, "list")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "No runs.")
