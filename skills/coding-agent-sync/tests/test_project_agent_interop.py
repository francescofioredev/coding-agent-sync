#!/usr/bin/env python3

from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS))

from interop_importers import import_repository
from interop_manifest import default_manifest, generated_file_map, load_manifest, normalize_manifest
from interop_renderers import render_all_outputs
from interop_yaml import dump_yaml, load_yaml


def copy_fixture(name: str) -> Path:
    source = ROOT / "tests" / "fixtures" / name
    destination = Path(tempfile.mkdtemp(prefix=f"coding-agent-sync-{name}-"))
    shutil.copytree(source, destination / name, dirs_exist_ok=True)
    return destination / name


class ManifestTests(unittest.TestCase):
    def test_yaml_round_trip(self):
        manifest = default_manifest(Path("/tmp/example-repo"))
        rendered = dump_yaml(manifest)
        reparsed = load_yaml(rendered)
        normalized = normalize_manifest(reparsed, Path("/tmp/example-repo"))
        self.assertEqual(normalized["project"]["name"], "example-repo")
        self.assertIn("core", [rule["name"] for rule in normalized["rules"]["global"]])

    def test_renderer_golden_outputs(self):
        fixture = ROOT / "tests" / "fixtures" / "sample-manifest.yaml"
        manifest = normalize_manifest(load_yaml(fixture.read_text()), ROOT)
        outputs = render_all_outputs(manifest)
        for relative_path in (
            "AGENTS.md",
            "CLAUDE.md",
            "GEMINI.md",
            ".github/copilot-instructions.md",
            ".cursor/rules/core.mdc",
            ".windsurf/rules/core.md",
            ".continue/rules/core.md",
            ".clinerules/core.md",
            ".claude/agents/api-designer.md",
        ):
            golden = (ROOT / "tests" / "golden" / relative_path).read_text()
            self.assertEqual(outputs[relative_path], golden)


class CliTests(unittest.TestCase):
    def test_init_and_sync_are_idempotent(self):
        repo = copy_fixture("minimal-repo")
        cli = [sys.executable, str(SCRIPTS / "project_agent_interop.py")]
        first = subprocess.run(cli + ["init", str(repo)], capture_output=True, text=True, check=False)
        self.assertEqual(first.returncode, 0, first.stderr)
        outputs_before = {
            relative: (repo / relative).read_text()
            for relative in generated_file_map(load_manifest(repo))
        }
        second = subprocess.run(cli + ["sync", str(repo)], capture_output=True, text=True, check=False)
        self.assertEqual(second.returncode, 0, second.stderr)
        outputs_after = {
            relative: (repo / relative).read_text()
            for relative in generated_file_map(load_manifest(repo))
        }
        self.assertEqual(outputs_before, outputs_after)

    def test_import_creates_draft_and_report(self):
        repo = copy_fixture("retrofit-repo")
        cli = [sys.executable, str(SCRIPTS / "project_agent_interop.py")]
        result = subprocess.run(cli + ["import", str(repo)], capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue((repo / "agents.imported.yaml").exists())
        self.assertTrue((repo / "agents.import-report.md").exists())
        imported_manifest, imported_files, conflicts = import_repository(repo)
        self.assertTrue(imported_files)
        self.assertTrue(conflicts)
        self.assertIn("delegates", imported_manifest)

    def test_doctor_detects_manual_edits(self):
        repo = copy_fixture("minimal-repo")
        cli = [sys.executable, str(SCRIPTS / "project_agent_interop.py")]
        init_result = subprocess.run(cli + ["init", str(repo)], capture_output=True, text=True, check=False)
        self.assertEqual(init_result.returncode, 0, init_result.stderr)
        agents_md = repo / "AGENTS.md"
        agents_md.write_text(agents_md.read_text() + "\nmanual edit\n")
        doctor = subprocess.run(cli + ["doctor", str(repo)], capture_output=True, text=True, check=False)
        self.assertNotEqual(doctor.returncode, 0)
        self.assertIn("Stale or manually edited generated file: AGENTS.md", doctor.stdout)

    def test_doctor_warns_on_partial_support_paths(self):
        repo = copy_fixture("minimal-repo")
        cli = [sys.executable, str(SCRIPTS / "project_agent_interop.py")]
        init_result = subprocess.run(cli + ["init", str(repo)], capture_output=True, text=True, check=False)
        self.assertEqual(init_result.returncode, 0, init_result.stderr)
        (repo / ".agent").mkdir()
        doctor = subprocess.run(cli + ["doctor", str(repo)], capture_output=True, text=True, check=False)
        self.assertEqual(doctor.returncode, 0)
        self.assertIn("native Antigravity project files are not managed in v1", doctor.stdout)


if __name__ == "__main__":
    unittest.main()
