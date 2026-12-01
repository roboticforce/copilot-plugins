"""Unit tests for the offline Copilot marketplace validator (stdlib unittest)."""

from __future__ import annotations

import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import validate_marketplace as validator  # noqa: E402


def write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def valid_repo(root: Path) -> Path:
    write_json(
        root / "marketplace.json",
        {
            "name": "sugar-copilot-plugins",
            "owner": {"name": "RoboticForce", "url": "https://example.invalid/sugar"},
            "metadata": {"description": "Sugar Copilot plugin marketplace"},
            "plugins": [
                {
                    "name": "sugar",
                    "source": "./plugins/sugar",
                    "description": "Tasks, memory and change evidence for GitHub Copilot",
                    "version": "0.1.0",
                    "keywords": ["sugar", "verification"],
                }
            ],
        },
    )
    plugin = root / "plugins" / "sugar"
    write_json(
        plugin / "plugin.json",
        {
            "name": "sugar",
            "version": "0.1.0",
            "description": "Sugar plugin",
            "author": {"name": "RoboticForce"},
        },
    )
    write_json(
        plugin / "mcp.json",
        {
            "mcpServers": {
                "sugar": {
                    "command": "python",
                    "args": ["-m", "sugar_factory.mcp_server"],
                    "env": {"SUGAR_FACTORY_URL": "http://127.0.0.1:8000"},
                }
            }
        },
    )
    skill = plugin / "skills" / "sugar" / "SKILL.md"
    skill.parent.mkdir(parents=True, exist_ok=True)
    skill.write_text("---\nname: sugar\ndescription: Sugar tasks\n---\n\nUse Sugar.\n", encoding="utf-8")
    return root


class ValidMarketplaceTests(unittest.TestCase):
    def test_valid_repository_passes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = valid_repo(Path(tmp))
            result = validator.validate(root, require=True)
            self.assertEqual(result.errors, [], result.errors)
            self.assertTrue(any(path.endswith("marketplace.json") for path in result.checked_files))
            self.assertTrue(any(path.endswith("plugin.json") for path in result.checked_files))
            self.assertTrue(any(path.endswith("mcp.json") for path in result.checked_files))

    def test_alternative_marketplace_location_is_found(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            valid_repo(root)
            target = root / ".github" / "plugin" / "marketplace.json"
            target.parent.mkdir(parents=True, exist_ok=True)
            (root / "marketplace.json").rename(target)
            result = validator.validate(root)
            self.assertEqual(result.errors, [], result.errors)

    def test_agent_plugin_manifest_and_mcp_schema_pass(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = valid_repo(Path(tmp))
            schema = "https://agent-plugins.org/schemas/1.1.0/plugin.schema.json"
            plugin = root / "plugins" / "sugar"
            write_json(
                plugin / "plugin.json",
                {"$schema": schema, "name": "sugar", "version": "0.1.0"},
            )
            write_json(
                plugin / "mcp.json",
                {
                    "$schema": "https://agent-plugins.org/schemas/1.1.0/mcp.schema.json",
                    "mcpServers": {"sugar": {"command": "python"}},
                },
            )
            result = validator.validate(root)
            self.assertEqual(result.errors, [], result.errors)


class MissingMarketplaceTests(unittest.TestCase):
    def test_missing_marketplace_is_notice_unless_required(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "README.md").write_text("# Empty repo\n", encoding="utf-8")
            result = validator.validate(root)
            self.assertEqual(result.errors, [])
            self.assertTrue(result.notices)
            required = validator.validate(root, require=True)
            self.assertTrue(required.errors)

    def test_cli_exit_codes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "README.md").write_text("# Empty repo\n", encoding="utf-8")
            stdout, stderr = io.StringIO(), io.StringIO()
            with redirect_stdout(stdout), redirect_stderr(stderr):
                self.assertEqual(validator.main(["--root", str(root)]), 0)
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                self.assertEqual(validator.main(["--root", str(root), "--require"]), 1)


class InvalidMarketplaceTests(unittest.TestCase):
    def test_invalid_json_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "marketplace.json").write_text("{not json", encoding="utf-8")
            result = validator.validate(root)
            self.assertTrue(any("invalid JSON" in error for error in result.errors))

    def test_required_fields_and_source_paths(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_json(
                root / "marketplace.json",
                {"name": "Bad Name", "owner": {}, "plugins": [{"name": "sugar", "source": "./missing"}]},
            )
            result = validator.validate(root)
            text = "\n".join(result.errors)
            self.assertIn("owner.name", text)
            self.assertIn("kebab-case", text)
            self.assertIn("does not exist", text)

    def test_missing_plugin_manifest_and_skill(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = valid_repo(Path(tmp))
            plugin = root / "plugins" / "sugar"
            (plugin / "plugin.json").unlink()
            (plugin / "skills" / "sugar" / "SKILL.md").unlink()
            result = validator.validate(root)
            text = "\n".join(result.errors)
            self.assertIn("no plugin manifest", text)

    def test_invalid_plugin_name_and_mismatch(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = valid_repo(Path(tmp))
            plugin = root / "plugins" / "sugar"
            write_json(plugin / "plugin.json", {"name": "Not Kebab"})
            result = validator.validate(root)
            text = "\n".join(result.errors)
            self.assertIn("kebab-case", text)

    def test_invalid_mcp_server(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = valid_repo(Path(tmp))
            write_json(
                root / "plugins" / "sugar" / "mcp.json",
                {"mcpServers": {"sugar": {"args": ["x"]}}},
            )
            result = validator.validate(root)
            self.assertTrue(any("needs a non-empty 'command' or 'url'" in e for e in result.errors))

    def test_missing_skill_md(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = valid_repo(Path(tmp))
            (root / "plugins" / "sugar" / "skills" / "sugar" / "SKILL.md").unlink()
            result = validator.validate(root)
            self.assertTrue(any("missing SKILL.md" in error for error in result.errors))

    def test_obvious_secret_is_detected_but_not_echoed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = valid_repo(Path(tmp))
            fake_token = "ghp_" + ("a" * 36)
            write_json(root / "plugins" / "sugar" / "plugin.json", {"name": "sugar", "description": fake_token})
            result = validator.validate(root)
            text = "\n".join(result.errors)
            self.assertIn("potential committed GitHub token", text)
            self.assertNotIn(fake_token, text)

    def test_remote_sources_are_not_fetched_but_are_reported(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_json(
                root / "marketplace.json",
                {
                    "name": "sugar-copilot-plugins",
                    "owner": {"name": "RoboticForce"},
                    "plugins": [
                        {
                            "name": "sugar",
                            "source": {
                                "source": "github",
                                "repo": "roboticforce/copilot-plugins",
                                "sha": "a" * 40,
                            },
                        }
                    ],
                },
            )
            result = validator.validate(root)
            self.assertEqual(result.errors, [], result.errors)
            self.assertTrue(any("not fetched" in warning for warning in result.warnings))


if __name__ == "__main__":
    unittest.main()
