#!/usr/bin/env python3
"""Safely diagnose and repair a stale Linux Codex model configuration.

The command is intentionally conservative. It performs no writes in --check
mode, requires a resolved target and local metadata availability before
editing config.toml, and refuses ambiguous or unsafe process operations.
"""

from __future__ import annotations

import argparse
import dataclasses
import errno
import fcntl
import json
import os
import re
import shutil
import signal
import stat
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

try:
    import tomllib
except ImportError:  # pragma: no cover - guarded by the CLI version contract
    tomllib = None  # type: ignore[assignment]


# OpenAI documents that appending .md returns the machine-readable page form.
SOURCE_URL = "https://developers.openai.com/api/docs/guides/latest-model.md"
RELEASE_URL = "https://api.github.com/repos/openai/codex/releases/latest"
CACHE_NAME = "models_cache.json"
BACKUP_DIR_NAME = "codex-refresh-default-model"
TARGET_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{1,63}$")
# The official page currently uses the form: `alias` alias routes requests...
# This marker is deliberately generic and fails closed on zero or multiple hits.
ALIAS_MARKER_RE = re.compile(
    r"(?:^|[\s`'\"(])([a-z0-9][a-z0-9._-]{1,63})(?:[`'\"])?\s+alias\s+routes\b",
    re.IGNORECASE | re.MULTILINE,
)


class RefreshError(Exception):
    """Expected, user-actionable failure."""

    def __init__(self, message: str, *, code: int = 1, status: str = "failed") -> None:
        super().__init__(message)
        self.code = code
        self.status = status


@dataclasses.dataclass
class ProcessInfo:
    pid: int
    argv: list[str]
    exe: Path
    uid: int
    cwd: Path | None
    env: dict[str, str]
    unit: str | None = None


@dataclasses.dataclass
class RunState:
    codex_home: Path
    config_path: Path
    cache_path: Path
    target: str | None = None
    source_url: str = SOURCE_URL
    fetch_timestamp: str | None = None
    resolution_status: str = "unresolved"
    config_model: str | None = None
    metadata_contains_target: bool = False
    process: ProcessInfo | None = None
    managed_unit: str | None = None
    versions: dict[str, str | None] = dataclasses.field(
        default_factory=lambda: {"cli": None, "app_server": None, "latest_release": None}
    )
    actions_taken: list[str] = dataclasses.field(default_factory=list)
    backups: list[str] = dataclasses.field(default_factory=list)
    approval_required: bool = False
    error: str | None = None
    evidence: list[str] = dataclasses.field(default_factory=list)

    def as_json(self) -> dict[str, Any]:
        return {
            "target": self.target,
            "source_url": self.source_url,
            "fetch_timestamp": self.fetch_timestamp,
            "resolution_status": self.resolution_status,
            "config_path": str(self.config_path),
            "cache_path": str(self.cache_path),
            "config_model": self.config_model,
            "metadata_contains_target": self.metadata_contains_target,
            "versions": self.versions,
            "actions_taken": self.actions_taken,
            "backups": self.backups,
            "approval_required": self.approval_required,
            "error": self.error,
            "evidence": self.evidence,
        }


def now_timestamp() -> str:
    return time.strftime("%Y%m%d-%H%M%S", time.localtime()) + f"-{time.time_ns() % 1_000_000:06d}"


def resolve_codex_home(argument: str | None) -> Path:
    if argument:
        return Path(argument).expanduser().resolve()
    configured = os.environ.get("CODEX_HOME")
    if configured:
        return Path(configured).expanduser().resolve()
    home = os.environ.get("HOME")
    if not home:
        raise RefreshError("cannot resolve CODEX_HOME or HOME")
    return (Path(home).expanduser() / ".codex").resolve()


def validate_target(target: str) -> str:
    if not TARGET_RE.fullmatch(target):
        raise RefreshError("target is not a valid model slug; no changes made", code=3, status="target_unresolved")
    return target


def fetch_text(url: str, timeout: float = 15.0) -> tuple[str, str]:
    request = urllib.request.Request(url, headers={"User-Agent": "codex-refresh-default-model/1"})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            data = response.read()
            charset = response.headers.get_content_charset() or "utf-8"
            return data.decode(charset, errors="replace"), time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise RefreshError(f"official guidance could not be fetched: {exc}", code=3, status="unresolvable_network") from exc


