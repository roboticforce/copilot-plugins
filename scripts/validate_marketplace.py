#!/usr/bin/env python3
"""Validate a GitHub Copilot plugin marketplace repository (stdlib only).

Checks:
- marketplace manifest discovery/JSON/required fields/types;
- local plugin sources resolve and contain a valid plugin manifest;
- legacy and Agent Plugins 1.0 manifests (name/rules/component paths);
- referenced skills (SKILL.md files), MCP config and server entries;
- no obvious committed secrets in JSON/text/source files.

Exits non-zero with actionable errors. If no marketplace manifest exists yet
(e.g. plugin files land in a later PR), it reports a notice and exits 0 unless
``--require`` is passed. No network access is performed.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

MARKETPLACE_CANDIDATES = (
    "marketplace.json",
    ".plugin/marketplace.json",
    ".github/plugin/marketplace.json",
    ".claude-plugin/marketplace.json",
)
PLUGIN_MANIFEST_CANDIDATES = (
    "plugin.json",
    ".plugin/plugin.json",
    ".github/plugin/plugin.json",
    ".claude-plugin/plugin.json",
)
MCP_CANDIDATES = ("mcp.json", ".mcp.json", ".github/mcp.json")
AGENT_PLUGIN_SCHEMAS = (
    "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json",
    "https://agent-plugins.org/schemas/1.1.0/plugin.schema.json",
)
AGENT_PLUGIN_FIELDS = {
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
LEGACY_COMPONENT_FIELDS = (
    "agents",
    "skills",
    "commands",
    "hooks",
    "extensions",
    "mcpServers",
    "lspServers",
)
NAME_RE = re.compile(r"^[a-z0-9](?:[a-z0-9.-]*[a-z0-9])?$")
SEMVER_RE = re.compile(r"^\d+\.\d+\.\d+(?:[-+][0-9A-Za-z.-]+)?$")
SHA_RE = re.compile(r"^[0-9a-f]{40}$")
SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "dist", "build", "__pycache__", ".next"}
TEXT_SUFFIXES = {
    ".json",
    ".md",
    ".markdown",
    ".yaml",
    ".yml",
    ".toml",
    ".txt",
    ".py",
    ".js",
    ".mjs",
    ".cjs",
    ".ts",
    ".tsx",
    ".jsx",
    ".sh",
    ".ps1",
    ".env",
}
SECRET_PATTERNS = (
    ("GitHub token", re.compile(r"gh[pousr]_[A-Za-z0-9]{30,}")),
    ("GitHub fine-grained token", re.compile(r"github_pat_[A-Za-z0-9_]{30,}")),
    ("OpenAI-style key", re.compile(r"sk-[A-Za-z0-9]{20,}")),
    ("AWS access key", re.compile(r"AKIA[0-9A-Z]{16}")),
    ("Slack token", re.compile(r"xox[baprs]-[A-Za-z0-9-]{10,}")),
    ("GitLab token", re.compile(r"glpat-[A-Za-z0-9_-]{20,}")),
    ("private key block", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----")),
)


@dataclass
class ValidationResult:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    notices: list[str] = field(default_factory=list)
    checked_files: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors


def _rel(root: Path, path: Path) -> str:
    try:
        return str(path.relative_to(root))
    except ValueError:
        return str(path)


def _is_kebab(value: Any, *, max_length: int = 64) -> bool:
    if not isinstance(value, str) or not value or len(value) > max_length:
        return False
    if not NAME_RE.match(value):
        return False
    return "--" not in value and ".." not in value


def _load_json(
    path: Path, root: Path, result: ValidationResult
) -> dict[str, Any] | None:
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        result.errors.append(f"{_rel(root, path)}: cannot read JSON ({exc})")
        return None
    try:
        data = json.loads(text)
    except ValueError as exc:
        result.errors.append(f"{_rel(root, path)}: invalid JSON ({exc})")
        return None
    if not isinstance(data, dict):
        result.errors.append(f"{_rel(root, path)}: top-level JSON must be an object")
        return None
    result.checked_files.append(_rel(root, path))
    return data


def _require_string(
    data: dict[str, Any],
    key: str,
    where: str,
    result: ValidationResult,
    *,
    max_length: int | None = None,
) -> str | None:
    value = data.get(key)
    if not isinstance(value, str) or not value.strip():
        result.errors.append(f"{where}: required field {key!r} must be a non-empty string")
        return None
    if max_length is not None and len(value) > max_length:
        result.errors.append(f"{where}: field {key!r} must be at most {max_length} chars")
        return None
    return value


def _optional_string(
    data: dict[str, Any], key: str, where: str, result: ValidationResult
) -> None:
    value = data.get(key)
    if value is not None and (not isinstance(value, str) or not value.strip()):
        result.errors.append(f"{where}: field {key!r} must be a non-empty string")


def _string_list(data: dict[str, Any], key: str, where: str, result: ValidationResult) -> None:
    value = data.get(key)
    if value is None:
        return
    if not isinstance(value, list) or not all(
        isinstance(item, str) and item.strip() for item in value
    ):
        result.errors.append(f"{where}: field {key!r} must be a list of non-empty strings")


def _validate_author(data: dict[str, Any], where: str, result: ValidationResult) -> None:
    author = data.get("author")
    if author is None:
        return
    if not isinstance(author, dict):
        result.errors.append(f"{where}: field 'author' must be an object")
        return
    if not isinstance(author.get("name"), str) or not author["name"].strip():
        result.errors.append(f"{where}: author.name is required when author is set")
    for key in ("email", "url"):
        if key in author and not isinstance(author[key], str):
            result.errors.append(f"{where}: author.{key} must be a string")


def _validate_component_field(
    plugin_dir: Path,
    field_name: str,
    value: Any,
    where: str,
    result: ValidationResult,
) -> None:
    if isinstance(value, str):
        paths = [value]
    elif isinstance(value, list) and all(isinstance(item, str) for item in value):
        paths = value
    elif isinstance(value, dict) and field_name in {"hooks", "mcpServers", "lspServers"}:
        return  # inline config is validated separately where practical
    else:
        result.errors.append(f"{where}: {field_name} must be a string, list of strings or object")
        return
    for raw in paths:
        target = (plugin_dir / raw).resolve()
        if not target.exists():
            result.errors.append(
                f"{where}: {field_name} path {raw!r} does not exist ({_rel_value(target)})"
            )
            continue
        if field_name == "skills":
            _validate_skill_target(target, where, result)


def _rel_value(path: Path) -> str:
    try:
        return str(path)
    except Exception:  # pragma: no cover - defensive
        return "<path>"


def _validate_skill_target(path: Path, where: str, result: ValidationResult) -> None:
    if path.is_file():
        if path.name != "SKILL.md":
            result.errors.append(f"{where}: skill file {path.name!r} must be named SKILL.md")
        elif not path.read_text(encoding="utf-8", errors="replace").strip():
            result.errors.append(f"{where}: {path} is empty")
        return
    if not path.is_dir():
        result.errors.append(f"{where}: skill path {path} is not a file or directory")
        return
    skill_dirs = [child for child in path.iterdir() if child.is_dir()]
    if not skill_dirs:
        result.errors.append(f"{where}: skills directory {path} has no skill subdirectories")
    for child in skill_dirs:
        skill_file = child / "SKILL.md"
        if not skill_file.exists():
            result.errors.append(f"{where}: {child} is missing SKILL.md")
        elif not skill_file.read_text(encoding="utf-8", errors="replace").strip():
            result.errors.append(f"{where}: {skill_file} is empty")


def _validate_servers(
    servers: Any, where: str, result: ValidationResult
) -> None:
    if not isinstance(servers, dict) or not servers:
        result.errors.append(f"{where}: MCP servers must be a non-empty object")
        return
    for name, server in servers.items():
        if not isinstance(name, str) or not name.strip():
            result.errors.append(f"{where}: MCP server names must be non-empty strings")
            continue
        if not isinstance(server, dict):
            result.errors.append(f"{where}: MCP server {name!r} must be an object")
            continue
        command = server.get("command")
        url = server.get("url")
        if not command and not url:
            result.errors.append(
                f"{where}: MCP server {name!r} needs a non-empty 'command' or 'url'"
            )
        if command is not None and not isinstance(command, str):
            result.errors.append(f"{where}: MCP server {name!r} command must be a string")
        if url is not None and not isinstance(url, str):
            result.errors.append(f"{where}: MCP server {name!r} url must be a string")
        args = server.get("args")
        if args is not None and (
            not isinstance(args, list) or not all(isinstance(arg, str) for arg in args)
        ):
            result.errors.append(f"{where}: MCP server {name!r} args must be a list of strings")
        env = server.get("env")
        if env is not None and (
            not isinstance(env, dict)
            or not all(isinstance(k, str) and isinstance(v, str) for k, v in env.items())
        ):
            result.errors.append(
                f"{where}: MCP server {name!r} env must map strings to strings"
            )


def _validate_mcp_file(
    path: Path,
    root: Path,
    result: ValidationResult,
    *,
    expected_agent_schema: str | None = None,
) -> None:
    data = _load_json(path, root, result)
    if data is None:
        return
    where = _rel(root, path)
    if expected_agent_schema:
        schema = data.get("$schema")
        if schema is not None and schema != expected_agent_schema:
            result.errors.append(
                f"{where}: Agent Plugins mcp.json $schema must be "
                f"{expected_agent_schema!r} (got {schema!r})"
            )
        elif schema is None:
            result.warnings.append(
                f"{where}: mcp.json has no $schema; accepting for client compatibility"
            )
    servers = data.get("mcpServers")
    if servers is None and isinstance(data.get("servers"), dict):
        servers = data["servers"]
        result.warnings.append(
            f"{where}: using deprecated 'servers' key; prefer 'mcpServers'"
        )
    if servers is None:
        result.errors.append(f"{where}: missing required 'mcpServers' object")
        return
    _validate_servers(servers, where, result)


def _validate_plugin_manifest(
    plugin_dir: Path,
    entry_name: str | None,
    root: Path,
    result: ValidationResult,
) -> None:
    manifest_path = next(
        (plugin_dir / name for name in PLUGIN_MANIFEST_CANDIDATES if (plugin_dir / name).is_file()),
        None,
    )
    where = _rel(root, plugin_dir)
    if manifest_path is None:
        result.errors.append(
            f"{where}: no plugin manifest found (looked for "
            + ", ".join(PLUGIN_MANIFEST_CANDIDATES)
            + ")"
        )
        return
    manifest = _load_json(manifest_path, root, result)
    if manifest is None:
        return
    mwhere = _rel(root, manifest_path)
    name = _require_string(manifest, "name", mwhere, result, max_length=64)
    if name and not _is_kebab(name):
        result.errors.append(
            f"{mwhere}: name {name!r} must be lowercase kebab-case (letters, digits, hyphens, dots; no '--'/'..')"
        )
    if entry_name and name and entry_name != name:
        result.errors.append(
            f"{mwhere}: plugin name {name!r} does not match marketplace entry {entry_name!r}"
        )
    schema = manifest.get("$schema")
    if schema is not None:
        if schema not in AGENT_PLUGIN_SCHEMAS:
            result.errors.append(
                f"{mwhere}: unsupported Agent Plugins $schema {schema!r}"
            )
            return
        unknown = set(manifest) - AGENT_PLUGIN_FIELDS
        if unknown:
            result.warnings.append(
                f"{mwhere}: unknown Agent Plugins field(s) ignored: {', '.join(sorted(unknown))}"
            )
        _optional_string(manifest, "version", mwhere, result)
        _optional_string(manifest, "description", mwhere, result)
        _validate_author(manifest, mwhere, result)
        _string_list(manifest, "keywords", mwhere, result)
        skills_dir = plugin_dir / "skills"
        if skills_dir.is_dir():
            _validate_skill_target(skills_dir, mwhere, result)
        mcp_path = plugin_dir / "mcp.json"
        if mcp_path.exists():
            expected_mcp_schema = schema.replace("plugin.schema.json", "mcp.schema.json")
            _validate_mcp_file(
                mcp_path, root, result, expected_agent_schema=expected_mcp_schema
            )
        return

    # Legacy plugin manifest.
    _optional_string(manifest, "version", mwhere, result)
    _optional_string(manifest, "description", mwhere, result)
    _validate_author(manifest, mwhere, result)
    for key in ("homepage", "repository", "license", "category"):
        _optional_string(manifest, key, mwhere, result)
    for key in ("keywords", "tags"):
        _string_list(manifest, key, mwhere, result)
    version = manifest.get("version")
    if version is not None and not SEMVER_RE.match(str(version)):
        result.warnings.append(
            f"{mwhere}: version {version!r} is not SemVer; recommended for marketplace updates"
        )
    for field_name in LEGACY_COMPONENT_FIELDS:
        if field_name in manifest:
            _validate_component_field(
                plugin_dir, field_name, manifest[field_name], mwhere, result
            )
    # Default locations: skills/ with SKILL.md immediate subdirs, or a legacy root SKILL.md.
    skills_dir = plugin_dir / "skills"
    if "skills" not in manifest:
        if skills_dir.is_dir():
            _validate_skill_target(skills_dir, mwhere, result)
        elif (plugin_dir / "SKILL.md").is_file():
            _validate_skill_target(plugin_dir / "SKILL.md", mwhere, result)
        else:
            result.warnings.append(
                f"{mwhere}: no skills/ directory or root SKILL.md (MCP-only plugin?)"
            )
    # MCP config: explicit mcpServers path wins; otherwise first existing candidate.
    explicit = manifest.get("mcpServers")
    if isinstance(explicit, str):
        target = (plugin_dir / explicit).resolve()
        if not target.exists():
            result.errors.append(f"{mwhere}: mcpServers path {explicit!r} does not exist")
        elif target.is_file():
            _validate_mcp_file(target, root, result)
    elif isinstance(explicit, dict):
        _validate_servers(explicit, mwhere, result)
    else:
        for name in MCP_CANDIDATES:
            candidate = plugin_dir / name
            if candidate.is_file():
                _validate_mcp_file(candidate, root, result)
                break


def _validate_source(
    source: Any,
    marketplace_path: Path,
    root: Path,
    result: ValidationResult,
    *,
    entry_where: str,
) -> Path | None:
    if isinstance(source, str):
        value = source.strip()
        if not value:
            result.errors.append(f"{entry_where}: source must be non-empty")
            return None
        if value.startswith(("http://", "https://", "git@", "git+")):
            result.warnings.append(
                f"{entry_where}: remote source {value!r} is not checked offline"
            )
            return None
        if Path(value).is_absolute():
            result.errors.append(f"{entry_where}: source must be a relative path")
            return None
        for base in (root, marketplace_path.parent):
            candidate = (base / value).resolve()
            if candidate.exists() and candidate.is_dir():
                return candidate
        result.errors.append(
            f"{entry_where}: source path {value!r} does not exist relative to repo root or marketplace directory"
        )
        return None
    if isinstance(source, dict):
        kind = source.get("source")
        if kind == "github":
            repo = source.get("repo")
            if not isinstance(repo, str) or "/" not in repo:
                result.errors.append(f"{entry_where}: github source requires repo 'owner/name'")
            for key in ("ref", "path"):
                if key in source and not isinstance(source[key], str):
                    result.errors.append(f"{entry_where}: github source {key} must be a string")
            sha = source.get("sha")
            if sha is not None and (not isinstance(sha, str) or not SHA_RE.match(sha)):
                result.errors.append(f"{entry_where}: github source sha must be 40 lowercase hex chars")
            result.warnings.append(
                f"{entry_where}: GitHub source is not fetched/validated offline"
            )
            return None
        if kind == "url":
            url = source.get("url")
            if not isinstance(url, str) or not url.startswith(("http://", "https://")):
                result.errors.append(f"{entry_where}: url source requires an http(s) url")
            result.warnings.append(
                f"{entry_where}: URL source is not fetched/validated offline"
            )
            return None
        result.errors.append(
            f"{entry_where}: source.source must be 'github' or 'url' (got {kind!r})"
        )
        return None
    result.errors.append(f"{entry_where}: source must be a string or object")
    return None


def _validate_marketplace(
    path: Path, root: Path, result: ValidationResult
) -> None:
    data = _load_json(path, root, result)
    if data is None:
        return
    where = _rel(root, path)
    name = _require_string(data, "name", where, result, max_length=64)
    if name and not _is_kebab(name):
        result.errors.append(f"{where}: marketplace name {name!r} must be lowercase kebab-case")
    owner = data.get("owner")
    if not isinstance(owner, dict):
        result.errors.append(f"{where}: field 'owner' must be an object")
    else:
        if not isinstance(owner.get("name"), str) or not owner["name"].strip():
            result.errors.append(f"{where}: owner.name is required")
        for key in ("email", "url"):
            if key in owner and not isinstance(owner[key], str):
                result.errors.append(f"{where}: owner.{key} must be a string")
    plugins = data.get("plugins")
    if not isinstance(plugins, list) or not plugins:
        result.errors.append(f"{where}: field 'plugins' must be a non-empty array")
        return
    seen: set[str] = set()
    for index, entry in enumerate(plugins):
        entry_where = f"{where}: plugins[{index}]"
        if not isinstance(entry, dict):
            result.errors.append(f"{entry_where} must be an object")
            continue
        plugin_name = _require_string(entry, "name", entry_where, result, max_length=64)
        if plugin_name:
            if not _is_kebab(plugin_name):
                result.errors.append(
                    f"{entry_where}: plugin name {plugin_name!r} must be lowercase kebab-case"
                )
            if plugin_name in seen:
                result.errors.append(f"{entry_where}: duplicate plugin name {plugin_name!r}")
            seen.add(plugin_name)
        _optional_string(entry, "description", entry_where, result)
        _optional_string(entry, "version", entry_where, result)
        _validate_author(entry, entry_where, result)
        for key in ("homepage", "repository", "license", "category"):
            _optional_string(entry, key, entry_where, result)
        for key in ("keywords", "tags"):
            _string_list(entry, key, entry_where, result)
        if "strict" in entry and not isinstance(entry["strict"], bool):
            result.errors.append(f"{entry_where}: field 'strict' must be a boolean")
        if "source" not in entry:
            result.errors.append(f"{entry_where}: required field 'source' is missing")
            continue
        plugin_dir = _validate_source(
            entry["source"], path, root, result, entry_where=entry_where
        )
        if plugin_dir is not None:
            _validate_plugin_manifest(plugin_dir, plugin_name, root, result)


def _scan_secrets(root: Path, result: ValidationResult) -> None:
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        if any(part in SKIP_DIRS for part in path.parts):
            continue
        if path.suffix.lower() not in TEXT_SUFFIXES:
            continue
        try:
            if path.stat().st_size > 1_000_000:
                continue
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        for label, pattern in SECRET_PATTERNS:
            if pattern.search(text):
                result.errors.append(
                    f"{_rel(root, path)}: potential committed {label}; remove it and rotate the credential"
                )


def validate(root: Path, *, require: bool = False) -> ValidationResult:
    """Validate a marketplace repository rooted at ``root``."""
    root = root.resolve()
    result = ValidationResult()
    marketplace = next(
        (root / name for name in MARKETPLACE_CANDIDATES if (root / name).is_file()),
        None,
    )
    if marketplace is None:
        message = (
            "no marketplace manifest found (looked for "
            + ", ".join(MARKETPLACE_CANDIDATES)
            + "); plugin/marketplace files may not have landed yet"
        )
        if require:
            result.errors.append(message)
        else:
            result.notices.append(message)
    else:
        _validate_marketplace(marketplace, root, result)
    _scan_secrets(root, result)
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Validate a GitHub Copilot plugin marketplace repository (offline)."
    )
    parser.add_argument(
        "--root", type=Path, default=Path.cwd(), help="Repository root (default: cwd)"
    )
    parser.add_argument(
        "--require",
        action="store_true",
        help="Fail when no marketplace manifest exists (default: notice/exit 0)",
    )
    args = parser.parse_args(argv)
    result = validate(args.root, require=args.require)
    for notice in result.notices:
        print(f"notice: {notice}")
    for warning in result.warnings:
        print(f"warning: {warning}")
    for error in result.errors:
        print(f"error: {error}", file=sys.stderr)
    if result.errors:
        print(
            f"marketplace validation FAILED: {len(result.errors)} error(s), "
            f"{len(result.warnings)} warning(s); checked {len(result.checked_files)} file(s)",
            file=sys.stderr,
        )
        return 1
    print(
        f"marketplace validation OK: {len(result.checked_files)} file(s) checked, "
        f"{len(result.warnings)} warning(s)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
