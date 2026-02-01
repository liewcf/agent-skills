# Bird Skill

This skill documents the `bird` CLI for reading X/Twitter content from the command line. It focuses on practical workflows and safe usage.

## Contents

- `SKILL.md`: main instructions and examples
- `references/commands.md`: full command reference

## Install

```bash
npm install -g @steipete/bird
# or
pnpm add -g @steipete/bird
# or
bun add -g @steipete/bird
# one-shot (no install)
bunx @steipete/bird whoami
# or
brew install steipete/tap/bird
```

## Quick Start

```bash
bird whoami
bird check
bird read <tweet-url-or-id>
bird thread <tweet-url-or-id>
bird replies <tweet-url-or-id>
bird search "query" -n 10
bird user-tweets @username -n 20
bird mentions --user @username -n 10
bird bookmarks -n 20
bird news --ai-only -n 10
bird trending -n 10
```

## Authentication

Bird uses cookie-based authentication (no API keys required).
Use `--auth-token` / `--ct0` to pass cookies directly, or `--cookie-source` for browser cookies.

Browser cookie sources:
- Safari, Chrome, or Firefox (macOS)
- Chromium variants (Arc/Brave/etc): use `--chrome-profile-dir`
- Choose cookie order with `--cookie-source`
- `--cookie-source` is repeatable: `safari|chrome|firefox|all|none`
- Select a Firefox profile with `--firefox-profile`

## Configuration

Global config: `~/.config/bird/config.json5`  
Project config: `./.birdrc.json5`

Example:
```json5
{
  cookieSource: ["chrome"],
  chromeProfileDir: "/path/to/Arc/Profile",
  chromeProfile: "Default",
  firefoxProfile: "default-release",
  cookieTimeoutMs: 10000,
  timeoutMs: 20000,
  quoteDepth: 1
}
```

Environment variables:
- `BIRD_TIMEOUT_MS`
- `BIRD_COOKIE_TIMEOUT_MS`
- `BIRD_QUOTE_DEPTH`
- `BIRD_QUERY_IDS_CACHE`

## Troubleshooting

Query IDs stale (404 errors):
```bash
bird query-ids --fresh
```

Query IDs cache:
- Default: `~/.config/bird/query-ids-cache.json`
- Override: `BIRD_QUERY_IDS_CACHE=/path/to/file.json`

Cookie extraction fails:
- Confirm you're logged into X/Twitter in the browser
- Try a different `--cookie-source` order
- For Arc/Brave, pass `--chrome-profile-dir`

## Notes

- Uses undocumented X/Twitter GraphQL API and may break without notice.
- Use for reading only; tweeting can trigger blocks.
- Rate limits apply; use `--delay <ms>` to add delays between requests.
- Pagination (when supported): use `--all` or `--cursor` with `--max-pages`.