def extract_documented_alias(text: str) -> str:
    candidates = sorted({match.group(1).lower() for match in ALIAS_MARKER_RE.finditer(text)})
    if len(candidates) != 1:
        if not candidates:
            raise RefreshError("official guidance did not expose one documented alias", code=3, status="unresolvable_parse")
        raise RefreshError(
            "official guidance exposed multiple documented aliases: " + ", ".join(candidates),
            code=3,
            status="unresolvable_parse",
        )
    return validate_target(candidates[0])


def resolve_target() -> tuple[str, str]:
    text, timestamp = fetch_text(SOURCE_URL)
    return extract_documented_alias(text), timestamp


def discover_codex_binary(codex_home: Path | None = None) -> Path:
    candidates: list[Path] = []
    configured = os.environ.get("CODEX_BIN")
    if configured:
        candidates.append(Path(configured).expanduser())
    configured_home = codex_home or (
        Path(os.environ["CODEX_HOME"]).expanduser() if os.environ.get("CODEX_HOME") else None
    )
    if configured_home:
        candidates.append(configured_home / "bin/codex")
    found = shutil.which("codex")
    if found:
        candidates.append(Path(found))
    candidates.extend([Path("/usr/local/bin/codex"), Path("/usr/bin/codex")])
    for candidate in candidates:
        if candidate and candidate.is_file() and os.access(candidate, os.X_OK):
            return candidate.resolve()
    raise RefreshError("could not locate an executable codex binary")


