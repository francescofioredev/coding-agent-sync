#!/usr/bin/env python3
"""Manifest defaults, validation, and sync helpers."""

from __future__ import annotations

import json
from pathlib import Path

from interop_common import GENERATED_MARKER, slugify
from interop_renderers import render_all_outputs
from interop_yaml import YamlError, dump_yaml, load_yaml


CANONICAL_COMMANDS = ("dev", "lint", "typecheck", "build", "verify", "test")

ADAPTER_DEFAULTS = {
    "codex": {"enabled": True, "path": "AGENTS.md"},
    "claude": {"enabled": True, "path": "CLAUDE.md", "delegates_dir": ".claude/agents"},
    "gemini": {"enabled": True, "path": "GEMINI.md"},
    "copilot": {"enabled": True, "path": ".github/copilot-instructions.md"},
    "cursor": {"enabled": True, "rules_dir": ".cursor/rules"},
    "windsurf": {"enabled": True, "rules_dir": ".windsurf/rules"},
    "continue": {"enabled": True, "rules_dir": ".continue/rules"},
    "cline": {"enabled": True, "rules_dir": ".clinerules"},
    "zed": {"enabled": True, "mode": "compat"},
    "antigravity": {"enabled": True, "mode": "fallback"},
}

KNOWN_GENERATED_ROOTS = {
    "AGENTS.md",
    "CLAUDE.md",
    "GEMINI.md",
    ".github/copilot-instructions.md",
}

LEGACY_OR_UNSUPPORTED_PATHS = (
    ".cursorrules",
    ".agent",
    ".aider.conf",
    ".aider.conf.yml",
)


def detect_commands(repo_root: Path) -> dict:
    commands = {name: "" for name in CANONICAL_COMMANDS}
    package_json = repo_root / "package.json"
    if package_json.exists():
        try:
            payload = json.loads(package_json.read_text())
            scripts = payload.get("scripts", {})
            for command in CANONICAL_COMMANDS:
                if command in scripts:
                    commands[command] = f"npm run {command}"
            if "dev" in scripts:
                commands["dev"] = commands["dev"] or "npm run dev"
        except json.JSONDecodeError:
            pass
    makefile = repo_root / "Makefile"
    if makefile.exists():
        content = makefile.read_text()
        for command in CANONICAL_COMMANDS:
            needle = f"{command}:"
            if needle in content and not commands[command]:
                commands[command] = f"make {command}"
    return commands


def detect_read_first(repo_root: Path) -> list[str]:
    candidates = ["agents.yaml", "README.md", "docs/brief.md", "docs/roadmap.md", "docs/tasks.md"]
    found = [path for path in candidates if (repo_root / path).exists()]
    if "agents.yaml" not in found:
        found.insert(0, "agents.yaml")
    return found


def default_manifest(repo_root: Path) -> dict:
    name = repo_root.name or "project"
    return {
        "version": 1,
        "project": {
            "name": name,
            "summary": "Describe the repository purpose here.",
            "stack": ["Document the main languages, frameworks, and infrastructure."],
            "context": ["Capture product, architecture, or team context that every agent should know."],
        },
        "read_first": detect_read_first(repo_root),
        "commands": detect_commands(repo_root),
        "constraints": {
            "non_goals": [],
            "forbidden_changes": ["Do not hand-edit generated agent instruction files."],
            "change_control": ["Edit agents.yaml first, then regenerate derived files."],
        },
        "workflow": {
            "planning": ["Review agents.yaml and read_first targets before making changes."],
            "review": ["Summarize behavior changes and validation results."],
            "branching": ["Keep changes scoped and avoid unrelated edits."],
            "merge_gates": ["Run sync after manifest changes.", "Run doctor before commit or CI."],
        },
        "definition_of_done": ["agents.yaml is the only hand-edited source of truth for agent instructions."],
        "delegates": [],
        "rules": {
            "global": [
                {
                    "name": "core",
                    "targets": ["all"],
                    "instructions": [
                        "Treat agents.yaml as the only hand-edited source of truth for project instructions.",
                        "Regenerate agent-specific files after changing agents.yaml.",
                        "Do not introduce a second source of truth in adapter-specific files.",
                    ],
                    "sources": ["agents.yaml"],
                }
            ],
            "scoped": [],
        },
        "adapters": {name: config.copy() for name, config in ADAPTER_DEFAULTS.items()},
    }


