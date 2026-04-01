#!/usr/bin/env python3
"""CLI for repo-scoped single-source multi-agent configuration."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from interop_importers import build_import_report, dump_import_manifest, import_repository
from interop_manifest import (
    LEGACY_OR_UNSUPPORTED_PATHS,
    detect_read_first,
    default_manifest,
    generated_file_map,
    is_generated_content,
    load_manifest,
    normalize_manifest,
    sync_outputs,
    validate_manifest,
    write_manifest,
)
from interop_yaml import YamlError, load_yaml


def _resolve_repo(path_arg: str | None) -> Path:
    return Path(path_arg or ".").resolve()


def command_init(args: argparse.Namespace) -> int:
    repo_root = _resolve_repo(args.repo)
    manifest_path = repo_root / "agents.yaml"
    if manifest_path.exists() and not args.force:
        print(f"agents.yaml already exists in {repo_root}. Use --force to overwrite.", file=sys.stderr)
        return 1
    manifest = default_manifest(repo_root)
    manifest["read_first"] = detect_read_first(repo_root)
    write_manifest(manifest_path, manifest)
    result = sync_outputs(repo_root, manifest)
    print(f"Initialized {manifest_path}")
    print(f"Wrote {len(result['written'])} derived files.")
    return 0


def command_import(args: argparse.Namespace) -> int:
    repo_root = _resolve_repo(args.repo)
    manifest, imported, conflicts = import_repository(repo_root)
    output_name = "agents.yaml" if args.apply else "agents.imported.yaml"
    manifest_path = repo_root / output_name
    report_path = repo_root / "agents.import-report.md"
    if manifest_path.exists() and not args.force:
        print(f"{output_name} already exists in {repo_root}. Use --force to overwrite.", file=sys.stderr)
        return 1
    manifest_path.write_text(dump_import_manifest(manifest))
    report_path.write_text(build_import_report(repo_root, imported, conflicts))
    print(f"Wrote {manifest_path.name}")
    print(f"Wrote {report_path.name}")
    if args.apply:
        sync_outputs(repo_root, normalize_manifest(manifest, repo_root))
        print("Applied imported manifest and synced derived files.")
    return 0


def command_sync(args: argparse.Namespace) -> int:
    repo_root = _resolve_repo(args.repo)
    try:
        manifest = load_manifest(repo_root)
    except (FileNotFoundError, YamlError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    result = sync_outputs(repo_root, manifest)
    print(f"Wrote {len(result['written'])} files; removed {len(result['removed'])} stale generated files.")
    return 0


def _legacy_hits(repo_root: Path) -> list[str]:
    hits = []
    for relative in LEGACY_OR_UNSUPPORTED_PATHS:
        path = repo_root / relative
        if path.exists():
            hits.append(relative)
    return hits


def command_doctor(args: argparse.Namespace) -> int:
    repo_root = _resolve_repo(args.repo)
    problems = []
    warnings = []
    try:
        manifest = load_manifest(repo_root)
    except FileNotFoundError:
        print("agents.yaml not found.", file=sys.stderr)
        return 1
    except YamlError as exc:
        print(f"Invalid agents.yaml: {exc}", file=sys.stderr)
        return 1

    validation_problems = validate_manifest(manifest)
    problems.extend(validation_problems)

    for relative, expected in generated_file_map(manifest).items():
        path = repo_root / relative
        if not path.exists():
            problems.append(f"Missing generated file: {relative}")
            continue
        actual = path.read_text()
        if actual != expected:
            problems.append(f"Stale or manually edited generated file: {relative}")
        if not is_generated_content(actual):
            warnings.append(f"Generated marker missing from: {relative}")

    for legacy_path in _legacy_hits(repo_root):
        if legacy_path == ".agent":
            warnings.append("Found `.agent/`; native Antigravity project files are not managed in v1 and should rely on AGENTS.md fallback.")
        else:
            warnings.append(f"Found legacy or unsupported instruction path: {legacy_path}")

    if problems:
        print("Doctor found blocking issues:")
        for item in problems:
            print(f"- {item}")
    else:
        print("Doctor found no blocking issues.")
    if warnings:
        print("Warnings:")
        for item in warnings:
            print(f"- {item}")
    return 1 if problems else 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Single-source multi-agent project configuration.")
    subparsers = parser.add_subparsers(dest="command", required=True)

    init_parser = subparsers.add_parser("init", help="Create agents.yaml and derived files.")
    init_parser.add_argument("repo", nargs="?", default=".")
    init_parser.add_argument("--force", action="store_true")
    init_parser.set_defaults(func=command_init)

    import_parser = subparsers.add_parser("import", help="Import existing agent files into a draft manifest.")
    import_parser.add_argument("repo", nargs="?", default=".")
    import_parser.add_argument("--apply", action="store_true")
    import_parser.add_argument("--force", action="store_true")
    import_parser.set_defaults(func=command_import)

    sync_parser = subparsers.add_parser("sync", help="Regenerate derived files from agents.yaml.")
    sync_parser.add_argument("repo", nargs="?", default=".")
    sync_parser.set_defaults(func=command_sync)

    doctor_parser = subparsers.add_parser("doctor", help="Validate agents.yaml and generated files.")
    doctor_parser.add_argument("repo", nargs="?", default=".")
    doctor_parser.set_defaults(func=command_doctor)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
