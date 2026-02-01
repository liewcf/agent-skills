# Bird CLI Command Reference

Complete reference for the `bird` CLI tool for X/Twitter.

## Authentication

Bird uses cookie-based authentication from your browser (no API keys needed).
Use `--auth-token` / `--ct0` to pass cookies directly, or `--cookie-source` for browser cookies.

Browser cookie sources:
- Safari, Chrome, or Firefox (macOS)
- Chromium variants (Arc/Brave/etc): use `--chrome-profile-dir`

Cookie source order (repeatable):
```bash
--cookie-source safari|chrome|firefox|all|none
```

## Account & Auth

```bash
# Check which credentials are available
bird check

# Show the logged-in account
bird whoami

# Refresh GraphQL query IDs cache (no rebuild)
bird query-ids --fresh
```

## Config File

Global: `~/.config/bird/config.json5`  
Project: `./.birdrc.json5`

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

## Reading Tweets

```bash
# Read a single tweet (URL or ID)
bird read https://x.com/user/status/1234567890123456789
bird read 1234567890123456789
bird 1234567890123456789                    # shorthand

# Get tweet with JSON output
bird read 1234567890123456789 --json

# Read a thread (tweet + replies)
bird thread https://x.com/user/status/1234567890123456789
bird thread 1234567890123456789 --json

# Get replies to a tweet
bird replies 1234567890123456789
bird replies 1234567890123456789 --max-pages 3 --json
```

## Posting (Use with caution)

```bash
# Post a tweet
bird tweet "hello world"

# Reply to a tweet
bird reply 1234567890123456789 "nice thread!"
```

## Media Uploads

```bash
# Attach media (repeatable; up to 4 images/GIFs or 1 video)
bird tweet "hi" --media img.png --alt "description"
bird tweet "pics" --media a.jpg --media b.jpg
```

## User Timelines

```bash
# Get tweets from a user
bird user-tweets @steipete -n 20
bird user-tweets @steipete -n 50 --json
bird user-tweets 12345678 -n 20            # by user ID
```

## Search

```bash
# Search for tweets
bird search "from:steipete" -n 5
bird search "hello world" --all --json
bird search "query" --all --max-pages 3 --json
```

Search operators:
- `from:username` - tweets from a specific user
- `to:username` - tweets replying to a user
- `@username` - tweets mentioning a user
- `since:2024-01-01` - tweets since date
- `until:2024-12-31` - tweets until date
- `filter:media` - tweets with media
- `filter:links` - tweets with links

Note: `--max-pages` requires `--all` or `--cursor` for `search`.

## Mentions

```bash
# Get mentions of the authenticated user
bird mentions -n 5

# Get mentions of another user
bird mentions --user @steipete -n 5
```

## Bookmarks

```bash
# List bookmarks
bird bookmarks -n 5
bird bookmarks --all --json
bird bookmarks --all --max-pages 2 --json

# List bookmarks from a specific folder
bird bookmarks --folder-id 123456789123456789 -n 5

# Include parent tweet context and expand features
bird bookmarks --include-parent --json
bird bookmarks --expand-highlighted
bird bookmarks --expand-article
bird bookmarks --expand-image

# Remove bookmarks
bird unbookmark 1234567890123456789
bird unbookmark https://x.com/user/status/1234567890123456789
```

## Likes

```bash
# Get liked tweets
bird likes -n 5
bird likes --all --json
```

## Home Timeline

```bash
# Get home timeline (For You)
bird home -n 20
bird home -n 20 --json

# Get Following feed
bird home --following -n 20
```

## News & Trending

```bash
# Get news from all tabs
bird news -n 10

# AI-curated news only
bird news --ai-only -n 20

# Specific tabs
bird news --sports -n 15
bird news --entertainment --ai-only -n 5
bird news --news-only -n 10

# Include related tweets
bird news --with-tweets --tweets-per-item 3 -n 10

# JSON output
bird news --json -n 5
bird news --json-full --ai-only -n 10

# Trending topics
bird trending -n 10
```

Tab filters (can be combined): `--for-you`, `--news-only`, `--sports`, `--entertainment`, `--trending-only`.

## Lists

```bash
# List your lists
bird lists -n 20
bird lists --member-of -n 20

# Get tweets from a list
bird list-timeline 1234567890 -n 20
bird list-timeline https://x.com/i/lists/1234567890 --all --json
```

## Following/Followers

```bash
# Who you follow
bird following -n 20
bird following --user 12345678 -n 10

# Your followers
bird followers -n 20
bird followers --user 12345678 -n 10
```

## User Info

```bash
# Get account origin info
bird about @steipete
bird about @steipete --json
```

## JSON Output Processing

Bird outputs JSON that can be processed with `jq`:

```bash
# Extract tweet text
bird read 1234567890123456789 --json | jq -r '.text'

# Get tweet URL
bird read 1234567890123456789 --json | jq -r '.url'

# Extract user info
bird user-tweets @steipete -n 5 --json | jq '.[] | {user: .user.name, handle: .user.screen_name}'

# Get media URLs
bird read 1234567890123456789 --json | jq -r '.media[]?.url'

# Extract timestamps
bird search "query" -n 10 --json | jq '.[] | {text: .text, created_at: .created_at}'
```

## Common Patterns

### Save tweets to file
```bash
bird user-tweets @steipete -n 50 --json > tweets.json
```

### Filter by date
```bash
bird search "from:steipete" --json | jq '[.[] | select(.created_at | contains("2024-01"))]'
```

### Count tweets
```bash
bird user-tweets @steipete --all --json | jq 'length'
```

## Important Notes

- Uses undocumented X/Twitter GraphQL API - may break without notice
- Cookie auth required - must be logged in on Safari/Chrome/Firefox (macOS)
- Rate limits apply - use `--delay` to add delays between requests
## Pagination Notes

Commands that support pagination with `--max-pages` require `--all` or `--cursor`:
- `search`
- `likes`
- `bookmarks`
- `following`
- `followers`

`list-timeline` treats `--max-pages` as `--all`.

## Global Options (Selected)

```bash
--json          # machine-readable output
--json-full     # include raw API response (tweet/thread/replies)
--plain         # stable output (no emoji, no color)
--no-emoji
--no-color      # or set NO_COLOR=1
--quote-depth n # quoted tweet depth in JSON (default: 1)
--timeout <ms>  # request timeout
--cookie-timeout <ms>
--cookie-source <source>
--auth-token <token>
--ct0 <token>
--chrome-profile-dir <path>
--chrome-profile <name>
--firefox-profile <name>
--media <path>  # repeatable; up to 4 images/GIFs or 1 video
--alt "text"    # alt text for media
```
