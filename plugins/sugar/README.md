# Sugar plugin for GitHub Copilot

Local-first tasks, project memory and change-evidence workflows for the GitHub
Copilot app.

## What it provides

- **Sugar tasks MCP server** (`sugar mcp tasks`) — find, claim and update work
  items in the local Sugar task queue.
- **Sugar memory MCP server** (`sugar mcp memory`) — work with local project
  memory.
- **Skills**:
  - `sugar-tasks` — safe task claim/update workflow via the MCP tools.
  - `sugar-evidence` — optional verification/gate/Change Proof workflow using the
    existing `sugar-factory` CLI/API (no fake tools and no evidence MCP server).

## Requirements

- [Sugar](https://github.com/roboticforce/sugar) (AGPL-3.0 open-source) installed
  and available as `sugar` on `PATH` with MCP support.
- Optional: `sugar-factory` for evidence/gate/proof workflows, configured with
  your own URL/token.
- A project initialized for Sugar (`.sugar`) if you want task/memory tools.

Check the local setup with:

```bash
sugar-factory m3 doctor
```

## Install

Add the marketplace repository URL in the GitHub Copilot app's plugin
marketplace settings:

```text
https://github.com/roboticforce/copilot-plugins
```

Then install the **sugar** plugin from the marketplace. The MCP servers start
locally over stdio when the plugin is used; no remote Sugar service or credential
is bundled.

> Marketplace/UI wording can change between Copilot releases. If the app does not
> show an "add marketplace" option in your version, use the Copilot plugin
> documentation for your client; the repository layout here is the marketplace
> contract (`marketplace.json` → `plugins/sugar/`).

## Privacy

- **No telemetry.** This plugin contains no analytics, tracking or background
  upload.
- Tasks/memory MCP servers are local stdio processes. Their data stays on the
  user's machine.
- Evidence is sent only when the user explicitly runs `sugar-factory` commands,
  to the Sugar API URL they configure.
- No tokens, credentials or secrets are included in this plugin or marketplace.
  `SUGAR_FACTORY_TOKEN` is read from the user's environment for evidence commands.
- Review skills before use; prompts/task text/evidence summaries should contain no
  secrets or customer data.

## Support and limitations

- This is a community/experimental integration, not a GitHub or Microsoft
  endorsement, certification or partnership.
- It does not install Sugar, provide hosted tasks/memory, or verify that the
  underlying agent work is correct.
- It does not make an evidence claim by itself; the optional `sugar-evidence`
  skill only uses the user's configured Sugar Factory CLI/API.
- Report plugin/marketplace issues at
  <https://github.com/roboticforce/copilot-plugins/issues>.

## License

The Sugar project is dual-licensed: AGPL-3.0 for open-source use and a commercial
license for proprietary/commercial use. This marketplace/plugin content is
published for use with Sugar; see the Sugar repository for the authoritative
license terms. No paid or commercial offer is included here.
