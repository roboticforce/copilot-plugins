# Submission and discoverability checklist

*Status: publishing checklist. Marketplace discovery, the GitHub MCP Registry,
GitHub Marketplace, and Copilot curation are separate GitHub surfaces with
their own review processes. Nothing here guarantees a listing, review outcome,
endorsement or partnership.*

Related: [`install-copilot-app.md`](install-copilot-app.md),
[GitHub Copilot plugin/marketplace reference](https://docs.github.com/en/copilot/reference/plugin-and-marketplace-reference),
[GitHub MCP Registry documentation](https://docs.github.com/en/copilot),
[GitHub Marketplace](https://docs.github.com/en/apps/github-marketplace).

## Surfaces at a glance

| Surface | What it is | Who controls it | Self-serve? |
|---|---|---|---|
| **This plugin marketplace** | A public repo with `marketplace.json` + plugin dirs; users add the repo URL in the Copilot app/CLI. | Repository owners (this repo) | Yes—publish a valid, public, validated repo. |
| **GitHub Copilot app/CLI discovery** | The app/CLI lists a registered marketplace's plugins after users add it (or after repo defaults). | Users/admins add marketplaces; GitHub controls app behavior. | Indirect—publish a valid marketplace and docs. |
| **GitHub MCP Registry** | A registry for MCP servers, if the plugin ships/publishes an MCP server. | GitHub registry process | Per GitHub's current process; review required. |
| **GitHub Marketplace / Copilot curation or partnership** | Featured/curated/marketplace placement or partnership. | GitHub (business/product review) | **No—request/curation only.** |
| **Publisher verification / org trust** | Verified publisher/domain signals used by GitHub surfaces. | GitHub/organization settings | Organization verification process; no automatic grant. |

A Copilot plugin marketplace listing is **not** an MCP Registry listing, GitHub
Marketplace listing, Copilot curation, or partnership. Submitting to one does not
imply the others.

## Pre-submission validation (required)

Run from the repository root before every release/submission:

```bash
python scripts/validate.py              # concrete marketplace/plugin checks
python -m unittest discover -s tests -v # general validator unit tests
python scripts/validate_marketplace.py  # general offline validator
```

`scripts/validate.py` checks the concrete `marketplace.json`/`plugin.json`, MCP
commands and skill frontmatter. `scripts/validate_marketplace.py` parses a
Copilot-recognized marketplace location, plugin manifests, `mcp.json`,
referenced `SKILL.md` files and source paths, and checks for obvious committed
secrets. CI runs both plus the tests. Both are offline by design and are
structural checks, not a security review. Current repository names are
marketplace `sugar`, plugin `sugar` (`sugar@sugar` for repository defaults).

## A. Plugin marketplace discoverability

- [ ] Repository is **public** (or documented access path) and has a clear
      README with install links.
- [ ] `marketplace.json` exists at a Copilot-recognized path (`marketplace.json`
      or `.github/plugin/marketplace.json`; validator also checks the other
      documented locations).
- [ ] Marketplace `name` is kebab-case/≤64 chars; `owner.name` is present;
      `plugins` is non-empty.
- [ ] Each plugin entry has a kebab-case `name`, a valid `source` (local relative
      path or GitHub/URL source), and a `description`.
- [ ] Local plugin source resolves to a directory with a valid `plugin.json`
      (`name` required; version/description/author recommended).
- [ ] Optional components are present and valid: `skills/*/SKILL.md`, `mcp.json`
      (or `.mcp.json`) with working `command`/`url`, hooks/agents/commands paths.
- [ ] Agent Plugins schemas (if used) are recognized; `mcp.json` schema matches
      the plugin `$schema`.
- [ ] MCP server has a clear runtime/install requirement, no secrets in env
      values, and least-privilege defaults.
- [ ] CI workflow passes (`validate.yml`) on the default branch.
- [ ] Semantic version(s) and release tags exist; source refs/SHAs are pinned for
      reproducible installs when possible.
- [ ] Screenshots/GIFs are current, owned/attributed, and show the actual app
      flow (no misleading mockups).
- [ ] README covers what the plugin does, permissions/network behavior, local
      prerequisites, uninstall/disable, support and limitations.
- [ ] License is present and compatible with redistribution of all bundled
      content.
- [ ] Security/privacy statements are honest (see section D).

## B. GitHub MCP Registry (only if shipping an MCP server)

The plugin's MCP server can be listed in the GitHub MCP Registry independently.
Follow GitHub's current registry documentation for exact metadata/package
requirements; a pre-submission checklist:

- [ ] Publishable MCP server package/artifact with a stable install command and
      version (e.g. published npm/PyPI/container package, if supported).
- [ ] MCP server metadata: display name, description, repository, license,
      publisher, transport types, tools/resources/prompts, auth requirements.
- [ ] Verified publisher/ownership for the registry listing (organization/domain
      ownership) if required by the registry.
- [ ] Security review package: source links, dependency/SBOM info, no embedded
      secrets, least-privilege scopes, vulnerability contact.
- [ ] Clear local setup (env vars, config, runtime) and test evidence that the
      server starts and responds.
- [ ] Registry submission/PR per the current GitHub process; respond to review;
      keep listing updated.
- [ ] Confirm whether the registry listing is separate from the Copilot plugin
      marketplace (it is) and link both docs appropriately.

Do not claim a registry listing until it is actually approved/published.

## C. GitHub Marketplace / Copilot curation / partnership

This is **not self-serve**. Do not promise or claim featured/curated placement.

- [ ] Identify the appropriate GitHub business/product contact or partner
      channel; make a concise request with the problem, user value, install path,
      security posture and pilot evidence.
- [ ] Prepare a reviewer packet: one-page overview, demo link (local/offline
      where possible), screenshots, architecture/data-flow diagram, permissions,
      security/privacy docs, support plan, known limitations.
- [ ] Be explicit about what is not done: no certification, no guaranteed
      listing, no endorsement, no partnership unless separately agreed in
      writing.
- [ ] If accepted, follow GitHub's listing requirements (branding, support,
      pricing/billing rules where applicable—do not invent pricing content).
- [ ] Track the decision and renewal/update obligations; do not imply ongoing
      curation.

## D. Publisher verification, security and trust

- [ ] Organization/domain ownership is verified for the publishing entity where
      GitHub requires it.
- [ ] Repository has a `SECURITY.md` with a private vulnerability-reporting
      path; no public issue requirement for vulnerabilities.
- [ ] MFA/2FA is enforced on maintainers/publishers; least-privilege GitHub App/
      tokens; no long-lived secrets in CI.
- [ ] Supply-chain hygiene: pinned dependencies/actions, dependency update
      policy, release checksums/signing where supported, reproducible builds.
- [ ] Secret scanning/validator in CI; no real tokens/keys/customer data in the
      repo, examples or screenshots.
- [ ] MCP server tool descriptions are accurate; destructive/write tools are
      opt-in and clearly labeled; no hidden network exfiltration.
- [ ] Telemetry/privacy disclosure: what the plugin/MCP server sends where; local
      vs remote; opt-in/out; retention.
- [ ] Support/contact and deprecation policy documented.

## E. Screenshots, README and security materials

- [ ] README top explains the user problem, prerequisites, install command and
      where to get help.
- [ ] Screenshots are current, legible, attributed and include alt text.
- [ ] No customer names/logos/data without written permission; no misleading
      comparative claims.
- [ ] Security docs cover auth, data flow, permissions, secrets, MCP runtime and
      uninstall/cleanup.
- [ ] Example config uses placeholders only; validator catches obvious tokens.
- [ ] Links checked from README/docs; CI validates marketplace files.

## F. Update and release process

- [ ] SemVer plugin versions; changelog; tag releases; never rewrite published
      versions.
- [ ] Marketplace catalog refreshed after publish:
      `copilot plugin marketplace update` (or app refresh).
- [ ] Users can update via the app/CLI (`copilot plugin update <name>`,
      `/plugin marketplace update`); users may pin marketplace source refs/SHAs
      for reproducibility.
- [ ] Rollback path: keep previous release installable; document breaking
      changes/deprecations; do not silently remove components.
- [ ] Re-run validator/tests on every change; keep `main` green.

## G. What not to claim

- Do **not** claim “official”, “certified”, “approved by GitHub/Microsoft”,
  “featured”, “partner”, or “guaranteed listing” without written confirmation.
- Do **not** claim the plugin is a hosted service, provides compliance/SOC2/
  FedRAMP/ISO certification, or replaces Copilot governance/security controls.
- Do **not** claim the MCP Registry or GitHub Marketplace listing exists before
  it is publicly verifiable; a merged marketplace repo PR is not curation.
- Do **not** publish pricing/paid-plan strategy or imply GitHub pricing terms for
  a listing.
- Do **not** hide local code execution/MCP permissions in screenshots or docs.

## Submission record template

```text
Plugin/marketplace: <name> @ <repo> (commit <sha>)
Version: <semver> / tag <tag>
Validator: python scripts/validate_marketplace.py → OK (date)
CI: <workflow run URL/status>
Install path: <Copilot app steps/docs link>
MCP Registry: not submitted / submitted <date> / status <pending|listed|rejected>
GitHub Marketplace/curation: not requested / requested <date> / status
Publisher verification: org <name> verified <date> / pending / not applicable
Security review: <internal/external link, date, open items>
Screenshots/README: <links, last updated>
Known limitations: <link>
Decision/next action: <owner, date>
```
