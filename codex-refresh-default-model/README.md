# Codex Refresh Default Model

Linux-only Codex skill for diagnosing stale model metadata and safely refreshing the configured default model.

The skill is intentionally fail-closed. It resolves the current official target at runtime, validates local availability, backs up configuration and cache state, and refuses ambiguous or unsafe process operations. It does not download binaries, perform authenticated entitlement checks, or touch unrelated services.

## Run manually

```bash
python3 scripts/refresh_codex_default_model.py --check --codex-home "$CODEX_HOME" --json
python3 scripts/refresh_codex_default_model.py --apply --codex-home "$CODEX_HOME" --target "$TARGET" --json
```

`--apply` is for a Linux user installation only. If graceful termination requires force-kill, the command exits with code `2`; obtain explicit user approval and re-run with `--approve-kill`.

The implementation and operational guardrails are documented in [SKILL.md](SKILL.md).
