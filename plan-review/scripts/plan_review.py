#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
from datetime import datetime
from pathlib import Path


SKILL_ROOT = Path(__file__).resolve().parents[1]
RUNS_DIR_NAME = "plan-review-runs"
VALID_VERDICTS = {"approved", "needs_revision", "blocked"}


class PlanReviewError(Exception):
    pass


def now_iso() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def sanitize_id(raw: str) -> str:
    value = raw.strip().lower()
    value = re.sub(r"[^a-z0-9]+", "-", value)
    value = re.sub(r"-+", "-", value).strip("-")
    if not value:
        raise PlanReviewError("Invalid or empty --id.")
    return value


def runs_root(base_dir: Path) -> Path:
    return base_dir / RUNS_DIR_NAME


def create_run_id(base_dir: Path) -> str:
    today = datetime.now().astimezone().strftime("%Y-%m-%d")
    root = runs_root(base_dir)
    root.mkdir(parents=True, exist_ok=True)
    existing = sorted(path.name for path in root.glob(f"{today}-*") if path.is_dir())
    if not existing:
        return f"{today}-001"
    last = max(int(name.rsplit("-", 1)[1]) for name in existing)
    return f"{today}-{last + 1:03d}"


def current_file(base_dir: Path) -> Path:
    return runs_root(base_dir) / "current"


def get_run_dir(base_dir: Path, run_id: str | None = None) -> Path:
    if run_id is None:
        marker = current_file(base_dir)
        if not marker.exists():
            raise PlanReviewError("No active run. Start one with start <plan-file.md>.")
        run_id = marker.read_text(encoding="utf-8").strip()
    run_dir = runs_root(base_dir) / run_id
    if not run_dir.is_dir():
        raise PlanReviewError(f"Run not found: {run_id}")
    return run_dir


def load_metadata(run_dir: Path) -> dict:
    path = run_dir / "metadata.json"
    if not path.exists():
        raise PlanReviewError("Missing metadata.json.")
    return json.loads(path.read_text(encoding="utf-8"))


