# coding-agent-sync -- Claude Code Skill

One `agents.yaml` manifest, instruction files for every coding agent. Stop maintaining `CLAUDE.md`, `AGENTS.md`, `.cursor/rules`, `.windsurf/rules`, `.continue/rules`, and `.clinerules` by hand.

## What it does

- **Init**: Bootstrap `agents.yaml` for a new or existing repo, auto-detecting `package.json`/`Makefile` commands
- **Import**: Consolidate existing agent files (`AGENTS.md`, `CLAUDE.md`, `.cursor/rules/*`, etc.) into a draft manifest with conflict reporting
- **Sync**: Regenerate all adapter outputs from the manifest
- **Doctor**: Validate the manifest, detect drift, flag legacy leftovers -- CI-friendly (non-zero exit on issues)

## Supported agents

| Agent | Output |
|-------|--------|
| Codex (OpenAI) | `AGENTS.md` |
| Claude Code | `CLAUDE.md` + `.claude/agents/*.md` |
| Gemini CLI | `GEMINI.md` |
| GitHub Copilot | `.github/copilot-instructions.md` |
| Cursor | `.cursor/rules/*.mdc` |
| Windsurf | `.windsurf/rules/*.md` |
| Continue | `.continue/rules/*.md` |
| Cline | `.clinerules/*.md` |
| Zed | compat via `AGENTS.md` |
| Antigravity | compat via `AGENTS.md` |

## Installation

### Via npx (agent-agnostic)

```bash
npx skills add francescofioredev/coding-agent-sync
```

### Via Claude Code plugin

```bash
claude plugin install francescofioredev/coding-agent-sync
```

### Manual

Download `coding-agent-sync.skill` from the [latest release](https://github.com/francescofioredev/coding-agent-sync/releases) or clone:

```bash
git clone https://github.com/francescofioredev/coding-agent-sync.git
cp -r coding-agent-sync/skills/coding-agent-sync ~/.claude/skills/
```

## Usage

Ask your coding agent naturally:

```
"Set up agents.yaml for this repository and generate all agent instruction files."
"Import the existing CLAUDE.md and .cursor/rules into a single agents.yaml manifest."
"Sync the agent files after I updated agents.yaml."
"Run doctor to check if anything is out of sync."
```

Or use the CLI directly:

```bash
python3 scripts/project_agent_interop.py init /path/to/repo
python3 scripts/project_agent_interop.py import /path/to/repo
python3 scripts/project_agent_interop.py sync /path/to/repo
python3 scripts/project_agent_interop.py doctor /path/to/repo
```

## Prerequisites

- Python 3.8+ (stdlib only, no dependencies)

## License

MIT
