# Connectors — the harness bindings

The coding skills (`skills/coding/coding_plan/`,
`skills/coding/coding_implementation/`, `skills/coding/coding_compaction/`)
work against external services through whatever connectors
the agent's harness provides. Each section below is one
harness's binding those skills point at, rendered from its
`harness/<id>/binding.json`; another harness adds its own.

<!-- harness-render:connectors -->
## Grok Bot

- The GitHub connector for read-only access to
  repositories, issues and pull requests; clone, fetch and
  push run through git over SSH, and pull requests are opened
  by the owner.
- Search the connector catalog for other connectors and
  call the Skill tool with a query to find related skills.

## Muse

- The GitHub connector for reading and working with
  repositories, files, issues and pull requests when the
  codebase lives on GitHub.
- Use `muse.connector_search` to find other connectors and
  `muse.skill_search` to find related skills.
- If nothing here fits, look on the web for a maintained API
  or MCP server and set it up with the harness's
  custom-connector setup skill, or build a custom connector.
<!-- /harness-render:connectors -->
