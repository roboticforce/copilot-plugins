---
name: sugar-evidence
description: Record verification evidence, evaluate a gate and export a Change Proof with the Sugar Factory CLI/API when installed.
---

# Sugar evidence and Change Proof

Use this skill when the user wants a change's verification/gate evidence or a
portable Change Proof. This is an **optional** workflow: it requires the
`sugar-factory` CLI/API to be installed and configured. No Sugar evidence MCP
server is started by this plugin; use the existing CLI/API.

## Ground rules

- Use only real commands/tools available in the session. Do not fake a
  VerificationRun, gate result, signature or proof.
- Never print, commit or paste `SUGAR_FACTORY_TOKEN` (or any secret) into chat,
  code, task text or a proof.
- Ask the user for the Sugar URL/tenant/token if they are unclear; do not guess
  credentials or URLs.
- Stick to the change the user named. If you cannot identify the Change Record,
  stop and ask for the id or correlation details.
- Evidence is metadata, not file contents. Do not upload source, prompts, logs or
  customer data as evidence summaries.
- Treat proofs as sensitive metadata (repo names, paths, actors) and verify them
  offline before relying on them.

## Workflow (CLI)

```bash
# Optional setup check (local only)
sugar-factory m3 doctor

# Record evidence for the named change
sugar-factory verify --change-id "$CHANGE_ID" --check tests --status passed \
  --summary "42 tests passed"

# Evaluate the server-side gate (exit 0 only when it passes)
sugar-factory gate --change-id "$CHANGE_ID"

# Download and verify a Change Proof
sugar-factory proof --change-id "$CHANGE_ID" --out change-proof.json
sugar-factory verify-proof --file change-proof.json
```

If the project uses a tenant or URL different from the defaults, the user must
set `SUGAR_FACTORY_URL` / `SUGAR_FACTORY_TENANT` in the environment; the token is
read from `SUGAR_FACTORY_TOKEN` and must stay in the user's secret store.

## What to report back

- Which change id and checks were recorded.
- Whether the gate passed, and the missing/failed evidence if not.
- Where the proof file is and whether its signature/hash verification passed.
- Honest limitations: recorded evidence is self-reported; observed AIBOM is not
  complete; a signed proof is tamper-evidence, not immutability.

## Privacy

`sugar-factory` is an evidence client. It sends only the commands/fields the user
asks for to the configured Sugar API. This plugin has no telemetry and does not
upload evidence in the background.
