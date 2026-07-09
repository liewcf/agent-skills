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

    def test_start_accepts_markdown_extension(self):
        plan = self.tmp_path / "plan.markdown"
        plan.write_text("# Plan\n\nBuild the thing.\n", encoding="utf-8")

        result = run_cli(self.tmp_path, "start", str(plan))

        self.assertEqual(result.returncode, 0, result.stderr)

    def test_judge_blocked_without_two_reviews(self):
        plan = self.tmp_path / "plan.md"
        plan.write_text("# Plan\n", encoding="utf-8")
        self.assertEqual(run_cli(self.tmp_path, "start", str(plan)).returncode, 0)
        self.assertEqual(
            run_cli(self.tmp_path, "save-review", "--id", "a", input_text="A\n").returncode,
            0,
        )

        prepare = run_cli(self.tmp_path, "prepare-judge", "--id", "j")
        self.assertNotEqual(prepare.returncode, 0)
        self.assertIn("2 reviews", prepare.stderr)

        save = run_cli(
            self.tmp_path,
            "save-judge",
            "--id",
            "j",
            input_text="BEGIN_FINAL_REVISED_PLAN\n# Final\nEND_FINAL_REVISED_PLAN\n",
        )
        self.assertNotEqual(save.returncode, 0)

    def test_verify_blocked_before_judge(self):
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

        prepare = run_cli(self.tmp_path, "prepare-verify", "--id", "v")
        self.assertNotEqual(prepare.returncode, 0)
        self.assertIn("final-revised-plan", prepare.stderr)

        save = run_cli(
            self.tmp_path, "save-verify", "--id", "v", input_text="Verdict: approved\n"
        )
        self.assertNotEqual(save.returncode, 0)

    def test_extract_final_plan_requires_nonempty_markers(self):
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

        missing = run_cli(
            self.tmp_path, "save-judge", "--id", "j", input_text="no markers here\n"
        )
        self.assertNotEqual(missing.returncode, 0)
        self.assertIn("BEGIN_FINAL_REVISED_PLAN", missing.stderr)

        empty = run_cli(
            self.tmp_path,
            "save-judge",
            "--id",
            "j",
            input_text="BEGIN_FINAL_REVISED_PLAN\n   \nEND_FINAL_REVISED_PLAN\n",
        )
        self.assertNotEqual(empty.returncode, 0)
        self.assertIn("empty", empty.stderr.lower())

    def test_invalid_verdict_value_is_rejected(self):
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
                "j",
                input_text="BEGIN_FINAL_REVISED_PLAN\n# Final\nEND_FINAL_REVISED_PLAN\n",
            ).returncode,
            0,
        )

        result = run_cli(
            self.tmp_path, "save-verify", "--id", "v", input_text="Verdict: maybe\n"
        )

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Invalid verifier verdict", result.stderr)

    def test_overwrite_replaces_existing_review_in_place(self):
        plan = self.tmp_path / "plan.md"
        plan.write_text("# Plan\n", encoding="utf-8")
        self.assertEqual(run_cli(self.tmp_path, "start", str(plan)).returncode, 0)
        self.assertEqual(
            run_cli(self.tmp_path, "save-review", "--id", "a", input_text="original\n").returncode,
            0,
        )

        duplicate = run_cli(
            self.tmp_path, "save-review", "--id", "a", input_text="dup\n"
        )
        self.assertNotEqual(duplicate.returncode, 0)
        self.assertIn("Duplicate reviewer ID", duplicate.stderr)

        overwritten = run_cli(
            self.tmp_path,
            "save-review",
            "--id",
            "a",
            "--overwrite",
            input_text="replaced\n",
        )
        self.assertEqual(overwritten.returncode, 0, overwritten.stderr)

        current = (
            (self.tmp_path / "plan-review-runs" / "current").read_text(encoding="utf-8").strip()
        )
        reviews_dir = self.tmp_path / "plan-review-runs" / current / "reviews"
        review_files = sorted(reviews_dir.glob("*.md"))
        self.assertEqual(len(review_files), 1)
        self.assertIn("replaced", review_files[0].read_text(encoding="utf-8"))

    def test_run_flag_targets_non_current_run(self):
        plan = self.tmp_path / "plan.md"
        plan.write_text("# Plan\n", encoding="utf-8")
        self.assertEqual(run_cli(self.tmp_path, "start", str(plan)).returncode, 0)
        first_run = (
            (self.tmp_path / "plan-review-runs" / "current").read_text(encoding="utf-8").strip()
        )

        plan2 = self.tmp_path / "plan2.md"
        plan2.write_text("# Plan 2\n", encoding="utf-8")
        self.assertEqual(run_cli(self.tmp_path, "start", str(plan2)).returncode, 0)
        second_run = (
            (self.tmp_path / "plan-review-runs" / "current").read_text(encoding="utf-8").strip()
        )
        self.assertNotEqual(first_run, second_run)

        prepare = run_cli(
            self.tmp_path, "prepare-review", "--id", "x", "--run", first_run
        )
        self.assertEqual(prepare.returncode, 0, prepare.stderr)

        status = run_cli(self.tmp_path, "status", "--run", first_run)
        self.assertEqual(status.returncode, 0, status.stderr)
        self.assertIn(first_run, status.stdout)

    def test_content_file_path_matches_stdin(self):
        plan = self.tmp_path / "plan.md"
        plan.write_text("# Plan\n", encoding="utf-8")
        self.assertEqual(run_cli(self.tmp_path, "start", str(plan)).returncode, 0)

        content_file = self.tmp_path / "review-content.md"
        content_file.write_text("from file\n", encoding="utf-8")

        result = run_cli(
            self.tmp_path, "save-review", "--id", "a", "--content-file", str(content_file)
        )
        self.assertEqual(result.returncode, 0, result.stderr)

        current = (
            (self.tmp_path / "plan-review-runs" / "current").read_text(encoding="utf-8").strip()
        )
        review_path = self.tmp_path / "plan-review-runs" / current / "reviews" / "01-review-a.md"
        self.assertEqual(review_path.read_text(encoding="utf-8"), "from file\n")

