# Sugar Copilot plugins

A public GitHub Copilot plugin marketplace for **Sugar** — local-first tasks,
project memory and portable change evidence.

This repository is a plugin marketplace, not a hosted service. It contains no
telemetry, no credentials and no paid content.

## Documentation

- [Install in the GitHub Copilot app](docs/install-copilot-app.md) — Customize →
  Plugins/MCP → add this marketplace → install Sugar; repository
  `.github/copilot/settings.json` defaults; MCP provisioning; refresh and
  troubleshooting.
- [Submission and discoverability](docs/submission.md) — plugin marketplace
  checks, GitHub MCP Registry, GitHub Marketplace/Copilot curation (not
  self-serve), publisher verification, screenshots/security, update process.
- [Marketplace/plugin schema reference](https://docs.github.com/en/copilot/reference/plugin-and-marketplace-reference)
  (GitHub docs).

## Install in GitHub Copilot

1. Add this repository as a marketplace in the GitHub Copilot app's plugin
   marketplace settings:

   ```text
   https://github.com/roboticforce/copilot-plugins
   ```

2. Install the **sugar** plugin from the marketplace.
3. Make sure the open-source [Sugar](https://github.com/roboticforce/sugar) CLI
   is installed and on `PATH` (`sugar mcp tasks` / `sugar mcp memory` must work).
   Optionally install `sugar-factory` for the evidence workflow.
4. Check the local setup:

   ```bash
   sugar-factory m3 doctor
   ```

> Copilot app marketplace UI/wording can change between releases. If your
> version does not expose an "add marketplace" option, follow that client's
> plugin documentation; the repository contract is the catalogue below.

## Marketplace catalogue

- `marketplace.json` — marketplace metadata (`name: sugar`, owner
  **RoboticForce**) and the `sugar` plugin entry (`source: ./plugins/sugar`,
  version `0.1.0`).
- `plugins/sugar/plugin.json` — Agent Plugins 1.0.0 plugin manifest.
- `plugins/sugar/mcp.json` — two local STDIO MCP servers:
  - `sugar-tasks` → `sugar mcp tasks`
  - `sugar-memory` → `sugar mcp memory`
- `plugins/sugar/skills/sugar-tasks/SKILL.md` — claim/update Sugar tasks using
  the tools actually exposed by the task MCP server.
- `plugins/sugar/skills/sugar-evidence/SKILL.md` — optional verification, gate
  and Change Proof workflow using the existing `sugar-factory` CLI/API.
- `plugins/sugar/README.md` — plugin install, use, privacy and limitations.

## What Sugar is

Sugar is an open-source, local-first agent framework with a task queue and
project memory. The MCP servers in this plugin are **local stdio processes** run
by the user's Copilot client; they are not remote services. See
[Sugar](https://github.com/roboticforce/sugar) for installation and license
terms.

The optional `sugar-factory` evidence tooling records verification evidence and
exports signed Change Proofs against a Sugar Factory API the user configures. It
is **not** bundled by this plugin, and the evidence skill never invents tools,
evidence or proofs.

## Privacy

- **No telemetry.** This marketplace and plugin contain no analytics, tracking,
  phone-home or background uploads.
- Tasks/memory data stays with the local MCP server on the user's machine.
- Evidence is sent only when the user explicitly runs `sugar-factory` commands
  against their own configured API.
- No credentials, tokens or secrets are included. Evidence commands read
  `SUGAR_FACTORY_TOKEN` from the user's environment/secret store; never paste it
  into prompts, task text, code or proofs.
- Skills instruct the agent to avoid putting secrets, customer data or raw
  prompts into task/evidence fields.

## Support

- Plugin/marketplace issues:
  <https://github.com/roboticforce/copilot-plugins/issues>
- Sugar project:
  <https://github.com/roboticforce/sugar>

## Limitations

- This is an experimental, community-style integration. It is not a GitHub or
  Microsoft endorsement, certification, partnership or supported product.
- It does not install Sugar, host tasks/memory, or make an agent's work correct.
- It does not provide a remote evidence service, telemetry pipeline or automatic
  upload.
- MCP tool availability and the exact skills/marketplace behaviour depend on the
  user's Copilot client version and local Sugar install.
- Sugar's AGPL-3.0/commercial dual license applies to Sugar; this public
  marketplace/plugin content contains no commercial offer or paid content.

## Marketplace vs MCP Registry

The plugin marketplace (this repository: `marketplace.json` + plugin manifests)
and the GitHub MCP Registry (server listings) are separate surfaces. They can
complement each other; this repository does not claim a registry listing,
GitHub Marketplace listing, curation or partnership. See
[docs/submission.md](docs/submission.md).

## Validate the manifests

The repository includes two dependency-free validators and CI checks:

```bash
# Presentation/structural validator for the concrete plugin manifests:
python scripts/validate.py

# General offline marketplace/plugin/skill/MCP validator + secret scan:
python -m unittest discover -s tests -v   # validator unit tests
python scripts/validate_marketplace.py

# Fail (instead of notice/exit 0) if a marketplace manifest is missing:
python scripts/validate_marketplace.py --require
```

`scripts/validate.py` checks the concrete marketplace/plugin JSON, required
paths, MCP server commands and skill frontmatter. `scripts/validate_marketplace.py`
validates Copilot-recognized marketplace/plugin locations, local sources,
skills/MCP entries and obvious committed secrets. CI
(`.github/workflows/validate.yml`) runs both validators and their tests; no
network access is performed by validation.

## License

Marketplace/plugin content in this repository is published for use with Sugar.
Sugar itself is dual-licensed: AGPL-3.0 for open-source use and a commercial
license for proprietary/commercial use; see the
[Sugar repository](https://github.com/roboticforce/sugar) for authoritative terms.
