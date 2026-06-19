#!/usr/bin/env python3
"""Show Codex reset credit status without printing auth secrets."""

from __future__ import annotations

import argparse
import dataclasses
import datetime as dt
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo


ENDPOINT = "https://chatgpt.com/backend-api/wham/rate-limit-reset-credits"


class AuthError(Exception):
    """Raised when local Codex auth cannot be used."""


class ResetCreditError(Exception):
    """Raised when reset credit data cannot be fetched."""


@dataclasses.dataclass(frozen=True)
class CodexAuth:
    access_token: str
    account_id: str


def extract_auth(auth_json: dict[str, Any]) -> CodexAuth:
    access_token = _first_string(
        auth_json,
        (
            ("tokens", "access_token"),
            ("tokens", "accessToken"),
            ("access_token",),
            ("accessToken",),
        ),
    )
    account_id = _first_string(
        auth_json,
        (
            ("account", "id"),
            ("tokens", "account_id"),
            ("tokens", "accountId"),
            ("account_id",),
            ("accountId",),
            ("profile", "account_id"),
            ("profile", "accountId"),
        ),
    )

    if not access_token:
        raise AuthError("Could not find an access token in Codex auth.")
    if not account_id:
        raise AuthError("Could not find an account ID in Codex auth.")

    return CodexAuth(access_token=access_token, account_id=account_id)


def load_auth(path: Path) -> CodexAuth:
    try:
        with path.open("r", encoding="utf-8") as handle:
            auth_json = json.load(handle)
    except FileNotFoundError as exc:
        raise AuthError(f"Codex auth file not found: {path}") from exc
    except json.JSONDecodeError as exc:
        raise AuthError(f"Codex auth file is not valid JSON: {path}") from exc

    if not isinstance(auth_json, dict):
        raise AuthError("Codex auth file did not contain a JSON object.")

    return extract_auth(auth_json)


def fetch_reset_credits(auth: CodexAuth, timeout: float = 20.0) -> dict[str, Any]:
    request = urllib.request.Request(
        ENDPOINT,
        headers={
            "Authorization": f"Bearer {auth.access_token}",
            "OpenAI-Account": auth.account_id,
            "Content-Type": "application/json",
            "User-Agent": "codex-reset-credit/0.1",
        },
        method="GET",
    )

    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            body = response.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        raise ResetCreditError(f"Endpoint returned HTTP {exc.code}.") from exc
    except urllib.error.URLError as exc:
        reason = getattr(exc, "reason", exc)
        raise ResetCreditError(f"Could not reach reset credit endpoint: {reason}") from exc

    try:
        parsed = json.loads(body)
    except json.JSONDecodeError as exc:
        raise ResetCreditError("Endpoint response was not valid JSON.") from exc

    if not isinstance(parsed, dict):
        raise ResetCreditError("Endpoint response did not contain a JSON object.")
    return parsed


def format_reset_credits(
    data: dict[str, Any],
    *,
    now: dt.datetime | None = None,
    timezone_name: str | None = None,
) -> str:
    timezone = ZoneInfo(timezone_name) if timezone_name else _local_timezone()
    available = _find_first(
        data,
        ("available_reset_credits", "availableResetCredits", "available_count", "availableCount", "available"),
    )
    total_earned = _find_first(data, ("total_earned_count", "totalEarnedCount", "total_earned"))
    credits = _find_credits(data)

    lines = [
        f"Available reset credits: {_display_count(available)}",
        f"Total earned count: {_display_count(total_earned)}",
    ]

    if now is not None:
        now = _to_aware_utc(now)

    if not credits:
        lines.append("No reset credit expiries found.")
        return "\n".join(lines)

    for index, credit in enumerate(credits, start=1):
        expiry = _find_first(credit, ("expires_at", "expiresAt", "expiration_time", "expirationTime"))
        formatted = _format_expiry(expiry, timezone)
        lines.append(f"Credit {index} expires: {formatted}")

    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Show Codex reset credit status.")
    parser.add_argument(
        "--auth-file",
        default=os.path.expanduser("~/.codex/auth.json"),
        help="Path to Codex auth JSON. Default: ~/.codex/auth.json",
    )
    parser.add_argument(
        "--timezone",
        default=None,
        help="Timezone for expiry dates. Default: this machine's local timezone.",
    )
    args = parser.parse_args(argv)

    try:
        auth = load_auth(Path(args.auth_file))
        data = fetch_reset_credits(auth)
        print(format_reset_credits(data, timezone_name=args.timezone))
    except (AuthError, ResetCreditError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    return 0


def _first_string(data: dict[str, Any], paths: tuple[tuple[str, ...], ...]) -> str | None:
    for path in paths:
        value: Any = data
        for key in path:
            if not isinstance(value, dict) or key not in value:
                value = None
                break
            value = value[key]
        if isinstance(value, str) and value:
            return value
    return None


def _find_first(data: dict[str, Any], names: tuple[str, ...]) -> Any:
    for name in names:
        if name in data:
            return data[name]
    return None


def _find_credits(data: dict[str, Any]) -> list[dict[str, Any]]:
    for name in ("reset_credits", "resetCredits", "credits", "items"):
        value = data.get(name)
        if isinstance(value, list):
            return [item for item in value if isinstance(item, dict)]
    return []


def _display_count(value: Any) -> str:
    if isinstance(value, bool) or value is None:
        return "unknown"
    if isinstance(value, int):
        return str(value)
    if isinstance(value, str) and value.strip():
        return value.strip()
    return "unknown"


def _format_expiry(value: Any, timezone: dt.tzinfo) -> str:
    parsed = _parse_expiry(value)
    if parsed is None:
        return "unknown"
    local = parsed.astimezone(timezone)
    return f"{local.day} {local.strftime('%B %Y')}, {_format_time(local)}"


def _local_timezone() -> dt.tzinfo:
    return dt.datetime.now().astimezone().tzinfo or dt.timezone.utc


def _parse_expiry(value: Any) -> dt.datetime | None:
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, (int, float)):
        timestamp = value / 1000 if value > 10_000_000_000 else value
        return dt.datetime.fromtimestamp(timestamp, tz=dt.timezone.utc)
    if isinstance(value, str) and value.strip():
        text = value.strip()
        if text.endswith("Z"):
            text = f"{text[:-1]}+00:00"
        try:
            parsed = dt.datetime.fromisoformat(text)
        except ValueError:
            return None
        return _to_aware_utc(parsed)
    return None


def _to_aware_utc(value: dt.datetime) -> dt.datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=dt.timezone.utc)
    return value.astimezone(dt.timezone.utc)


def _format_time(value: dt.datetime) -> str:
    hour = value.hour % 12 or 12
    minute = value.strftime("%M")
    suffix = "AM" if value.hour < 12 else "PM"
    return f"{hour}:{minute} {suffix}"


if __name__ == "__main__":
    raise SystemExit(main())
