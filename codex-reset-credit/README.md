# Codex Reset Credit

> [!IMPORTANT]
> This skill is retired. The new ChatGPT Codex app now displays usage limits and reset times directly, so this skill is no longer needed.

This repository is kept for reference only. Do not install this skill for new setups.

## Previous Usage

This skill checked your Codex reset credit status on demand from Codex.

This reads your local Codex auth file, calls the reset credit endpoint, and prints a safe summary.

## Use In Codex

Put this folder where Codex can discover local skills, for example:

```text
~/.codex/skills/codex-reset-credit
```

Then ask Codex:

```text
show my Codex reset credits
```

or:

```text
check reset credit expiry
```

Codex should use this skill, run the bundled checker, and report the safe summary.

## Run Manually

```bash
python3 scripts/check_reset_credits.py
```

Example output:

```text
Available reset credits: 2
Credit 1 expires: 13 July 2026, 1:39 AM
Credit 2 expires: 18 July 2026, 8:37 AM
```

## Timezone

Expiry times use this machine's local timezone by default.

You can override it:

```bash
python3 scripts/check_reset_credits.py --timezone Asia/Kuala_Lumpur
```

## Safety

The script does not print:

- access tokens
- account IDs
- credit IDs
- email addresses
- profile image URLs

It does not change Codex app files, auth files, or session files.
