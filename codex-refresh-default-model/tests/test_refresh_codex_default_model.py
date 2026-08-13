from __future__ import annotations

import importlib.util
import json
import os
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPT = Path(__file__).parents[1] / "scripts" / "refresh_codex_default_model.py"
SPEC = importlib.util.spec_from_file_location("refresh_codex_default_model", SCRIPT)
assert SPEC and SPEC.loader
MODULE = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MODULE
SPEC.loader.exec_module(MODULE)


class RefreshModelTests(unittest.TestCase):
    def test_target_validation_rejects_toml_injection(self) -> None:
        with self.assertRaises(MODULE.RefreshError):
            MODULE.validate_target('safe"\n[evil]\nmodel = "bad')

    def test_extract_documented_alias_requires_one_marker(self) -> None:
        self.assertEqual(
            MODULE.extract_documented_alias("The `model-alpha` alias routes requests to the current model."),
            "model-alpha",
        )
        with self.assertRaises(MODULE.RefreshError):
            MODULE.extract_documented_alias("No documented marker here.")
        with self.assertRaises(MODULE.RefreshError):
            MODULE.extract_documented_alias(
                "`model-alpha` alias routes requests. `model-beta` alias routes requests."
            )

    def test_root_model_edit_ignores_profile_and_provider_keys(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "config.toml"
            path.write_text(
                '# model = "commented-out"\n'
                'model = "old-model" # preserve this comment\n'
                'model_reasoning_effort = "high"\n'
                '\n'
                '[profiles.work]\n'
                'model = "profile-model"\n'
                '\n'
                '[model_providers.custom]\n'
                'model_catalog_json = "provider-model"\n',
                encoding="utf-8",
            )
            original_mode = stat.S_IMODE(path.stat().st_mode)

            changed = MODULE.replace_root_model(path, "new-model")

            self.assertTrue(changed)
            self.assertEqual(stat.S_IMODE(path.stat().st_mode), original_mode)
            text = path.read_text(encoding="utf-8")
            self.assertIn('model = "new-model" # preserve this comment', text)
            self.assertNotIn('preserve this comment\n\n', text)
            self.assertIn('model = "profile-model"', text)
            self.assertIn('model_catalog_json = "provider-model"', text)
            self.assertEqual(MODULE.load_toml(path)["model"], "new-model")

    def test_root_model_edit_aborts_on_duplicate_root_entries(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "config.toml"
            path.write_text('model = "first"\nmodel = "second"\n', encoding="utf-8")
            with self.assertRaises(MODULE.RefreshError):
                MODULE.replace_root_model(path, "new-model")
            self.assertEqual(path.read_text(encoding="utf-8"), 'model = "first"\nmodel = "second"\n')

    def test_root_model_is_inserted_before_first_table(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "config.toml"
            path.write_text('[profiles.work]\nmodel = "profile-model"\n', encoding="utf-8")
            MODULE.replace_root_model(path, "new-model")
            self.assertEqual(
                path.read_text(encoding="utf-8"),
                'model = "new-model"\n[profiles.work]\nmodel = "profile-model"\n',
            )

    def test_metadata_contains_target_walks_nested_json(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "models_cache.json"
            path.write_text(json.dumps({"models": [{"slug": "nested-model"}]}), encoding="utf-8")
            self.assertTrue(MODULE.metadata_contains(path, "nested-model"))
            self.assertFalse(MODULE.metadata_contains(path, "missing-model"))

    def test_check_mode_is_read_only_with_fixture_home(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            (home / "config.toml").write_text('model = "old-model"\n', encoding="utf-8")
            (home / "models_cache.json").write_text(json.dumps({"models": ["new-model"]}), encoding="utf-8")
            fake_bin = home / "codex"
            fake_bin.write_text("#!/bin/sh\nprintf 'codex test-version\\n'\n", encoding="utf-8")
            fake_bin.chmod(0o755)
            before = {path.relative_to(home): path.read_bytes() for path in home.rglob("*") if path.is_file()}
            env = os.environ.copy()
            env.update(
                {
                    "PATH": f"{home}{os.pathsep}{env.get('PATH', '')}",
                    "CODEX_REFRESH_ALLOW_NON_LINUX_TEST": "1",
                    "CODEX_REFRESH_FIXTURE": "1",
                }
            )
            result = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPT),
                    "--check",
                    "--codex-home",
                    str(home),
                    "--target",
                    "new-model",
                    "--json",
                ],
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            payload = json.loads(result.stdout)
            self.assertEqual(payload["target"], "new-model")
            self.assertEqual(payload["config_model"], "old-model")
            self.assertTrue(payload["metadata_contains_target"])
            self.assertTrue(payload["approval_required"] is False)
            after = {path.relative_to(home): path.read_bytes() for path in home.rglob("*") if path.is_file()}
            self.assertEqual(before, after)


if __name__ == "__main__":
    unittest.main()
