#!/usr/bin/env python3
"""Import existing project instruction files into a draft manifest."""

from __future__ import annotations

from pathlib import Path

from interop_common import slugify
from interop_manifest import default_manifest
from interop_yaml import dump_yaml


ROOT_IMPORTS = {
    "AGENTS.md": ["all", "fallback"],
    "CLAUDE.md": ["claude"],
    "GEMINI.md": ["gemini"],
    ".github/copilot-instructions.md": ["copilot"],
}

SCOPED_IMPORTS = {
    ".cursor/rules": "cursor",
    ".windsurf/rules": "windsurf",
    ".continue/rules": "continue",
    ".clinerules": "cline",
}


def _read_frontmatter(path: Path) -> tuple[dict, str]:
    content = path.read_text()
    if not content.startswith("---\n"):
        return {}, content
    closing = content.find("\n---\n", 4)
    if closing == -1:
        return {}, content
    frontmatter_text = content[4:closing]
    body = content[closing + 5 :]
    metadata = {}
    current_list = None
    for raw_line in frontmatter_text.splitlines():
        if not raw_line.strip():
            continue
        if raw_line.startswith("  - ") and current_list:
            metadata.setdefault(current_list, []).append(raw_line[4:].strip().strip('"'))
            continue
        if ":" not in raw_line:
            continue
        key, value = raw_line.split(":", 1)
        key = key.strip()
        value = value.strip().strip('"')
        if value == "":
            metadata[key] = []
            current_list = key
        else:
            metadata[key] = value
            current_list = None
    return metadata, body.strip()


def import_repository(repo_root: Path) -> tuple[dict, list[str], list[str]]:
    manifest = default_manifest(repo_root)
    manifest["project"]["summary"] = "Imported from existing agent instruction files. Review before syncing."
    imported = []
    conflicts = []
    discovered_root_files = []

    for relative_path, targets in ROOT_IMPORTS.items():
        path = repo_root / relative_path
        if not path.exists():
            continue
        discovered_root_files.append(relative_path)
        manifest["rules"]["global"].append(
            {
                "name": slugify(relative_path.replace("/", "-")),
                "targets": targets,
                "body": path.read_text().strip(),
                "sources": [relative_path],
            }
        )
        imported.append(relative_path)

    if len(discovered_root_files) > 1:
        conflicts.append(
            "Multiple root instruction files were found with overlapping scope: "
            + ", ".join(discovered_root_files)
        )

    for directory, target in SCOPED_IMPORTS.items():
        root = repo_root / directory
        if not root.exists():
            continue
        for path in sorted(root.rglob("*")):
            if not path.is_file():
                continue
            metadata, body = _read_frontmatter(path)
            relative_path = str(path.relative_to(repo_root))
            manifest["rules"]["scoped"].append(
                {
                    "name": metadata.get("description", path.stem),
                    "targets": [target],
                    "globs": metadata.get("globs", []),
                    "body": body,
                    "sources": [relative_path],
                }
            )
            imported.append(relative_path)

    delegate_root = repo_root / ".claude/agents"
    if delegate_root.exists():
        for path in sorted(delegate_root.glob("*.md")):
            body = path.read_text().strip().splitlines()
            summary = body[2].strip() if len(body) > 2 else "Imported Claude delegate."
            manifest["delegates"].append(
                {
                    "name": path.stem,
                    "summary": summary,
                    "instructions": [line.strip("- ").strip() for line in body if line.startswith("- ")],
                    "sources": [str(path.relative_to(repo_root))],
                }
            )
            imported.append(str(path.relative_to(repo_root)))

    return manifest, imported, conflicts


def build_import_report(repo_root: Path, imported: list[str], conflicts: list[str]) -> str:
    lines = [
        "# Agent Import Report",
        "",
        f"Repository: `{repo_root}`",
        "",
        "## Imported Files",
    ]
    if imported:
        lines.extend(f"- `{path}`" for path in imported)
    else:
        lines.append("- No existing agent files were discovered.")
    lines.extend(["", "## Conflicts"])
    if conflicts:
        lines.extend(f"- {item}" for item in conflicts)
    else:
        lines.append("- No conflicts detected during import.")
    lines.extend(
        [
            "",
            "## Next Steps",
            "- Review `agents.imported.yaml`.",
            "- Promote it to `agents.yaml` when the draft looks correct.",
            "- Run `sync` to regenerate derived files from the approved manifest.",
        ]
    )
    return "\n".join(lines).strip() + "\n"


def dump_import_manifest(manifest: dict) -> str:
    return dump_yaml(manifest) + "\n"