def merge_adapter_defaults(adapters: dict | None) -> dict:
    merged = {name: config.copy() for name, config in ADAPTER_DEFAULTS.items()}
    for name, config in (adapters or {}).items():
        if isinstance(config, dict):
            merged.setdefault(name, {}).update(config)
        else:
            merged[name] = config
    return merged


def normalize_manifest(manifest: dict, repo_root: Path | None = None) -> dict:
    if not isinstance(manifest, dict):
        raise YamlError("Manifest root must be a mapping.")
    base = default_manifest(repo_root or Path("."))
    base["version"] = manifest.get("version", base["version"])
    for key in ("project", "constraints", "workflow", "rules"):
        value = manifest.get(key, {})
        if isinstance(value, dict):
            base[key].update(value)
    for key in ("read_first", "definition_of_done", "delegates"):
        value = manifest.get(key, base[key])
        if isinstance(value, list):
            base[key] = value
    commands = manifest.get("commands", {})
    if isinstance(commands, dict):
        base["commands"].update(commands)
    base["rules"]["global"] = manifest.get("rules", {}).get("global", base["rules"]["global"])
    base["rules"]["scoped"] = manifest.get("rules", {}).get("scoped", base["rules"]["scoped"])
    base["adapters"] = merge_adapter_defaults(manifest.get("adapters"))
    return base


def validate_manifest(manifest: dict) -> list[str]:
    problems = []
    if not isinstance(manifest.get("version"), int):
        problems.append("version must be an integer")
    project = manifest.get("project")
    if not isinstance(project, dict):
        problems.append("project must be a mapping")
    else:
        for key in ("name", "summary", "stack", "context"):
            if key not in project:
                problems.append(f"project.{key} is required")
    for key in ("read_first", "definition_of_done", "delegates"):
        if not isinstance(manifest.get(key), list):
            problems.append(f"{key} must be a list")
    if not isinstance(manifest.get("commands"), dict):
        problems.append("commands must be a mapping")
    if not isinstance(manifest.get("constraints"), dict):
        problems.append("constraints must be a mapping")
    if not isinstance(manifest.get("workflow"), dict):
        problems.append("workflow must be a mapping")
    rules = manifest.get("rules")
    if not isinstance(rules, dict):
        problems.append("rules must be a mapping")
    else:
        if not isinstance(rules.get("global"), list):
            problems.append("rules.global must be a list")
        if not isinstance(rules.get("scoped"), list):
            problems.append("rules.scoped must be a list")
    if not isinstance(manifest.get("adapters"), dict):
        problems.append("adapters must be a mapping")
    return problems


def load_manifest(repo_root: Path, manifest_name: str = "agents.yaml") -> dict:
    manifest_path = repo_root / manifest_name
    if not manifest_path.exists():
        raise FileNotFoundError(f"{manifest_name} not found in {repo_root}")
    parsed = load_yaml(manifest_path.read_text())
    manifest = normalize_manifest(parsed, repo_root)
    problems = validate_manifest(manifest)
    if problems:
        raise YamlError("; ".join(problems))
    return manifest


def write_manifest(path: Path, manifest: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(dump_yaml(manifest) + "\n")


def generated_file_map(manifest: dict) -> dict[str, str]:
    return render_all_outputs(manifest)


def is_generated_content(text: str) -> bool:
    return GENERATED_MARKER in text


def _collect_known_generated_paths(repo_root: Path) -> set[Path]:
    paths = set()
    for root in KNOWN_GENERATED_ROOTS:
        paths.add(repo_root / root)
    for directory in (".cursor/rules", ".windsurf/rules", ".continue/rules", ".clinerules", ".claude/agents"):
        root = repo_root / directory
        if root.exists():
            for file_path in root.rglob("*"):
                if file_path.is_file():
                    paths.add(file_path)
    return paths


def sync_outputs(repo_root: Path, manifest: dict) -> dict[str, list[str]]:
    outputs = generated_file_map(manifest)
    written = []
    removed = []
    expected_paths = {repo_root / relative_path for relative_path in outputs}
    for relative_path, content in outputs.items():
        destination = repo_root / relative_path
        destination.parent.mkdir(parents=True, exist_ok=True)
        if not destination.exists() or destination.read_text() != content:
            destination.write_text(content)
            written.append(relative_path)
    for existing_path in _collect_known_generated_paths(repo_root):
        if existing_path in expected_paths:
            continue
        if existing_path.exists() and is_generated_content(existing_path.read_text()):
            existing_path.unlink()
            removed.append(str(existing_path.relative_to(repo_root)))
    return {"written": written, "removed": removed}