def save_metadata(run_dir: Path, metadata: dict) -> None:
    metadata["updated_at"] = now_iso()
    (run_dir / "metadata.json").write_text(
        json.dumps(metadata, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )


def read_text_arg(content_file: str | None) -> str:
    if content_file:
        content = Path(content_file).read_text(encoding="utf-8")
    else:
        content = sys.stdin.read()
    if not content.strip():
        raise PlanReviewError("Save attempted without content.")
    return content


def prompt_template(name: str) -> str:
    return (SKILL_ROOT / "prompts" / f"{name}.md").read_text(encoding="utf-8")


def substitute(template: str, placeholder: str, value: str) -> str:
    return value.join(template.split(placeholder))


def ensure_run_dirs(run_dir: Path) -> None:
    for name in ("reviews", "judge", "verify", ".tmp"):
        (run_dir / name).mkdir(parents=True, exist_ok=True)


def start_run(base_dir: Path, plan_file: Path) -> None:
    if not plan_file.exists():
        raise PlanReviewError(f"Input file does not exist: {plan_file}")
    if plan_file.suffix.lower() not in {".md", ".markdown"}:
        raise PlanReviewError("Input file must be Markdown: .md or .markdown.")
    run_id = create_run_id(base_dir)
    run_dir = runs_root(base_dir) / run_id
    ensure_run_dirs(run_dir)
    shutil.copyfile(plan_file, run_dir / "input-plan.md")
    metadata = {
        "run_id": run_id,
        "status": "started",
        "created_at": now_iso(),
        "updated_at": now_iso(),
        "original_input_file": str(plan_file),
        "stored_input_file": "input-plan.md",
        "reviews": [],
        "judge": None,
        "verifier": None,
    }
    save_metadata(run_dir, metadata)
    current_file(base_dir).write_text(f"{run_id}\n", encoding="utf-8")
    print(f"Started run: {run_id}")
    print("Next: switch to a reviewer model and run prepare-review --id <name>")


def input_plan(run_dir: Path) -> str:
    path = run_dir / "input-plan.md"
    if not path.exists():
        raise PlanReviewError("Missing input-plan.md.")
    return path.read_text(encoding="utf-8")


def write_prompt(run_dir: Path, name: str, prompt: str) -> Path:
    path = run_dir / ".tmp" / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(prompt, encoding="utf-8")
    return path


def prepare_review(base_dir: Path, reviewer_id: str, run_id: str | None) -> None:
    safe_id = sanitize_id(reviewer_id)
    run_dir = get_run_dir(base_dir, run_id)
    prompt = substitute(prompt_template("review"), "{{IMPLEMENTATION_PLAN}}", input_plan(run_dir))
    path = write_prompt(run_dir, f"review-{safe_id}-prompt.md", prompt)
    print(f"Prompt written: {path}")
    print("Answer this prompt with the active model, then run save-review.")


def next_review_number(run_dir: Path) -> int:
    return len(sorted((run_dir / "reviews").glob("*-review-*.md"))) + 1


def ensure_unique(kind: str, metadata: dict, safe_id: str, overwrite: bool) -> None:
    if overwrite:
        return
    if kind == "review":
        ids = {item["id"] for item in metadata["reviews"]}
        if safe_id in ids:
            raise PlanReviewError(f"Duplicate reviewer ID: {safe_id}. Use --overwrite.")
    elif metadata.get(kind) and metadata[kind].get("id") == safe_id:
        raise PlanReviewError(f"Duplicate {kind} ID: {safe_id}. Use --overwrite.")


def save_review(
    base_dir: Path, reviewer_id: str, content: str, run_id: str | None, overwrite: bool
) -> None:
    safe_id = sanitize_id(reviewer_id)
    run_dir = get_run_dir(base_dir, run_id)
    metadata = load_metadata(run_dir)
    ensure_unique("review", metadata, safe_id, overwrite)
    existing = next((item for item in metadata["reviews"] if item["id"] == safe_id), None)
    if existing and overwrite:
        rel = existing["file"]
    else:
        rel = f"reviews/{next_review_number(run_dir):02d}-review-{safe_id}.md"
    (run_dir / rel).write_text(content, encoding="utf-8")
    if existing:
        existing.update({"file": rel, "created_at": now_iso()})
    else:
        metadata["reviews"].append({"id": safe_id, "file": rel, "created_at": now_iso()})
    metadata["status"] = "reviews_completed" if len(metadata["reviews"]) >= 2 else "reviewing"
    save_metadata(run_dir, metadata)
    print(f"Saved review: {rel}")
    print("Next: add another review or run prepare-judge --id <name>")


def format_reviews(run_dir: Path, metadata: dict) -> str:
    parts = []
    for item in metadata["reviews"]:
        content = (run_dir / item["file"]).read_text(encoding="utf-8")
        parts.append(f"## Review: {item['id']}\n\n{content.strip()}\n")
    return "\n---\n\n".join(parts)


def prepare_judge(base_dir: Path, judge_id: str, run_id: str | None) -> None:
    safe_id = sanitize_id(judge_id)
    run_dir = get_run_dir(base_dir, run_id)
    metadata = load_metadata(run_dir)
    if len(metadata["reviews"]) < 2:
        raise PlanReviewError(
            f"Cannot run judge yet. At least 2 reviews are required, but only {len(metadata['reviews'])} review exists."
        )
    prompt = prompt_template("judge")
    prompt = substitute(prompt, "{{IMPLEMENTATION_PLAN}}", input_plan(run_dir))
    prompt = substitute(prompt, "{{REVIEWS}}", format_reviews(run_dir, metadata))
    path = write_prompt(run_dir, f"judge-{safe_id}-prompt.md", prompt)
    print(f"Prompt written: {path}")
    print("Answer this prompt with the active judge model, then run save-judge.")


def extract_final_plan(content: str) -> str:
    start = "BEGIN_FINAL_REVISED_PLAN"
    end = "END_FINAL_REVISED_PLAN"
    if start not in content or end not in content:
        raise PlanReviewError(
            "Could not extract final plan. Include BEGIN_FINAL_REVISED_PLAN and END_FINAL_REVISED_PLAN."
        )
    extracted = content.split(start, 1)[1].split(end, 1)[0].strip()
    if not extracted:
        raise PlanReviewError("Extracted final plan is empty.")
    return extracted + "\n"


def save_judge(
    base_dir: Path, judge_id: str, content: str, run_id: str | None, overwrite: bool
) -> None:
    safe_id = sanitize_id(judge_id)
    run_dir = get_run_dir(base_dir, run_id)
    metadata = load_metadata(run_dir)
    if len(metadata["reviews"]) < 2:
        raise PlanReviewError(
            f"Cannot save judge yet. At least 2 reviews are required, but only {len(metadata['reviews'])} review exists."
        )
    ensure_unique("judge", metadata, safe_id, overwrite)
    rel = f"judge/judge-{safe_id}.md"
    (run_dir / rel).write_text(content, encoding="utf-8")
    final_rel = "judge/final-revised-plan.md"
    (run_dir / final_rel).write_text(extract_final_plan(content), encoding="utf-8")
    metadata["judge"] = {
        "id": safe_id,
        "file": rel,
        "final_plan_file": final_rel,
        "created_at": now_iso(),
    }
    metadata["status"] = "judge_completed"
    save_metadata(run_dir, metadata)
    print(f"Saved judge output: {rel}")
    print("Next: switch to verifier model and run prepare-verify --id <name>")


def prepare_verify(base_dir: Path, verifier_id: str, run_id: str | None) -> None:
    safe_id = sanitize_id(verifier_id)
    run_dir = get_run_dir(base_dir, run_id)
    final_path = run_dir / "judge" / "final-revised-plan.md"
    if not final_path.exists():
        raise PlanReviewError("Verify requires judge/final-revised-plan.md.")
    prompt = substitute(prompt_template("verify"), "{{FINAL_REVISED_PLAN}}", final_path.read_text(encoding="utf-8"))
    path = write_prompt(run_dir, f"verify-{safe_id}-prompt.md", prompt)
    print(f"Prompt written: {path}")
    print("Answer this prompt with the active verifier model, then run save-verify.")


def parse_verdict(content: str) -> str:
    match = re.search(r"(?im)^verdict:\s*([a-z_]+)\s*$", content)
    if not match:
        raise PlanReviewError(
            "Verdict line is required: Verdict: approved, Verdict: needs_revision, or Verdict: blocked."
        )
    verdict = match.group(1).lower()
    if verdict not in VALID_VERDICTS:
        raise PlanReviewError(f"Invalid verifier verdict: {verdict}")
    return verdict


def save_verify(
    base_dir: Path, verifier_id: str, content: str, run_id: str | None, overwrite: bool
) -> None:
    safe_id = sanitize_id(verifier_id)
    run_dir = get_run_dir(base_dir, run_id)
    metadata = load_metadata(run_dir)
    if not (run_dir / "judge" / "final-revised-plan.md").exists():
        raise PlanReviewError("Verify attempted before judge.")
    ensure_unique("verifier", metadata, safe_id, overwrite)
    verdict = parse_verdict(content)
    rel = f"verify/verification-{safe_id}.md"
    (run_dir / rel).write_text(content, encoding="utf-8")
    metadata["verifier"] = {
        "id": safe_id,
        "file": rel,
        "created_at": now_iso(),
        "verdict": verdict,
    }
    metadata["status"] = verdict
    save_metadata(run_dir, metadata)
    print(f"Saved verifier output: {rel}")
    print(f"Status: {verdict}")


def next_command(metadata: dict) -> str:
    if len(metadata["reviews"]) < 2:
        return "prepare-review --id <name>"
    if not metadata.get("judge"):
        return "prepare-judge --id <name>"
    if not metadata.get("verifier"):
        return "prepare-verify --id <name>"
    return "complete"


def show_status(base_dir: Path, run_id: str | None) -> None:
    run_dir = get_run_dir(base_dir, run_id)
    metadata = load_metadata(run_dir)
    print(f"Current run: {metadata['run_id']}")
    print(f"Input plan: {metadata['stored_input_file']}")
    print(f"Original source: {metadata['original_input_file']}")
    print("Reviews completed:")
    for item in metadata["reviews"]:
        print(f"- {item['id']}")
    print(f"Judge: {(metadata.get('judge') or {}).get('id', 'not completed')}")
    print(f"Verifier: {(metadata.get('verifier') or {}).get('id', 'not completed')}")
    print(f"Current status: {metadata['status']}")
    print(f"Next: {next_command(metadata)}")


def list_runs(base_dir: Path) -> None:
    root = runs_root(base_dir)
    if not root.exists():
        print("No runs.")
        return
    found = False
    for run_dir in sorted((p for p in root.iterdir() if p.is_dir()), reverse=True):
        try:
            metadata = load_metadata(run_dir)
        except PlanReviewError:
            continue
        found = True
        print(
            f"{metadata['run_id']}  {metadata['status']}  {metadata['original_input_file']}"
        )
    if not found:
        print("No runs.")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="plan_review")
    parser.add_argument("--base-dir", type=Path, default=Path.cwd())
    sub = parser.add_subparsers(dest="command", required=True)

    start = sub.add_parser("start")
    start.add_argument("plan_file", type=Path)

    for name in ("prepare-review", "prepare-judge", "prepare-verify"):
        cmd = sub.add_parser(name)
        cmd.add_argument("--id", required=True)
        cmd.add_argument("--run")

    for name in ("save-review", "save-judge", "save-verify"):
        cmd = sub.add_parser(name)
        cmd.add_argument("--id", required=True)
        cmd.add_argument("--run")
        cmd.add_argument("--content-file")
        cmd.add_argument("--overwrite", action="store_true")

    status = sub.add_parser("status")
    status.add_argument("--run")
    sub.add_parser("list")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    base_dir = args.base_dir.resolve()
    try:
        if args.command == "start":
            start_run(base_dir, args.plan_file)
        elif args.command == "prepare-review":
            prepare_review(base_dir, args.id, args.run)
        elif args.command == "save-review":
            save_review(
                base_dir, args.id, read_text_arg(args.content_file), args.run, args.overwrite
            )
        elif args.command == "prepare-judge":
            prepare_judge(base_dir, args.id, args.run)
        elif args.command == "save-judge":
            save_judge(
                base_dir, args.id, read_text_arg(args.content_file), args.run, args.overwrite
            )
        elif args.command == "prepare-verify":
            prepare_verify(base_dir, args.id, args.run)
        elif args.command == "save-verify":
            save_verify(
                base_dir, args.id, read_text_arg(args.content_file), args.run, args.overwrite
            )
        elif args.command == "status":
            show_status(base_dir, args.run)
        elif args.command == "list":
            list_runs(base_dir)
        return 0
    except PlanReviewError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
