# MCP (Model Context Protocol) Configuration

> MCP is king. This document tracks every MCP server, tool, and integration in the project.
> Fill this out alongside architecture.md — MCPs shape what's possible.

## Why MCP Matters for This Project
<!-- How does MCP enable or accelerate what we're building? -->

This project involves multiple external services (meeting platforms, email, LLMs, databases) and complex orchestration. MCP servers allow our AI coding assistant to:
- Directly read/write project files for rapid development
- Query the database during debugging without manual SQL
- Test browser-based meeting join flows via Playwright MCP
- Manage the GitHub repo (PRs, issues) without leaving the AI session
- Potentially prototype email sending and webhook flows directly

By configuring MCP early, every future AI session starts with full tool access — no re-explaining, no context loss.

## MCP Servers in Use

### File System MCP
- **Source:** Built-in (VS Code + githubcopilot)
- **Purpose:** Read and write project files directly during development
- **Tools Exposed:** File read, file write, directory listing, file search
- **Auth Required:** No
- **Config Snippet:**
```json
{
  "mcpServers": {
    "filesystem": {
      "command": "npx",
      "args": ["-y", "@modelcontextprotocol/server-filesystem", "d:/meeting-notes-pixelandpunch"]
    }
  }
}
```
- **Notes:** Restrict to project directory only. Do not expose system-wide file access.

### [TBD] GitHub MCP
- **Source:** `@modelcontextprotocol/server-github`
- **Purpose:** Manage repo, create PRs, manage issues from AI sessions
- **Tools Exposed:** Create/read/update issues, PRs, branches, file contents
- **Auth Required:** Yes — GitHub Personal Access Token
- **Config Snippet:**
```json
{
  "mcpServers": {
    "github": {
      "command": "npx",
      "args": ["-y", "@modelcontextprotocol/server-github"],
      "env": {
        "GITHUB_PERSONAL_ACCESS_TOKEN": "your-token-here"
      }
    }
  }
}
```
- **Notes:** [TBD] — Set up when repo is created

### [TBD] Database MCP (PostgreSQL)
- **Source:** `@modelcontextprotocol/server-postgres`
- **Purpose:** Query meeting records, transcripts, and notes directly during development and debugging
- **Tools Exposed:** SQL query execution, schema inspection
- **Auth Required:** Yes — Database connection string
- **Config Snippet:**
```json
{
  "mcpServers": {
    "postgres": {
      "command": "npx",
      "args": ["-y", "@modelcontextprotocol/server-postgres"],
      "env": {
        "DATABASE_URL": "postgresql://user:pass@localhost:5432/meeting_notes"
      }
    }
  }
}
```
- **Notes:** [TBD] — Set up after database is provisioned. Use read-only credentials during development.

### [TBD] Browser MCP (Playwright)
- **Source:** `@anthropic/mcp-server-playwright` or similar
- **Purpose:** Test meeting join flows, debug frontend, automate browser interactions
- **Tools Exposed:** Navigate, click, type, screenshot, evaluate JS
- **Auth Required:** No
- **Config Snippet:**
```json
{
  "mcpServers": {
    "playwright": {
      "command": "npx",
      "args": ["-y", "@anthropic/mcp-server-playwright"]
    }
  }
}
```
- **Notes:** [TBD] — Useful for testing Google Meet bot join flow

---

## MCP Wishlist
<!-- MCPs we want but haven't set up yet -->

| Server | What it would unlock | Priority |
|--------|---------------------|----------|
| Email/SMTP MCP | Test email sending directly from AI sessions | Medium |
| Whisper MCP | Run transcription tasks from AI session for debugging | Low |
| OpenClaw MCP | Connect to OpenClaw for future sub-agent orchestration | Low (v2) |
| Zoom API MCP | Directly manage Zoom bot from AI sessions | Medium |
| Web Search MCP | Research APIs, libraries, and solutions during build | Medium |

---

## MCP Prompt Patterns
<!-- Prompts that work well with our MCP setup -->

**Pattern: [TBD]**
> To be filled as we discover effective prompts during the build process.

When to use: [TBD]

---

## MCP Debugging Notes
<!-- Issues encountered and how they were resolved -->

- [TBD] — No issues yet. Log here as they arise.
