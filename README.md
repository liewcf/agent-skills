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

## Installation

### Install from this repository

**Install the entire repo (all skills):**
```bash
# Clone the repository
git clone https://github.com/username/agent-skills.git

# Install skills to your agent's skill directory
cp -r agent-skills/* ~/.config/agents/skills/
```

**Install a specific skill:**
```bash
# Clone the repository
git clone https://github.com/username/agent-skills.git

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
