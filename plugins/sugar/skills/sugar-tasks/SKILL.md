---
name: sugar-tasks
description: Use the local Sugar task-queue MCP tools to find, claim and update work items without leaving the project.
---

# Sugar tasks

Use this skill when the user asks you to find work, claim a task, or update task
status and the **Sugar tasks MCP server** is available in this session
(`sugar mcp tasks`).

## Ground rules

- Work only through tools actually exposed by the Sugar tasks MCP server. Do not
  invent tool names, task ids, queue states or results.
- Do not claim/update a task unless the user asked for that action (or confirmed
  a plan that includes it).
- Tasks and memory are **local-first**: the MCP server runs on the user's machine
  over stdio. Do not send task data to external services.
- Never put secrets, credentials, customer data or raw prompts into task text.
- If the tools are unavailable, say so and point the user at
  `sugar-factory m3 doctor` (or `sugar mcp tasks --help`) instead of guessing.

## Workflow

1. List or search the queue with the server's read/list tool.
2. Summarize candidates and ask the user which one to take if it is not obvious.
3. Claim the chosen task with the server's claim/update tool.
4. Do the work in the repository; keep changes small and reviewable.
5. Update the task status/notes with a short, factual summary and the evidence you
   produced (tests run, files changed).
6. If the task is blocked, record the blocker rather than silently marking it done.

## Privacy

Task content stays in the local Sugar queue. Do not mirror it to a remote service
or include it in an evidence export unless the user explicitly asks.
