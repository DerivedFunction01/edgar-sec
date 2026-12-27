# Harness bindings

Everything agent-harness-specific in this repo lives in this
folder, so the spec, the docs, and the skills stay generic:
any coding agent — Muse, Cursor, Claude Code, Codex, or
another harness — reads the same spec, docs, and `SKILL.md`
files and substitutes its own tools for the generic
capabilities those files name (read a file, write a file,
edit a file, run a shell command, present a file, offer
tappable next actions). No generic file names one harness's
tools or assumes one harness as the default agent.

A harness's runtime bindings are registrations in the
registry its platform keeps, resolved fail-closed by exact
id — never literals carried in tracked code.

## Contents

- `capabilities.json` — the capability vocabulary: every
  capability a generic file may name, its label, and
  whether a binding must cover it.
- `<id>/binding.json` — one harness's binding: how it
  performs each capability (a tool, a markup form, a
  convention, or none with a fallback), the tokens that
  identify it, its skill metadata format, and its
  connector notes.
- `connector-setup.md` — consuming the harness connector:
  the tool contract, caller registration, and the token
  discipline. The connector's CLI client is `connector/`.
- `connectors.md` — the connector and skill-discovery
  bindings the coding skills point at: which connectors
  each harness's agent finds, and how it finds more.

## Adding a harness

Create `harness/<id>/binding.json` against the vocabulary,
run `python3 tools/render_harness.py --apply` to regenerate
the sections below and `connectors.md`, then run the gate:
it validates every binding, flags the binding's tokens in
generic skills and docs, and fails when a rendered section
drifts from its binding. `python3 tools/install_skills.py
--harness <id>` emits the skills in the harness's own
metadata format into an untracked folder.

<!-- harness-render:bindings -->
## The Grok Bot binding

Where a generic file names a capability, a Grok Bot agent uses:

| Generic capability | Grok Bot tool |
| --- | --- |
| Read a file | `Read` |
| Write a new file | `writeFile` |
| Edit a file in place | none (fallback: read the file, then rewrite the whole file with the write tool) |
| Run a shell command | `Shell` |
| Present a file in chat | a file attachment or a Page (fallback: a labeled link to the file) |
| Offer tappable next actions | a question card (fallback: numbered options in prose) |
| Find a connector | the connector catalog, through plugin search |
| Find a skill | the Skill tool, called with a query |
| Ask the owner to approve a hard-stop action | an approval card, raised by the call that needs it |
| Run work on a schedule or trigger | a routine |
| Start a background agent | a background subagent |
| Reach the remote repository | git over SSH on port 443; no gh CLI (fallback: hand the branch to the owner to open the pull request) |
| Validate and track plans | none (fallback: validate plan sentinels by hand against the plan skill's list) |
| Run the keeper bootstrap | the keeper routine set declared in `harness/<id>/keeper/` |

## The Muse binding

Where a generic file names a capability, a Muse agent uses:

| Generic capability | Muse tool |
| --- | --- |
| Read a file | `muse.read` |
| Write a new file | `muse.write` |
| Edit a file in place | `muse.edit` |
| Run a shell command | `muse.exec` |
| Present a file in chat | an attachment line: `![<name>](sandbox://workspace/<path>)` |
| Offer tappable next actions | `muse.create_options` |
| Find a connector | `muse.connector_search` |
| Find a skill | `muse.skill_search` |
| Run the keeper bootstrap | a hosted hook running the keeper poller every 120 s |
<!-- /harness-render:bindings -->
