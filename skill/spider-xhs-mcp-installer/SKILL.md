---
name: spider-xhs-mcp-installer
description: Install and configure the spider-xhs-mcp Xiaohongshu/小红书 MCP server from GitHub for the current agent/client. Use when the user wants to install spider-xhs-mcp, xhs-mcp, Xiaohongshu MCP, RedNote MCP, or wants a one-shot setup that clones the repo, installs dependencies, configures MCP, installs the companion skill, and verifies search_xhs/fetch_ai_news/note_url.
---

# Spider XHS MCP Installer

Install the Spider XHS MCP server for the current user. Act like an installer: do the safe steps yourself, ask only for the missing private cookie/config decisions.

Repository:

`https://github.com/lifujie1992-wq/spider-xhs-mcp`

## What this installs

- MCP server: `spider-xhs-mcp`
- Tools: `search_xhs`, `fetch_ai_news`, `note_url`
- Optional companion skill: `skill/spider-xhs-mcp`

## Safety rules

- Never ask the user to paste cookies into chat if there is a safer local-file option.
- Never upload, print, commit, or expose `.env` or `COOKIES`.
- Ensure `.env` is gitignored.
- Do not run high-volume scraping tests; use a tiny smoke test (`limit=2` or `3`).
- If configuring an external client is destructive or unclear, show the config block and ask before editing.

## Install workflow

### 1. Choose install directory

Default locations, in order:

1. If user specified a path, use it.
2. Otherwise use `~/spider-xhs-mcp`.
3. If it already exists, inspect it; if it is the same repo, pull latest. If unrelated, ask before changing it.

Commands pattern:

```bash
git clone https://github.com/lifujie1992-wq/spider-xhs-mcp ~/spider-xhs-mcp
cd ~/spider-xhs-mcp
```

### 2. Install dependencies

```bash
npm install
python3 -m pip install -r requirements.txt
npm run check
```

If Playwright browser is missing and Chrome is unavailable:

```bash
python3 -m playwright install chromium
```

### 3. Create local `.env`

Copy template:

```bash
cp .env.example .env
```

Then help the user put their own Xiaohongshu cookies into `.env`:

```env
COOKIES=...
```

Preferred guidance:

- Ask the user to open Xiaohongshu web while logged in.
- Open browser DevTools → Network → any request to `xiaohongshu.com` → Request Headers → copy `Cookie` header.
- Write it into `.env` locally.

If you have local browser automation and explicit user permission, you may help locate the cookie, but do not reveal it in chat.

### 4. Configure MCP client

Use absolute paths.

Generic MCP config:

```json
{
  "mcpServers": {
    "spider-xhs": {
      "command": "node",
      "args": ["/ABSOLUTE/PATH/TO/spider-xhs-mcp/mcp-server.mjs"],
      "cwd": "/ABSOLUTE/PATH/TO/spider-xhs-mcp",
      "env": {
        "SPIDER_XHS_PYTHON": "python3"
      }
    }
  }
}
```

Adapt this to the current client:

- OpenClaw: add `mcp.servers.spider-xhs` to OpenClaw config using the first-class config tool or documented CLI, then restart/reload if needed.
- Claude Desktop: usually `claude_desktop_config.json` under the platform app config directory.
- Claude Code: configure project/global MCP server as appropriate.
- Codex: add `[mcp_servers."spider-xhs"]` in `~/.codex/config.toml` if that is the local convention.
- Other clients: use their MCP server config format.

Do not guess blindly. Inspect existing config files first.

### 5. Install companion skill if supported

If the agent supports local skills, copy:

```bash
cp -R ./skill/spider-xhs-mcp <AGENT_SKILLS_DIR>/
```

For OpenClaw default:

```bash
mkdir -p ~/.openclaw/workspace/skills
cp -R ./skill/spider-xhs-mcp ~/.openclaw/workspace/skills/
openclaw skills check
```

### 6. Verify

Run code checks:

```bash
npm run check
```

Run MCP smoke test by launching `node ./mcp-server.mjs` through the client's MCP discovery, or send JSON-RPC `initialize` + `tools/list` to confirm tools include:

- `search_xhs`
- `fetch_ai_news`
- `note_url`

If `.env` is configured, run a tiny search:

```bash
python3 ./xhs_tools.py search --keyword "AI Agent" --limit 3 --scrolls 1
```

Expected: returned URLs include `xsec_token=...&xsec_source=pc_search`.

## Final response template

After successful setup, tell the user:

- Install path
- Which MCP client was configured
- Whether companion skill was installed
- Smoke test result
- Example natural-language prompts they can use

Keep it short.
