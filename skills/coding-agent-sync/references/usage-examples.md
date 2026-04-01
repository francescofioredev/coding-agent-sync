# Usage Examples

Use this reference when the user asks how to apply the skill in a real repository.

## 1. New repository, no coding-agent config yet

### User request

```text
Use $coding-agent-sync to set up this new repository so any coding agent can work from a single agents.yaml source of truth.
```

### Recommended execution

```bash
python3 scripts/project_agent_interop.py init /path/to/repo
python3 scripts/project_agent_interop.py sync /path/to/repo
python3 scripts/project_agent_interop.py doctor /path/to/repo
```

### What to tell the user

- `agents.yaml` is now the only hand-edited project contract.
- The generated files are compatibility outputs for agent-specific ecosystems.
- Future changes should go through `agents.yaml`, then `sync`, then `doctor`.

## 2. Existing repository, no coding-agent config yet

### User request

```text
Use $coding-agent-sync to add a single-source coding-agent setup to this existing project without inventing a second config layer.
```

### Recommended execution

```bash
python3 scripts/project_agent_interop.py doctor /path/to/repo
python3 scripts/project_agent_interop.py init /path/to/repo
python3 scripts/project_agent_interop.py sync /path/to/repo
python3 scripts/project_agent_interop.py doctor /path/to/repo
```

### What to review manually

- `project.summary`
- `project.stack`
- `project.context`
- `read_first`
- `commands`
- repo-specific `constraints` and `workflow`

## 3. Existing repository with current agent files to consolidate

Typical inputs:
- `AGENTS.md`
- `CLAUDE.md`
- `GEMINI.md`
- `.github/copilot-instructions.md`
- `.cursor/rules/*`
- `.windsurf/rules/*`
- `.continue/rules/*`
- `.clinerules/*`
- `.claude/agents/*`

### User request

```text
Use $coding-agent-sync to import the current coding-agent files into a draft agents.yaml, preserve provenance, and report conflicts before changing the live setup.
```

### Recommended execution

```bash
python3 scripts/project_agent_interop.py doctor /path/to/repo
python3 scripts/project_agent_interop.py import /path/to/repo
```

### Expected outputs

- `agents.imported.yaml`
- `agents.import-report.md`

### Then

```bash
cp /path/to/repo/agents.imported.yaml /path/to/repo/agents.yaml
python3 scripts/project_agent_interop.py sync /path/to/repo
python3 scripts/project_agent_interop.py doctor /path/to/repo
```

## 4. Existing repository with agent files, immediate consolidation

Use this only when the user explicitly wants automation to apply the import result without a separate approval step.

### User request

```text
Use $coding-agent-sync to consolidate the current agent instructions into agents.yaml and apply the imported draft immediately.
```

### Recommended execution

```bash
python3 scripts/project_agent_interop.py import /path/to/repo --apply
python3 scripts/project_agent_interop.py doctor /path/to/repo
```

## 5. Day-2 update after the skill is already installed

### User request

```text
Use $coding-agent-sync to update the repository instructions for all supported coding agents after I changed project workflow and merge gates.
```

### Recommended execution

```bash
# edit /path/to/repo/agents.yaml
python3 scripts/project_agent_interop.py sync /path/to/repo
python3 scripts/project_agent_interop.py doctor /path/to/repo
```

## Operator guidance

- Prefer `init` when there is no useful agent-specific config to preserve.
- Prefer `import` when there is real existing instruction content worth consolidating.
- Prefer `import --apply` only when the user explicitly accepts immediate promotion of the imported draft.
- If `doctor` reports unsupported or legacy leftovers, keep them visible in the report instead of silently deleting them.
