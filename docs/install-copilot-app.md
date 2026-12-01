# Install the Sugar plugin in the GitHub Copilot app

*Status: installation guide. The marketplace and plugin manifests are validated
in this repository (`marketplace.json` name `sugar`, plugin name `sugar`). The
GitHub Copilot app is a GitHub product and is not affiliated with or endorsed by
Sugar/Factory beyond using its documented plugin mechanism; app UI labels and
support can change by version.*

Related: [`submission.md`](submission.md),
[GitHub Copilot plugin/marketplace reference](https://docs.github.com/en/copilot/reference/plugin-and-marketplace-reference),
[Customize the GitHub Copilot app](https://docs.github.com/en/copilot/how-tos/github-copilot-app/customize-github-copilot-app),
[Copilot CLI plugin reference](https://docs.github.com/en/copilot/reference/copilot-cli-reference/cli-plugin-reference).

## What you are installing

Sugar's Copilot plugin packages Sugar's local-first task, memory and change-
evidence workflows for the GitHub Copilot app. The current plugin adds:

- **Two local stdio MCP servers** declared in `plugins/sugar/mcp.json`:
  - `sugar-tasks` → `sugar mcp tasks` — local task queue tools;
  - `sugar-memory` → `sugar mcp memory` — local project memory tools.
- **Skills** under `plugins/sugar/skills/`:
  - `sugar-tasks` — safe task claim/update workflow using the actual task MCP
    tools;
  - `sugar-evidence` — optional verification/gate/Change Proof flow using the
    user's own `sugar-factory` CLI/API (no invented tools or evidence).
- No hooks/remote MCP servers are bundled in v0.1.0.

The exact component list is data, not marketing: read `marketplace.json`,
`plugins/sugar/plugin.json`, `plugins/sugar/mcp.json` and `plugins/sugar/skills/`.
The plugin is not a hosted service; it runs from your machine/Copilot app and
follows the app's permission prompts.

## Prerequisites

- GitHub Copilot app with plugin/marketplace support (update to a current
  release; the Customize tab and plugin marketplace UI roll out by version).
- Access to the plugin marketplace repository (currently
  `https://github.com/roboticforce/copilot-plugins`; it must be public for the
  app to fetch the marketplace without extra credentials).
- The open-source [Sugar](https://github.com/roboticforce/sugar) CLI installed
  and available as `sugar` on `PATH`, with MCP support. Verify:
  ```bash
  sugar mcp tasks --help   # or start it; the plugin uses stdio
  sugar mcp memory --help
  ```
  The plugin does **not** bundle Sugar or install it for you.
- Optional: `sugar-factory` for the evidence/gate/proof skill, configured with
  your own API URL/token in the environment (not in the plugin).
- Optional: a trusted repository where you can set repository defaults
  (`.github/copilot/settings.json`).

## Install from the Copilot app UI

1. **Open Customize.** In the GitHub Copilot app sidebar, select **Customize**.
   This tab discovers/manages MCP servers, plugins, skills and other
   customizations in one place.
2. **Open Plugins/MCP.** Find the plugins section (the marketplace dropdown/
   settings control is next to it, depending on app version).
3. **Add the marketplace.** Choose **Add marketplace** (or the marketplace
   settings control next to the dropdown) and enter the repository URL:
   ```text
   https://github.com/roboticforce/copilot-plugins
   ```
   The marketplace's own `name` from `marketplace.json` becomes its registration
   key. Approve the app's trust prompt for the marketplace.
4. **Find Sugar.** Browse the marketplace and select the Sugar plugin. Review the
   components/permissions shown by the app (skills, MCP server, any hooks/agents)
   before installing.
5. **Install and enable.** Install the plugin; if the app asks to enable its
   components/MCP server, approve the components you intend to use.
6. **Let the MCP servers provision.** The plugin's `mcp.json` declares two local
   stdio servers (`sugar mcp tasks`, `sugar mcp memory`). The app can start them
   automatically. If prompted:
   - allow the MCP server/trust prompt;
   - ensure `sugar` is on `PATH` (the app's environment for local MCP servers may
     differ from your interactive shell);
   - if your app version does not auto-start them, add MCP servers manually using
     the `command`/`args` values from `mcp.json` (no env/credentials are
     embedded).
7. **Restart/refresh** (see below) and verify the plugin/MCP/skills appear.

> The app-side Customize installation is per user/device. It is separate from
> the repository `enabledPlugins` defaults described later.

## Repository defaults (optional, for trusted repos)

For teams that want a repo to default to the marketplace/plugin, commit a
`.github/copilot/settings.json` file. Repository plugin defaults are only read
from trusted repositories; treat this file as code because enabling a plugin can
load hooks/MCP servers.

Confirm the real names from `marketplace.json` (`name`) and `plugin.json`
(`name`) and replace the placeholders. Example:

```json
{
  "extraKnownMarketplaces": {
    "<MARKETPLACE-NAME>": {
      "repo": "roboticforce/copilot-plugins"
    }
  },
  "enabledPlugins": {
    "<PLUGIN-NAME>@<MARKETPLACE-NAME>": true
  }
}
```

For this repository the actual names are marketplace `sugar` and plugin
`sugar`, so the concrete file is:

```json
{
  "extraKnownMarketplaces": {
    "sugar": {
      "repo": "roboticforce/copilot-plugins"
    }
  },
  "enabledPlugins": {
    "sugar@sugar": true
  }
}
```

Notes:

- Repository defaults are **not** the same as the app Customize installation;
  the cloud agent reads the committed file, while the app's Customize UI can be
  used interactively.
- Turning off a repository default can require an explicit repository-local
  override depending on organization/managed policy; managed requirements win.
- Do not enable a plugin/MCP server from an untrusted repo. Review its
  `plugin.json`, `mcp.json`, skills and hooks first.

## Restart / refresh after installing

Use whichever applies to your surface:

- **Copilot app**: reload the app window / restart the app, then re-open
  **Customize** to confirm the plugin and MCP server are enabled.
- **Copilot CLI**: run `/restart` (or start a new session); refresh marketplaces
  with:
  ```bash
  copilot plugin marketplace update
  copilot plugin marketplace browse <MARKETPLACE-NAME>
  copilot plugin list
  ```
  (Use `copilot plugin marketplace refresh` if your CLI version documents the
  alias.)
- If a marketplace catalog changed upstream, refresh it and re-check the plugin.

## Verify the installation

- **Customize tab** shows the marketplace and Sugar plugin installed/enabled.
- **CLI** (if using Copilot CLI):
  ```bash
  copilot plugin marketplace list
  copilot plugin list
  copilot plugin list --json
  ```
  The plugin row should include the marketplace name and enabled state.
- **MCP dashboard/tools**: `sugar-tasks` and `sugar-memory` appear under the
  app's MCP tools; try a benign/read task/memory action (for example list tasks)
  before allowing a claim/update action.
- **Skills**: `sugar-tasks` and `sugar-evidence` appear in the app's skill/
  command discovery; invoke one with the app's normal skill UI.
- **Local-first/privacy**: tasks/memory use local stdio servers; the plugin
  bundles no telemetry or credentials. Evidence commands only run when you
  explicitly use the evidence skill against your configured Sugar Factory API.

## Troubleshooting

| Symptom | Check / fix |
|---|---|
| Marketplace cannot be added | Use the public HTTPS repository URL; private repos require the app/GitHub credentials flow. Check the repo's `marketplace.json` is valid: `python scripts/validate_marketplace.py`. |
| Marketplace added, no Sugar plugin shown | Refresh the marketplace (`copilot plugin marketplace update` or app refresh). Confirm `plugins[]` in `marketplace.json` includes Sugar and its `source` path exists. |
| Plugin installs but no MCP tools | Confirm `plugins/sugar/mcp.json` declares `sugar-tasks`/`sugar-memory`; check the app's MCP/trust prompt and logs. |
| MCP server exits/restarts (`command not found`/Sugar missing) | `sugar` must be on `PATH` for the app's local MCP environment. Install [Sugar](https://github.com/roboticforce/sugar) and run `sugar mcp tasks` / `sugar mcp memory` manually; then restart the app. |
| Evidence skill cannot reach Sugar Factory | Configure the user's own `sugar-factory` URL/token outside the plugin; the plugin bundles no endpoint or secret. Never paste tokens into prompts/issues. |
| Repo defaults not applied | Confirm the repo is trusted, the file path is `.github/copilot/settings.json`, names match `marketplace.json`/`plugin.json`, and no organization/managed policy overrides it. |
| Plugin appears disabled | Enable it in Customize or with `copilot plugin enable <name>`; a repository/managed overlay may control it. |
| Updated plugin not showing | Refresh marketplace catalog and update the plugin (`/plugin marketplace update`, `copilot plugin update <name>`); restart the app/session. |
| Permissions/security concern | Disable/uninstall the plugin, revoke any tokens used by the MCP server, and review the manifest. Report security issues through the process in [`submission.md`](submission.md). |

## Marketplace plugin vs MCP Registry listing

These are **separate surfaces**:

- **Copilot plugin marketplace** (this repo): a `marketplace.json` plus plugin
  manifests that the app/CLI can add and install, including skills/MCP config.
- **GitHub MCP Registry** (if the plugin's MCP server is also published there):
  a registry listing/install path for the MCP server itself, with its own
  metadata and review requirements.

A plugin marketplace listing does **not** create an MCP Registry listing, and a
registry listing does not add the plugin marketplace. Both can complement each
other; neither is guaranteed or self-serve on all surfaces. See
[`submission.md`](submission.md).

## Security and no-overclaim notes

- Review the plugin's skills/hooks/MCP config before enabling; plugins can run
  code locally. Use the app's trust/approval prompts and least-privilege
  credentials.
- Never commit tokens, keys or customer data to the marketplace repo; the
  validator rejects obvious secrets but is not a full secret scanner.
- Sugar is not affiliated with, endorsed by or certified by GitHub/Microsoft.
  Copilot app availability and marketplace curation are GitHub decisions; this
  guide documents the documented plugin mechanism, not a partnership claim.
- There is no guaranteed listing, support SLA or compatibility across every app
  version. Check the app's current documentation and the repository validator
  output.
