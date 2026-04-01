#!/usr/bin/env python3
"""Render agent-specific files from the canonical manifest."""

from __future__ import annotations

from interop_common import GENERATED_MARKER, slugify


ADAPTER_ORDER = (
    "codex",
    "claude",
    "gemini",
    "copilot",
    "cursor",
    "windsurf",
    "continue",
    "cline",
    "zed",
    "antigravity",
)


def _adapter_enabled(manifest: dict, adapter: str) -> bool:
    return bool(manifest.get("adapters", {}).get(adapter, {}).get("enabled", False))


def _targets_include(rule: dict, adapter: str) -> bool:
    targets = rule.get("targets") or ["all"]
    if "all" in targets:
        return True
    if adapter in targets:
        return True
    if adapter in {"zed", "antigravity"} and "fallback" in targets:
        return True
    if adapter == "codex" and "fallback" in targets:
        return True
    return False


def _rule_text(rule: dict) -> str:
    if rule.get("body"):
        return rule["body"].strip()
    instructions = [item for item in rule.get("instructions", []) if item]
    return "\n".join(f"- {item}" for item in instructions).strip()


def _format_list(items: list[str], code: bool = False) -> str:
    if not items:
        return "- None declared."
    if code:
        return "\n".join(f"- `{item}`" for item in items if item)
    return "\n".join(f"- {item}" for item in items if item)


def _format_commands(commands: dict) -> str:
    rows = []
    for name, command in commands.items():
        if command:
            rows.append(f"- `{name}`: `{command}`")
    return "\n".join(rows) if rows else "- No canonical commands declared yet."


def _render_shared_sections(
    manifest: dict,
    adapter: str,
    include_adapter_notes: bool = True,
    include_banner: bool = True,
) -> str:
    project = manifest["project"]
    constraints = manifest["constraints"]
    workflow = manifest["workflow"]
    sections = []
    if include_banner:
        sections.extend([f"<!-- {GENERATED_MARKER} -->", ""])
    sections.extend(
        [
            f"# {project['name']}",
            "",
            "## Project",
            project["summary"],
            "",
            "### Stack",
            _format_list(project.get("stack", [])),
            "",
            "### Context",
            _format_list(project.get("context", [])),
            "",
            "## Read First",
            _format_list(manifest.get("read_first", []), code=True),
            "",
            "## Commands",
            _format_commands(manifest.get("commands", {})),
            "",
            "## Constraints",
            "### Non-goals",
            _format_list(constraints.get("non_goals", [])),
            "",
            "### Forbidden Changes",
            _format_list(constraints.get("forbidden_changes", [])),
            "",
            "### Change Control",
            _format_list(constraints.get("change_control", [])),
            "",
            "## Workflow",
            "### Planning",
            _format_list(workflow.get("planning", [])),
            "",
            "### Review",
            _format_list(workflow.get("review", [])),
            "",
            "### Branching",
            _format_list(workflow.get("branching", [])),
            "",
            "### Merge Gates",
            _format_list(workflow.get("merge_gates", [])),
            "",
            "## Definition Of Done",
            _format_list(manifest.get("definition_of_done", [])),
        ]
    )
    if include_adapter_notes:
        notes = []
        if adapter == "claude":
            notes.append("Specialist delegates are rendered under `.claude/agents/`.")
        if adapter == "gemini":
            notes.append("Keep project context in this file synchronized from `agents.yaml`.")
        if adapter == "copilot":
            notes.append("Use this file as repository-wide Copilot custom instructions.")
        if notes:
            sections.extend(["", "## Adapter Notes", _format_list(notes)])
    rendered_rules = _render_rule_sections(manifest, adapter)
    if rendered_rules:
        sections.extend(["", "## Rules", rendered_rules])
    return "\n".join(sections).strip() + "\n"


def _render_rule_sections(manifest: dict, adapter: str) -> str:
    chunks = []
    for rule in manifest.get("rules", {}).get("global", []):
        if not _targets_include(rule, adapter):
            continue
        chunks.append(f"### {rule.get('name', 'rule')}")
        text = _rule_text(rule)
        if text:
            chunks.append(text)
        sources = rule.get("sources", [])
        if sources:
            chunks.append(f"Sources: {', '.join(f'`{item}`' for item in sources)}")
        chunks.append("")
    for rule in manifest.get("rules", {}).get("scoped", []):
        if not _targets_include(rule, adapter):
            continue
        chunks.append(f"### {rule.get('name', 'rule')}")
        globs = rule.get("globs", [])
        if globs:
            chunks.append(f"Applies to: {', '.join(f'`{item}`' for item in globs)}")
        text = _rule_text(rule)
        if text:
            chunks.append(text)
        sources = rule.get("sources", [])
        if sources:
            chunks.append(f"Sources: {', '.join(f'`{item}`' for item in sources)}")
        chunks.append("")
    return "\n".join(chunks).strip()


