#!/usr/bin/env python3
"""Dependency-free structural validation for the Sugar Copilot marketplace."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLUGIN_DIR = ROOT / "plugins" / "sugar"
REQUIRED_FILES = [
    ROOT / "marketplace.json",
    PLUGIN_DIR / "plugin.json",
    PLUGIN_DIR / "mcp.json",
    PLUGIN_DIR / "README.md",
    PLUGIN_DIR / "skills" / "sugar-tasks" / "SKILL.md",
    PLUGIN_DIR / "skills" / "sugar-evidence" / "SKILL.md",
]
MARKETPLACE_KEYS = {"name", "owner", "version", "description", "plugins"}
PLUGIN_KEYS = {
    "$schema",
    "name",
    "version",
    "description",
    "author",
    "homepage",
    "repository",
    "license",
    "keywords",
    "extensions",
}
MCP_KEYS = {"mcpServers"}
EXPECTED_SERVERS = {
    "sugar-tasks": {"command": "sugar", "args": ["mcp", "tasks"]},
    "sugar-memory": {"command": "sugar", "args": ["mcp", "memory"]},
}


def fail(errors: list[str], message: str) -> None:
    errors.append(message)


def load_json(path: Path, errors: list[str]) -> dict | None:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except OSError as exc:
        fail(errors, f"{path.relative_to(ROOT)}: cannot read: {exc}")
        return None
    except json.JSONDecodeError as exc:
        fail(errors, f"{path.relative_to(ROOT)}: invalid JSON: {exc}")
        return None
    if not isinstance(value, dict):
        fail(errors, f"{path.relative_to(ROOT)}: expected a JSON object")
        return None
    return value


def check_skill(path: Path, expected_name: str, errors: list[str]) -> None:
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        fail(errors, f"{path.relative_to(ROOT)}: cannot read: {exc}")
        return
    if not text.startswith("---\n"):
        fail(errors, f"{path.relative_to(ROOT)}: missing YAML frontmatter")
        return
    try:
        frontmatter = text.split("---", 2)[1]
    except IndexError:
        fail(errors, f"{path.relative_to(ROOT)}: malformed frontmatter")
        return
    if f"name: {expected_name}" not in frontmatter:
        fail(errors, f"{path.relative_to(ROOT)}: expected skill name {expected_name!r}")
    if "description:" not in frontmatter:
        fail(errors, f"{path.relative_to(ROOT)}: missing skill description")


def main() -> int:
    errors: list[str] = []
    for path in REQUIRED_FILES:
        if not path.is_file():
            fail(errors, f"missing required file: {path.relative_to(ROOT)}")
    if errors:
        print("\n".join(f"ERROR: {item}" for item in errors), file=sys.stderr)
        return 1

    marketplace = load_json(ROOT / "marketplace.json", errors) or {}
    plugin = load_json(PLUGIN_DIR / "plugin.json", errors) or {}
    mcp = load_json(PLUGIN_DIR / "mcp.json", errors) or {}

    if marketplace:
        missing = MARKETPLACE_KEYS - set(marketplace)
        if missing:
            fail(errors, f"marketplace.json missing keys: {sorted(missing)}")
        if marketplace.get("name") != "sugar":
            fail(errors, "marketplace.json name must be 'sugar'")
        owner = marketplace.get("owner")
        if not isinstance(owner, dict) or owner.get("name") != "RoboticForce":
            fail(errors, "marketplace.json owner.name must be 'RoboticForce'")
        plugins = marketplace.get("plugins")
        if not isinstance(plugins, list) or len(plugins) != 1:
            fail(errors, "marketplace.json plugins must be exactly one entry")
        elif not isinstance(plugins[0], dict):
            fail(errors, "marketplace.json plugin entry must be an object")
        else:
            entry = plugins[0]
            if entry.get("name") != "sugar":
                fail(errors, "marketplace plugin entry name must be 'sugar'")
            if entry.get("source") != "./plugins/sugar":
                fail(errors, "marketplace plugin source must be './plugins/sugar'")
            if entry.get("version") != "0.1.0":
                fail(errors, "marketplace plugin version must be '0.1.0'")
            if not entry.get("description"):
                fail(errors, "marketplace plugin description is required")

    if plugin:
        unknown = set(plugin) - PLUGIN_KEYS
        if unknown:
            fail(errors, f"plugin.json has unsupported keys: {sorted(unknown)}")
        if plugin.get("$schema") != "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json":
            fail(errors, "plugin.json has an unexpected $schema")
        if plugin.get("name") != "sugar":
            fail(errors, "plugin.json name must be 'sugar'")
        if plugin.get("version") != "0.1.0":
            fail(errors, "plugin.json version must be '0.1.0'")
        for key in ("description", "author", "repository", "license"):
            if not plugin.get(key):
                fail(errors, f"plugin.json requires {key}")
        author = plugin.get("author")
        if not isinstance(author, dict) or not author.get("name"):
            fail(errors, "plugin.json author must include a name")

    if mcp:
        unknown = set(mcp) - MCP_KEYS
        if unknown:
            fail(errors, f"mcp.json has unsupported keys: {sorted(unknown)}")
        servers = mcp.get("mcpServers")
        if not isinstance(servers, dict):
            fail(errors, "mcp.json mcpServers must be an object")
            servers = {}
        for name, expected in EXPECTED_SERVERS.items():
            actual = servers.get(name)
            if not isinstance(actual, dict):
                fail(errors, f"mcp.json missing server {name!r}")
                continue
            if actual.get("command") != expected["command"] or actual.get("args") != expected["args"]:
                fail(errors, f"mcp.json server {name!r} must use {expected['command']} {expected['args']}")
            if actual.get("env"):
                fail(errors, f"mcp.json server {name!r} must not embed env/credentials")
        if set(servers) != set(EXPECTED_SERVERS):
            fail(errors, "mcp.json has unexpected servers")

    check_skill(PLUGIN_DIR / "skills" / "sugar-tasks" / "SKILL.md", "sugar-tasks", errors)
    check_skill(PLUGIN_DIR / "skills" / "sugar-evidence" / "SKILL.md", "sugar-evidence", errors)

    # Public-safety scan: no private repo URL / embedded keys / paid links.
    forbidden = (
        (re.compile(r"sugar-factory\.git"), "private repo URL"),
        (re.compile(r"BEGIN (?:RSA )?PRIVATE KEY"), "private key"),
        (re.compile(r"\bsk-[A-Za-z0-9]{20,}\b"), "API key"),
        (re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b"), "GitHub token"),
        (re.compile(r"https?://[^\s]+(?:pricing|buy-now|paid-plan)", re.I), "paid/pricing link"),
    )
    for path in ROOT.rglob("*"):
        if not path.is_file() or ".git" in path.parts or path.name == "validate.py":
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        for pattern, label in forbidden:
            if pattern.search(text):
                fail(errors, f"{path.relative_to(ROOT)} contains forbidden public-content marker ({label})")

    if errors:
        print("\n".join(f"ERROR: {item}" for item in errors), file=sys.stderr)
        return 1
    print("OK: marketplace, plugin manifest, MCP servers and skills are structurally valid.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
