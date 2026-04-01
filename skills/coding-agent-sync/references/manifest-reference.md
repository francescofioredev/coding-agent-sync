# `agents.yaml` Reference

`agents.yaml` is the only hand-edited project contract.

The CLI accepts a YAML subset implemented with Python stdlib:
- mappings
- lists
- quoted or plain scalars
- booleans, integers, and `null`
- block scalars with `|`

Keep the structure shallow and explicit. Avoid YAML features that require a full parser such as anchors, aliases, or flow-style collections.

## Top-level keys

### `version`
Schema version. Use `1` for this skill version.

### `project`
Repository metadata shared across adapters.

Expected fields:
- `name`
- `summary`
- `stack`
- `context`

### `read_first`
Files or directories every coding agent should inspect before making changes.

### `commands`
Canonical repo commands keyed by intent. Typical keys:
- `dev`
- `lint`
- `typecheck`
- `build`
- `verify`
- `test`

### `constraints`
Shared restrictions that should survive across agent ecosystems.

Expected nested lists:
- `non_goals`
- `forbidden_changes`
- `change_control`

### `workflow`
Shared execution rules.

Expected nested lists:
- `planning`
- `review`
- `branching`
- `merge_gates`

### `definition_of_done`
Flat list of outcome checks.

### `delegates`
Specialist helpers that can be rendered into agent-native delegate files where supported.

Delegate fields:
- `name`
- `summary`
- `instructions`
- `sources`

### `rules`
Behavioral instructions.

Nested keys:
- `global`
- `scoped`

Rule fields:
- `name`
- `targets`
- `instructions`
- `body`
- `sources`
- `globs` for scoped rules

`targets` should use adapter ids such as:
- `all`
- `codex`
- `claude`
- `gemini`
- `copilot`
- `cursor`
- `windsurf`
- `continue`
- `cline`
- `fallback`

### `adapters`
Per-adapter enablement and narrow file-layout overrides.

Supported adapter ids:
- `codex`
- `claude`
- `gemini`
- `copilot`
- `cursor`
- `windsurf`
- `continue`
- `cline`
- `zed`
- `antigravity`

## Editing guidance

- Keep shared intent in common sections.
- Use adapter overrides only for file layout, rule splitting, or adapter-specific notes.
- If importing an existing repo, review `agents.imported.yaml` before applying it as `agents.yaml`.