def render_agents_md(manifest: dict) -> str:
    return _render_shared_sections(manifest, "codex", include_adapter_notes=False)


def render_claude_md(manifest: dict) -> str:
    return _render_shared_sections(manifest, "claude")


def render_gemini_md(manifest: dict) -> str:
    return _render_shared_sections(manifest, "gemini")


def render_copilot_instructions(manifest: dict) -> str:
    project = manifest["project"]
    lines = [
        f"<!-- {GENERATED_MARKER} -->",
        "",
        "# Repository Custom Instructions",
        "",
        f"- Project: {project['name']}",
        f"- Summary: {project['summary']}",
        "- Source of truth: `agents.yaml`",
        "- Read first:",
    ]
    lines.extend(f"  - `{item}`" for item in manifest.get("read_first", []))
    lines.append("- Commands:")
    commands = [f"  - `{name}`: `{command}`" for name, command in manifest.get("commands", {}).items() if command]
    lines.extend(commands or ["  - No canonical commands declared yet."])
    lines.append("- Constraints:")
    lines.extend(f"  - {item}" for item in manifest["constraints"].get("forbidden_changes", []))
    lines.append("- Workflow:")
    lines.extend(f"  - {item}" for item in manifest["workflow"].get("merge_gates", []))
    for rule in manifest.get("rules", {}).get("global", []):
        if not _targets_include(rule, "copilot"):
            continue
        text = _rule_text(rule)
        if text:
            lines.append(f"- Rule: {rule.get('name', 'rule')}")
            lines.extend(f"  {line}" for line in text.splitlines())
    return "\n".join(lines).strip() + "\n"


def _frontmatter_yaml(description: str, **kwargs) -> str:
    lines = ["---", f'description: "{description}"']
    for key, value in kwargs.items():
        if isinstance(value, bool):
            lines.append(f"{key}: {'true' if value else 'false'}")
        elif isinstance(value, list):
            lines.append(f"{key}:")
            for item in value:
                lines.append(f'  - "{item}"')
        else:
            lines.append(f'{key}: "{value}"')
    lines.append("---")
    return "\n".join(lines)


def _render_rules_document(title: str, manifest: dict, adapter: str) -> str:
    body = _render_rule_sections(manifest, adapter) or "- No rules declared."
    return "\n".join(
        [
            f"<!-- {GENERATED_MARKER} -->",
            "",
            f"# {title}",
            "",
            f"Project: `{manifest['project']['name']}`",
            "",
            "Read first:",
            _format_list(manifest.get("read_first", []), code=True),
            "",
            "Rules:",
            body,
        ]
    ).strip() + "\n"


def render_cursor_rules(manifest: dict) -> dict[str, str]:
    rules_dir = manifest["adapters"]["cursor"].get("rules_dir", ".cursor/rules")
    outputs = {
        f"{rules_dir}/core.mdc": "\n".join(
            [
                _frontmatter_yaml("Core repository instructions", alwaysApply=True),
                f"<!-- {GENERATED_MARKER} -->",
                "",
                "# Core Repository Instructions",
                "",
                _render_shared_sections(
                    manifest,
                    "cursor",
                    include_adapter_notes=False,
                    include_banner=False,
                ).strip(),
            ]
        )
        + "\n"
    }
    for rule in manifest.get("rules", {}).get("scoped", []):
        if not _targets_include(rule, "cursor"):
            continue
        globs = rule.get("globs", [])
        filename = f"{rules_dir}/{slugify(rule.get('name', 'rule'))}.mdc"
        body = _rule_text(rule) or "- No rule text provided."
        outputs[filename] = "\n".join(
            [
                _frontmatter_yaml(rule.get("name", "Scoped rule"), globs=globs or ["**/*"]),
                f"<!-- {GENERATED_MARKER} -->",
                "",
                f"# {rule.get('name', 'Scoped rule')}",
                "",
                f"Applies to: {', '.join(f'`{item}`' for item in globs) if globs else '`**/*`'}",
                "",
                body,
            ]
        ).strip() + "\n"
    return outputs


