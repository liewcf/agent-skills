# Installation and releases

## Shorten the path to first use

Identify what installation means for this repository. A template may need only a copy step. A plugin may require a supported host, and a library may already have a package manager. Use the project's existing distribution conventions.

Trace the documented path from a clean machine to a meaningful result. List prerequisites, prompts, account requirements, downloads, disk use, permissions, background services and likely failure points. Distinguish setup commands from first use. Explain trade-offs and propose the smallest change before editing installation code.

Aim for three or fewer honest commands where practical. Do not hide manual work in command chains, bypass verification, pipe remote code to a shell or require privileged changes for cosmetic simplicity. Keep advanced paths, pinned versions and troubleshooting available. Make repeat runs safe.

## Test the artifact users receive

1. Review setup commands, scripts and dependencies before executing. Run only authorized steps in an isolated disposable environment with a clean home, no inherited credentials, no live service data and only documented prerequisites. A temporary directory alone does not isolate execution. Avoid system installs and service changes. If a step exceeds scope or safe isolation is unavailable, stop that test and explain the untested path.
2. Before publishing, test the exact candidate in isolation including required new files. Identify the candidate commit or diff. Follow the displayed instructions literally. Record OS, architecture, versions, commands, first meaningful result and any extra steps. Run affected project tests. Fix drift between docs and behavior, then retest.
3. After an approved public push, use an anonymous fresh HTTPS clone in another clean environment. Confirm the fetched commit, install and run the example without local helpers or warm state. For an official release repeat at the published tag, verifying the resolved commit. For package users test the published package version as well when applicable. Never expose a private repo for testing.
4. Distinguish tested systems from inferred support. If a test fails, report the failing step, observed error without secrets and the next safe fix. Do not describe a local-only test as public verification.

## Prepare an official release

Check remote tags and releases, package manifests, compatibility policy, CI, changelog, licence, outstanding blockers and distribution workflows. Compare against the previous published revision. Inspect exactly what will ship for private data, copyrighted assets, generated files and accidental local configuration. Avoid automatic version bumps. Follow existing versioning practice and use semantic versioning when appropriate. A first public release alone does not establish API stability.

Show the proposed version, target commit, tag, release title, notes, asset list, badge diff and any automated deployment or registry effects. Include the outcome, a first action, highlights, breaking changes, limitations, attribution and approved banner where useful. Separate shipped features from private integrations. Keep unreleased plans out of the feature list.

After authorization check for competing tags, publish only the approved revision and assets, then verify tag resolution, public release, attachments and install path. Never move an existing tag silently. Check the badge's image and destination against stable versus prerelease status.
