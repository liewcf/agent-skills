# GitHub Repo Booster

An open-source [Codex skill](https://developers.openai.com/codex/skills/) for maintainers who want new visitors to understand a GitHub project, see it work and get their first result.

Start with a read-only audit. You get a ranked list of problems, the evidence behind each one, the smallest useful fix and a way to check it. For example, if a quickstart uses a command that only exists on the development branch, the audit can flag the mismatch before you announce a release.

## Install in Codex

Download and extract this repository or clone it, then open a terminal in the directory containing this README and `SKILL.md`.

For a user-level install on macOS or Linux, run the following in a POSIX shell.

```sh
skills="${HOME:?}/.agents/skills"
mkdir -p "$skills" &&
  mkdir "$skills/github-repo-booster" &&
  cp -R SKILL.md agents references LICENSE "$skills/github-repo-booster/"
```

The second `mkdir` stops the copy if the destination already exists. To update, inspect your existing installation and move it outside the skills directory as a backup before repeating the steps.

Open Codex in the project you want to review. Type `$` in the Codex CLI and look for **GitHub Repo Booster**. If it is missing, restart Codex and check that `~/.agents/skills/github-repo-booster/SKILL.md` exists directly inside the named folder.

## Try it

For a first run, enter this prompt in Codex.

> $github-repo-booster Audit this repository only. What would stop a first-time visitor from getting a working example? Rank the fixes and leave all files unchanged.

You can also ask for just one task.

> $github-repo-booster Suggest an About description and a topics diff for this repository. Do not apply changes.

> $github-repo-booster Draft an X post for the latest stable release. Verify the links and flag anything you cannot confirm. Do not post it.

To review a different project, supply its GitHub URL or use `$github-repo-booster owner/repo`. Replace `owner/repo` with the actual repository. A full review starts read-only and presents a plan before substantial changes.

## Access and limitations

- **Local review** works from readable project files. The skill contains Markdown instructions and Codex metadata. It needs no separate runtime or additional skills. Offline reviews identify remote facts that remain unverified.
- **Live checks** use available GitHub integrations, a browser or the GitHub CLI (`gh`). Private repositories and traffic data require appropriate access. Clones do not measure successful installs, and the skill cannot guarantee more stars.
- **Optional tasks** such as recording a demo, deploying a site or scheduling a Todoist reminder depend on available tools and permissions. Testing project code requires a safe, isolated environment.
- **Approval** is required for commits, pushes, releases, uploads, settings changes, deployments and social posts. Approving a draft does not authorize publishing it. Repository visibility changes need separate permission. GitHub topic names are public even for private repositories, and Pages sites can have a different audience from their source repositories.

The [skill instructions](SKILL.md) describe the full workflow. Installation and discovery were tested with Codex CLI on macOS. Other [Agent Skills](https://agentskills.io/specification) clients may use different installation paths and invocation syntax.

## License

[MIT](LICENSE)
