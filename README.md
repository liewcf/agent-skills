# Agent Skills

A collection of reusable, composable skills for extending agent capabilities. Each skill is a self-contained directory with documentation, examples, and reference material.

## What is this repo?

This repository contains **skills** — modular extensions that provide specialized knowledge, workflow patterns, tool integrations, and reference material for AI agents. Each skill is designed to be:

- **Self-contained**: All files for a skill live in its own directory
- **Documented**: Each skill has a `SKILL.md` with instructions and examples
- **Reusable**: Skills can be installed and used across different projects
- **Composable**: Multiple skills can be combined to solve complex tasks

## Available Skills

| Skill | Description | Link |
|-------|-------------|------|
| `bird` | X/Twitter CLI tool for reading tweets, threads, replies, searching, managing bookmarks, and fetching news/trending topics. Supports cookie-based authentication from Safari or Chrome. | [bird/](bird/) |

## Getting Started (Quick)

```bash
# Clone the repo
git clone https://github.com/liewcf/agent-skills.git

# Install the bird skill (example)
cp -r agent-skills/bird ~/.config/agents/skills/
```

Then load or run the `bird` skill in your agent.

## Installation

## Universal Install (Recommended)

**Fastest option:**
```bash
npx skills add https://github.com/liewcf/agent-skills.git
```

Use this if your agent supports the `skills` CLI.

### Install from this repository

**Install the entire repo (all skills):**
```bash
# Clone the repository
git clone https://github.com/liewcf/agent-skills.git

# Install skills to your agent's skill directory
cp -r agent-skills/* ~/.config/agents/skills/
```

**Install a specific skill:**
```bash
# Clone the repository
git clone https://github.com/liewcf/agent-skills.git

# Install only the specific skill you need
cp -r agent-skills/bird ~/.config/agents/skills/
```

### Install from local path (for development)

```bash
# Option 1: Copy directly from local repo
cp -r /path/to/agent-skills/bird ~/.config/agents/skills/

# Option 2: Create a symlink for development (changes reflect immediately)
ln -s /path/to/agent-skills/bird ~/.config/agents/skills/bird

# Option 3: Copy entire repo
cp -r /path/to/agent-skills/* ~/.config/agents/skills/
```

**Install path note:** If your agent uses a different skills directory, replace `~/.config/agents/skills/` with your configured path.

## Agent-Specific Skill Paths (Examples)

These tools use different default skill folders. Use the one that matches your agent:

| Agent / Tool | Example Skill Location |
|-------------|------------------------|
| Codex | Check OpenAI Codex docs for the skills path |
| VS Code (Copilot) | `.github/skills/` (recommended) or `.claude/skills/` (legacy) in your repo |
| Claude Code | `.claude/skills/` in your repo (Copilot can reuse it) |
| Google Antigravity | Check Antigravity docs for skill locations |

## Creating a New Skill

To create a new skill:

1. Create a new directory: `mkdir my-skill/`
2. Add a `SKILL.md` file with:
   - YAML frontmatter with `name` and `description`
   - Usage instructions
   - Examples
   - Reference links
3. (Optional) Add a `references/` folder for additional documentation
4. Update this README with your new skill

See [bird/SKILL.md](bird/SKILL.md) for an example structure.

## Structure

```
agent-skills/
├── README.md           # This file
├── bird/               # Individual skill directory
│   ├── SKILL.md        # Main skill documentation
│   ├── README.md       # Additional readme (optional)
│   └── references/     # Reference materials
│       └── commands.md
└── ...                 # More skills
```

## License

MIT