def run_capture(argv: Sequence[str], *, timeout: float = 5.0) -> str | None:
    try:
        result = subprocess.run(
            list(argv),
            check=False,
            capture_output=True,
            text=True,
            timeout=timeout,
            env=safe_subprocess_env(),
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    if result.returncode != 0:
        return None
    output = (result.stdout or result.stderr).strip()
    return output.splitlines()[0].strip() if output else None


def safe_subprocess_env() -> dict[str, str]:
    # Keep the caller's environment for normal commands, but never print it.
    return dict(os.environ)


def discover_versions(binary: Path, process: ProcessInfo | None) -> dict[str, str | None]:
    cli = run_capture([str(binary), "--version"])
    app_server = run_capture([str(binary), "app-server", "--version"])
    latest: str | None = None
    try:
        text, _ = fetch_text(RELEASE_URL, timeout=5.0)
        payload = json.loads(text)
        tag = payload.get("tag_name") if isinstance(payload, dict) else None
        latest = str(tag) if tag else None
    except (RefreshError, json.JSONDecodeError, TypeError, ValueError):
        latest = None
    if process and not app_server:
        app_server = cli
    return {"cli": cli, "app_server": app_server, "latest_release": latest}


def read_proc_bytes(pid: int, name: str) -> bytes:
    return (Path("/proc") / str(pid) / name).read_bytes()


def read_process(pid: int) -> ProcessInfo | None:
    try:
        argv = [part.decode(errors="replace") for part in read_proc_bytes(pid, "cmdline").split(b"\0") if part]
        if not argv:
            return None
        exe = Path(os.readlink(f"/proc/{pid}/exe")).resolve()
        uid = os.stat(f"/proc/{pid}").st_uid
        cwd: Path | None
        try:
            cwd = Path(os.readlink(f"/proc/{pid}/cwd"))
        except OSError:
            cwd = None
        env: dict[str, str] = {}
        try:
            for item in read_proc_bytes(pid, "environ").split(b"\0"):
                if b"=" in item:
                    key, value = item.split(b"=", 1)
                    env[key.decode(errors="replace")] = value.decode(errors="replace")
        except OSError:
            pass
        return ProcessInfo(pid=pid, argv=argv, exe=exe, uid=uid, cwd=cwd, env=env)
    except (OSError, ValueError):
        return None


def is_app_server_argv(argv: Sequence[str]) -> bool:
    if not argv or Path(argv[0]).name != "codex":
        return False
    try:
        app_index = list(argv).index("app-server")
        listen_index = list(argv).index("--listen", app_index + 1)
    except ValueError:
        return False
    return listen_index + 1 < len(argv) and argv[listen_index + 1].startswith("unix://")


def process_uses_binary(process: ProcessInfo, binary: Path) -> bool:
    try:
        return process.exe.resolve() == binary.resolve()
    except OSError:
        return False


def current_uid() -> int:
    return os.getuid()


def discover_processes(binary: Path) -> list[ProcessInfo]:
    proc_root = Path("/proc")
    if not proc_root.is_dir():
        return []
    matches: list[ProcessInfo] = []
    for entry in proc_root.iterdir():
        if not entry.name.isdigit():
            continue
        process = read_process(int(entry.name))
        if process and is_app_server_argv(process.argv) and process_uses_binary(process, binary) and process.uid == current_uid():
            matches.append(process)
    return matches


def systemd_unit_for_pid(pid: int) -> str | None:
    if shutil.which("systemctl") is None:
        return None
    try:
        result = subprocess.run(
            ["systemctl", "--user", "list-units", "--type=service", "--all", "--no-legend", "--plain"],
            check=False,
            capture_output=True,
            text=True,
            timeout=5,
            env=safe_subprocess_env(),
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    if result.returncode != 0:
        return None
    for line in result.stdout.splitlines():
        fields = line.split()
        if not fields:
            continue
        unit = fields[0]
        try:
            shown = subprocess.run(
                ["systemctl", "--user", "show", unit, "-p", "MainPID", "--value"],
                check=False,
                capture_output=True,
                text=True,
                timeout=3,
                env=safe_subprocess_env(),
            )
        except (OSError, subprocess.TimeoutExpired):
            continue
        if shown.returncode == 0 and shown.stdout.strip() == str(pid):
            return unit
    return None


def process_is_descendant(pid: int, ancestor_pid: int) -> bool:
    if pid == ancestor_pid:
        return True
    seen: set[int] = set()
    current = pid
    while current > 1 and current not in seen:
        seen.add(current)
        try:
            stat_text = (Path("/proc") / str(current) / "stat").read_text()
            closing_paren = stat_text.rfind(")")
            parent = int(stat_text[closing_paren + 2 :].split()[1])
        except (OSError, ValueError, IndexError):
            return False
        if parent == ancestor_pid:
            return True
        current = parent
    return False


def ensure_not_hosting_session(process: ProcessInfo) -> None:
    if process_is_descendant(os.getpid(), process.pid):
        raise RefreshError(
            "refusing to restart the app-server hosting this session; run --apply from an external Linux shell",
        )


def load_toml(path: Path) -> dict[str, Any]:
    if tomllib is None:
        raise RefreshError("Python 3.11+ with tomllib is required")
    try:
        return tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, ValueError) as exc:
        raise RefreshError(f"could not parse {path}: {exc}") from exc


def root_model_line_indexes(lines: Sequence[str]) -> list[int]:
    indexes: list[int] = []
    in_table = False
    for index, line in enumerate(lines):
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if stripped.startswith("["):
            in_table = True
            continue
        if not in_table and re.match(r"^\s*model\s*=", line):
            indexes.append(index)
    return indexes


def split_comment(line: str) -> str:
    in_single = False
    in_double = False
    escaped = False
    for index, char in enumerate(line):
        if escaped:
            escaped = False
            continue
        if char == "\\" and in_double:
            escaped = True
            continue
        if char == "'" and not in_double:
            in_single = not in_single
        elif char == '"' and not in_single:
            in_double = not in_double
        elif char == "#" and not in_single and not in_double:
            return line[index:]
    return ""


def replace_root_model(path: Path, target: str) -> bool:
    validate_target(target)
    parsed = load_toml(path)
    lines = path.read_text(encoding="utf-8").splitlines(keepends=True)
    indexes = root_model_line_indexes(lines)
    if len(indexes) > 1:
        raise RefreshError("ambiguous multiple root-table model entries; no changes made")
    existing = parsed.get("model")
    if existing is not None and not isinstance(existing, str):
        raise RefreshError("root-table model is not a string; no changes made")
    newline = "\r\n" if any(line.endswith("\r\n") for line in lines) else "\n"
    replacement = f'model = {json.dumps(target)}'
    if indexes:
        index = indexes[0]
        suffix = split_comment(lines[index])
        indentation = re.match(r"^\s*", lines[index]).group(0)
        suffix = suffix.rstrip("\r\n")
        lines[index] = indentation + replacement + (f" {suffix}" if suffix else "") + newline
    else:
        if existing is not None:
            raise RefreshError("root-table model is not represented by one editable line; no changes made")
        insert_at = next((i for i, line in enumerate(lines) if line.lstrip().startswith("[")), len(lines))
        lines.insert(insert_at, replacement + newline)
    atomic_write(path, "".join(lines))
    return existing != target


def atomic_write(path: Path, content: str) -> None:
    try:
        mode = stat.S_IMODE(path.stat().st_mode) if path.exists() else 0o600
        fd, temporary = tempfile.mkstemp(prefix=f".{path.name}.", dir=str(path.parent), text=True)
        try:
            with os.fdopen(fd, "w", encoding="utf-8", newline="") as handle:
                handle.write(content)
                handle.flush()
                os.fsync(handle.fileno())
            os.chmod(temporary, mode)
            os.replace(temporary, path)
        finally:
            try:
                os.unlink(temporary)
            except FileNotFoundError:
                pass
    except OSError as exc:
        raise RefreshError(f"could not atomically write {path}: {exc}") from exc


def metadata_contains(path: Path, target: str) -> bool:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return False
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise RefreshError(f"could not read model metadata {path}: {exc}") from exc

    def walk(value: Any) -> bool:
        if isinstance(value, str):
            return value == target
        if isinstance(value, Mapping):
            return any(walk(key) or walk(item) for key, item in value.items())
        if isinstance(value, Iterable) and not isinstance(value, (bytes, bytearray)):
            return any(walk(item) for item in value)
        return False

    return walk(payload)


def backup_files(state: RunState) -> Path:
    backup_dir = state.codex_home / "backups" / BACKUP_DIR_NAME / now_timestamp()
    try:
        backup_dir.mkdir(parents=True, exist_ok=False)
    except OSError as exc:
        raise RefreshError(f"could not create backup directory {backup_dir}: {exc}") from exc
    manifest: dict[str, Any] = {"created_at": time.time(), "files": {}}
    for path in (state.config_path, state.cache_path):
        if path.exists():
            destination = backup_dir / path.name
            try:
                shutil.copy2(path, destination)
            except OSError as exc:
                raise RefreshError(f"could not back up {path}: {exc}") from exc
            manifest["files"][path.name] = {"source": str(path), "backup": str(destination)}
            state.backups.append(str(destination))
    (backup_dir / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    state.backups.append(str(backup_dir / "manifest.json"))
    return backup_dir


def restore_backup(backup_dir: Path, state: RunState) -> None:
    for path in (state.config_path, state.cache_path):
        source = backup_dir / path.name
        if source.exists():
            try:
                shutil.copy2(source, path)
            except OSError as exc:
                state.evidence.append(f"rollback could not restore {path}: {exc}")


def wait_for_exit(pid: int, seconds: float) -> bool:
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if not Path("/proc").joinpath(str(pid)).exists():
            return True
        time.sleep(0.1)
    return not Path("/proc").joinpath(str(pid)).exists()


def wait_for_matching_process(binary: Path, seconds: float) -> list[ProcessInfo]:
    deadline = time.monotonic() + seconds
    matches = discover_processes(binary)
    while time.monotonic() < deadline and not matches:
        time.sleep(0.1)
        matches = discover_processes(binary)
    return matches


def signal_unmanaged(process: ProcessInfo, *, wait_seconds: float, approve_kill: bool, binary: Path) -> None:
    ensure_not_hosting_session(process)
    current = read_process(process.pid)
    if not current or current.argv != process.argv or not process_uses_binary(current, binary) or current.uid != current_uid():
        raise RefreshError("app-server identity changed before TERM; aborting safely")
    try:
        os.kill(process.pid, signal.SIGTERM)
    except OSError as exc:
        raise RefreshError(f"could not send TERM to app-server: {exc}") from exc
    if wait_for_exit(process.pid, wait_seconds):
        return
    if not approve_kill:
        raise RefreshError("app-server did not exit after TERM; explicit --approve-kill is required", code=2, status="approval_required")
    current = read_process(process.pid)
    if not current or current.argv != process.argv or not process_uses_binary(current, binary) or current.uid != current_uid():
        raise RefreshError("app-server identity changed before KILL; aborting safely")
    try:
        os.kill(process.pid, signal.SIGKILL)
    except OSError as exc:
        raise RefreshError(f"could not send KILL to app-server: {exc}") from exc
    if not wait_for_exit(process.pid, wait_seconds):
        raise RefreshError("app-server remained alive after KILL")


def restart_managed(unit: str) -> None:
    try:
        result = subprocess.run(
            ["systemctl", "--user", "restart", unit],
            check=False,
            capture_output=True,
            text=True,
            timeout=20,
            env=safe_subprocess_env(),
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise RefreshError(f"managed app-server restart failed: {exc}") from exc
    if result.returncode != 0:
        raise RefreshError("managed app-server restart failed")


def start_unmanaged(process: ProcessInfo) -> None:
    if not process.cwd:
        raise RefreshError("unmanaged app-server working directory is unavailable; cannot restart safely")
    try:
        subprocess.Popen(
            process.argv,
            cwd=str(process.cwd),
            env=process.env,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
            close_fds=True,
        )
    except OSError as exc:
        raise RefreshError(f"could not restart unmanaged app-server: {exc}") from exc


def stop_and_start(state: RunState, binary: Path, *, wait_seconds: float, approve_kill: bool) -> None:
    process = state.process
    if not process:
        raise RefreshError("no safe app-server restart target found")
    if state.managed_unit:
        restart_managed(state.managed_unit)
        state.actions_taken.append(f"restarted managed app-server unit {state.managed_unit}")
    else:
        signal_unmanaged(process, wait_seconds=wait_seconds, approve_kill=approve_kill, binary=binary)
        start_unmanaged(process)
        state.actions_taken.append("gracefully restarted unmanaged app-server")
    matches = wait_for_matching_process(binary, wait_seconds)
    if len(matches) > 1:
        raise RefreshError("multiple app-server processes appeared after restart; aborting safely")
    if not matches:
        raise RefreshError("app-server did not become healthy after restart")
    state.process = matches[0]
    state.managed_unit = systemd_unit_for_pid(matches[0].pid)
    state.process.unit = state.managed_unit


def refresh_process_state(state: RunState, binary: Path) -> None:
    matches = discover_processes(binary)
    if len(matches) > 1:
        raise RefreshError("multiple matching app-server processes found; aborting safely")
    if not matches:
        state.process = None
        state.managed_unit = None
        return
    state.process = matches[0]
    state.managed_unit = systemd_unit_for_pid(matches[0].pid)
    state.process.unit = state.managed_unit


def acquire_apply_lock(codex_home: Path) -> Any:
    lock_path = codex_home / ".codex-refresh-default-model.lock"
    try:
        handle = lock_path.open("a+")
        fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        return handle
    except (OSError, IOError) as exc:
        if "handle" in locals():
            handle.close()
        if getattr(exc, "errno", None) in (errno.EACCES, errno.EAGAIN):
            raise RefreshError("another apply run holds the Codex home lock") from exc
        raise RefreshError(f"could not acquire apply lock: {exc}") from exc


def platform_supported() -> bool:
    return sys.platform.startswith("linux") or (
        os.environ.get("CODEX_REFRESH_ALLOW_NON_LINUX_TEST") == "1"
        and os.environ.get("CODEX_REFRESH_FIXTURE") == "1"
    )


def initialize_state(codex_home: Path) -> RunState:
    return RunState(codex_home=codex_home, config_path=codex_home / "config.toml", cache_path=codex_home / CACHE_NAME)


def run_check(state: RunState, target: str, *, binary: Path | None = None) -> None:
    validate_target(target)
    state.target = target
    if not state.config_path.exists():
        raise RefreshError(f"missing config file: {state.config_path}")
    parsed = load_toml(state.config_path)
    model = parsed.get("model")
    if model is not None and not isinstance(model, str):
        raise RefreshError("root-table model is not a string")
    state.config_model = model
    state.metadata_contains_target = metadata_contains(state.cache_path, target)
    if state.metadata_contains_target:
        state.evidence.append("target is present in local model metadata")
    else:
        state.evidence.append("target is absent from local model metadata")
    selected_binary = binary or discover_codex_binary(state.codex_home)
    refresh_process_state(state, selected_binary)
    state.versions = discover_versions(selected_binary, state.process)
    if state.process:
        state.evidence.append("exactly one app-server process matched executable, argv, and UID")
    else:
        state.evidence.append("no matching app-server process was found")


def apply_run(state: RunState, target: str, *, wait_seconds: float, approve_kill: bool) -> None:
    validate_target(target)
    state.target = target
    if not state.config_path.exists():
        raise RefreshError(f"missing config file: {state.config_path}")
    binary = discover_codex_binary(state.codex_home)
    run_check(state, target, binary=binary)
    if not state.process:
        raise RefreshError("cannot apply without one safe app-server restart target")
    backup_dir = backup_files(state)
    try:
        if not state.metadata_contains_target:
            stop_and_start(state, binary, wait_seconds=wait_seconds, approve_kill=approve_kill)
            refresh_process_state(state, binary)
            state.metadata_contains_target = metadata_contains(state.cache_path, target)
            if not state.metadata_contains_target and state.cache_path.exists():
                moved_cache = backup_dir / f"{CACHE_NAME}.stale"
                os.replace(state.cache_path, moved_cache)
                state.actions_taken.append("moved still-stale model cache aside")
                stop_and_start(state, binary, wait_seconds=wait_seconds, approve_kill=approve_kill)
                refresh_process_state(state, binary)
                state.metadata_contains_target = metadata_contains(state.cache_path, target)
            if not state.metadata_contains_target:
                raise RefreshError("target is unavailable in refreshed local metadata; config unchanged")
        changed = replace_root_model(state.config_path, target)
        if changed:
            state.actions_taken.append("updated root-table config model atomically")
        stop_and_start(state, binary, wait_seconds=wait_seconds, approve_kill=approve_kill)
        refresh_process_state(state, binary)
        if not state.process:
            raise RefreshError("app-server did not return after restart")
        state.metadata_contains_target = metadata_contains(state.cache_path, target)
        if not state.metadata_contains_target:
            raise RefreshError("target disappeared from local model metadata after config restart")
        state.config_model = load_toml(state.config_path).get("model")
        if state.config_model != target:
            raise RefreshError("post-restart config verification failed")
    except RefreshError as exc:
        restore_backup(backup_dir, state)
        if exc.code == 2:
            state.evidence.append("approval is required before any further process signal")
            raise
        try:
            stop_and_start(state, binary, wait_seconds=wait_seconds, approve_kill=False)
        except RefreshError as rollback_error:
            state.evidence.append(f"rollback restart failed: {rollback_error}")
        raise


def parse_args(argv: Sequence[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true", help="read-only diagnostics")
    mode.add_argument("--apply", action="store_true", help="apply a guarded repair")
    parser.add_argument("--codex-home", help="Codex home; defaults to CODEX_HOME or HOME/.codex")
    parser.add_argument("--target", help="already-resolved model slug")
    parser.add_argument("--json", action="store_true", help="emit machine-readable status")
    parser.add_argument("--wait-seconds", type=float, default=10.0, help="graceful termination wait bound")
    parser.add_argument("--approve-kill", action="store_true", help="explicitly authorize KILL after TERM timeout")
    return parser.parse_args(argv)


def emit(state: RunState, message: str | None = None, *, as_json: bool = False) -> None:
    if as_json:
        print(json.dumps(state.as_json(), sort_keys=True))
    else:
        if message:
            print(message, file=sys.stderr)
        print(f"target: {state.target or 'unresolved'}")
        print(f"resolution: {state.resolution_status}")
        print(f"config: {state.config_path}")
        print(f"configured model: {state.config_model or 'unset'}")
        print(f"metadata target present: {'yes' if state.metadata_contains_target else 'no'}")
        for item in state.actions_taken:
            print(f"action: {item}")
        for item in state.evidence:
            print(f"evidence: {item}")


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(argv or sys.argv[1:])
    state: RunState | None = None
    try:
        home = resolve_codex_home(args.codex_home)
        state = initialize_state(home)
        if not platform_supported():
            state.resolution_status = "platform_unsupported"
            emit(state, "Linux is required for Codex process repair", as_json=args.json)
            return 4
        if args.wait_seconds < 0:
            raise RefreshError("--wait-seconds must not be negative")
        if args.target:
            target = validate_target(args.target)
            state.fetch_timestamp = None
            state.resolution_status = "resolved_from_argument"
        else:
            target, state.fetch_timestamp = resolve_target()
            state.resolution_status = "resolved"
        state.target = target
        if args.check:
            run_check(state, target)
        else:
            lock = acquire_apply_lock(home)
            try:
                apply_run(state, target, wait_seconds=args.wait_seconds, approve_kill=args.approve_kill)
            finally:
                fcntl.flock(lock.fileno(), fcntl.LOCK_UN)
                lock.close()
        emit(state, as_json=args.json)
        return 0
    except RefreshError as exc:
        if state is None:
            try:
                state = initialize_state(resolve_codex_home(args.codex_home))
            except RefreshError:
                state = RunState(
                    codex_home=Path(args.codex_home or ".").expanduser().resolve(),
                    config_path=Path(args.codex_home or ".").expanduser().resolve() / "config.toml",
                    cache_path=Path(args.codex_home or ".").expanduser().resolve() / CACHE_NAME,
                )
        state.resolution_status = exc.status
        state.error = str(exc)
        if exc.code == 2:
            state.approval_required = True
        emit(state, str(exc), as_json=args.json)
        return exc.code
    except KeyboardInterrupt:
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
