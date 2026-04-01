# Adapter Matrix

## Native outputs in v1

### Codex
- Output: `AGENTS.md`
- Purpose: primary Codex project instructions and generic fallback

### Claude Code
- Outputs: `CLAUDE.md`, `.claude/agents/*.md`
- Purpose: root project instructions plus rendered delegate files

### Gemini CLI
- Output: `GEMINI.md`

### GitHub Copilot
- Output: `.github/copilot-instructions.md`

### Cursor
- Outputs: `.cursor/rules/*.mdc`

### Windsurf
- Outputs: `.windsurf/rules/*.md`

### Continue
- Outputs: `.continue/rules/*.md`

### Cline
- Outputs: `.clinerules/*.md`

## Compatibility coverage

### Zed
No dedicated native file is emitted in v1. Zed is expected to consume compatibility files such as `AGENTS.md`, `CLAUDE.md`, or `GEMINI.md` depending on the selected backend agent.

### Antigravity
No stable native project-file contract is emitted in v1. Repositories remain compatible through `AGENTS.md` fallback and the adapter registry remains open for future native support.

## Import behavior

- Root docs such as `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, and `.github/copilot-instructions.md` are imported as global rules with provenance.
- Rule directories are imported as scoped rules targeted to their original adapter.
- `.claude/agents/*.md` files are imported as delegates.
- Legacy or unsupported leftovers are reported by `doctor`.