def render_windsurf_rules(manifest: dict) -> dict[str, str]:
    rules_dir = manifest["adapters"]["windsurf"].get("rules_dir", ".windsurf/rules")
    outputs = {
        f"{rules_dir}/core.md": "\n".join(
            [
                _frontmatter_yaml("Core repository instructions", trigger="always_on"),
                f"<!-- {GENERATED_MARKER} -->",
                "",
                "# Core Repository Instructions",
                "",
                _render_shared_sections(
                    manifest,
                    "windsurf",
                    include_adapter_notes=False,
                    include_banner=False,
                ).strip(),
            ]
        )
        + "\n"
    }
    for rule in manifest.get("rules", {}).get("scoped", []):
        if not _targets_include(rule, "windsurf"):
            continue
        globs = rule.get("globs", [])
        filename = f"{rules_dir}/{slugify(rule.get('name', 'rule'))}.md"
        outputs[filename] = "\n".join(
            [
                _frontmatter_yaml(rule.get("name", "Scoped rule"), trigger="glob", globs=globs or ["**/*"]),
                f"<!-- {GENERATED_MARKER} -->",
                "",
                f"# {rule.get('name', 'Scoped rule')}",
                "",
                _rule_text(rule) or "- No rule text provided.",
            ]
        ).strip() + "\n"
    return outputs


def render_continue_rules(manifest: dict) -> dict[str, str]:
    rules_dir = manifest["adapters"]["continue"].get("rules_dir", ".continue/rules")
    outputs = {f"{rules_dir}/core.md": _render_rules_document("Continue Rules", manifest, "continue")}
    for rule in manifest.get("rules", {}).get("scoped", []):
        if not _targets_include(rule, "continue"):
            continue
        filename = f"{rules_dir}/{slugify(rule.get('name', 'rule'))}.md"
        globs = rule.get("globs", [])
        outputs[filename] = "\n".join(
            [
                f"<!-- {GENERATED_MARKER} -->",
                "",
                f"# {rule.get('name', 'Scoped rule')}",
                "",
                f"Applies to: {', '.join(f'`{item}`' for item in globs) if globs else '`**/*`'}",
                "",
                _rule_text(rule) or "- No rule text provided.",
            ]
        ).strip() + "\n"
    return outputs


def render_cline_rules(manifest: dict) -> dict[str, str]:
    rules_dir = manifest["adapters"]["cline"].get("rules_dir", ".clinerules")
    outputs = {f"{rules_dir}/core.md": _render_rules_document("Cline Rules", manifest, "cline")}
    for rule in manifest.get("rules", {}).get("scoped", []):
        if not _targets_include(rule, "cline"):
            continue
        filename = f"{rules_dir}/{slugify(rule.get('name', 'rule'))}.md"
        globs = rule.get("globs", [])
        outputs[filename] = "\n".join(
            [
                f"<!-- {GENERATED_MARKER} -->",
                "",
                f"# {rule.get('name', 'Scoped rule')}",
                "",
                f"Applies to: {', '.join(f'`{item}`' for item in globs) if globs else '`**/*`'}",
                "",
                _rule_text(rule) or "- No rule text provided.",
            ]
        ).strip() + "\n"
    return outputs


def render_claude_delegates(manifest: dict) -> dict[str, str]:
    delegates_dir = manifest["adapters"]["claude"].get("delegates_dir", ".claude/agents")
    outputs = {}
    for delegate in manifest.get("delegates", []):
        filename = f"{delegates_dir}/{slugify(delegate.get('name', 'delegate'))}.md"
        instructions = delegate.get("instructions", [])
        outputs[filename] = "\n".join(
            [
                f"<!-- {GENERATED_MARKER} -->",
                "",
                f"# {delegate.get('name', 'delegate')}",
                "",
                delegate.get("summary", "Specialist delegate generated from agents.yaml."),
                "",
                "## Instructions",
                _format_list(instructions) if instructions else "- No instructions declared.",
            ]
        ).strip() + "\n"
    return outputs


def render_all_outputs(manifest: dict) -> dict[str, str]:
    outputs = {}
    if _adapter_enabled(manifest, "codex"):
        outputs[manifest["adapters"]["codex"].get("path", "AGENTS.md")] = render_agents_md(manifest)
    if _adapter_enabled(manifest, "claude"):
        outputs[manifest["adapters"]["claude"].get("path", "CLAUDE.md")] = render_claude_md(manifest)
        outputs.update(render_claude_delegates(manifest))
    if _adapter_enabled(manifest, "gemini"):
        outputs[manifest["adapters"]["gemini"].get("path", "GEMINI.md")] = render_gemini_md(manifest)
    if _adapter_enabled(manifest, "copilot"):
        outputs[manifest["adapters"]["copilot"].get("path", ".github/copilot-instructions.md")] = render_copilot_instructions(manifest)
    if _adapter_enabled(manifest, "cursor"):
        outputs.update(render_cursor_rules(manifest))
    if _adapter_enabled(manifest, "windsurf"):
        outputs.update(render_windsurf_rules(manifest))
    if _adapter_enabled(manifest, "continue"):
        outputs.update(render_continue_rules(manifest))
    if _adapter_enabled(manifest, "cline"):
        outputs.update(render_cline_rules(manifest))
    return outputs
