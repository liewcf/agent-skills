# Verification and handoff

Use this as a working checklist. Report relevant outcomes only. Keep handoff notes in the conversation unless the user asks for a file.

## Read public and owner views separately

Prefer available connected tools. If fields are missing, these are read-only GitHub CLI examples after setting the shell variable `repo` to a validated `owner/name` identifier. Use the correct GitHub host and existing authorized account. Do not request broader permissions just for analytics.

```sh
gh api "repos/${repo:?Set repo first}" --jq '{full_name,visibility,default_branch,description,homepage,topics,stargazers_count}'
gh api "repos/$repo/releases" --jq '.[] | {tag_name,draft,prerelease,published_at}'
gh api "repos/$repo/tags" --jq '.[].name'
gh api "repos/$repo/traffic/views"
gh api "repos/$repo/traffic/clones"
gh api "repos/$repo/traffic/popular/referrers"
```

Paginate where completeness matters. Cross-check errors against visibility and permissions. Report missing or inaccessible metrics as unknown. Record zero only when the source establishes it.

GitHub's views and clones endpoints cover the last 14 days. Referrers are limited to the top ten over that period. Flag overlapping windows and prefer non-overlapping periods for before-and-after comparisons.

Record timestamp, revision, source and observation window. Separate current stars from interval counts, totals from unique visitors or cloners, and referrals from conversions. Keep owner-only data out of public copy. Compare equivalent windows with similar release timing where possible. Clones can include automation and verification runs. Never equate clones with installs or attribute changes to a README without supporting evidence.

## Check each changed surface

| Surface | Independent evidence |
| --- | --- |
| Git and README | Expected remote commit and rendered default branch. Follow badges, anchors, image links and calls to action. |
| Listing | Public description, topics, homepage, social card image and actual target content. |
| Demo | Intended viewers can complete the interaction on desktop and mobile. Restricted demos deny anonymous access. |
| Video | Both poster and text links reach playable media. Watch the served asset. |
| Install and release | Published commit, tag, downloads and first-use result from a fresh installation of the distributed artifact. |
| Announcement or task | Read back the requested destination and confirm exact content and any scheduling details. |

An HTTP success code alone cannot confirm content. Check redirects, login walls, placeholder pages and stale assets. If a deployment is pending, inspect its status and retry the read within a bounded interval. Report unresolved checks without repeating a write.

## Resume template

- **Target** — repository, branch, revision and intended scope
- **Verified** — what works, where, when and with what evidence
- **Ready for review** — local paths, exact proposed changes and preview links
- **Pending or skipped** — limits, rationale and any failed check
- **Next decision** — specific action, destination, side effects and remaining authorization

On return, recheck the changed surfaces against this handoff. Keep previous approvals for unchanged scope and content. If a published artifact is already correct, move on.
