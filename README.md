# spider-xhs-mcp

A small MCP server for searching Xiaohongshu / 小红书 / RedNote notes with your own logged-in cookies.

It exposes three tools:

- `search_xhs(keyword, limit=20, scrolls=5)` — search Xiaohongshu notes and return title, author, likes, note_id and URL.
- `fetch_ai_news(limit=20)` — shortcut for searching `AI资讯`.
- `note_url(note_id)` — build a canonical note URL from a note_id.

The search tool preserves `xsec_token` in returned URLs because naked `/explore/<note_id>` links often 404 on Xiaohongshu.

## Requirements

- Node.js 18+
- Python 3.9+
- Google Chrome or Playwright Chromium
- Your own Xiaohongshu web login cookies

## Install

```bash
git clone <your-repo-url> spider-xhs-mcp
cd spider-xhs-mcp
npm install
python3 -m pip install -r requirements.txt
cp .env.example .env
```

Edit `.env` and paste your Xiaohongshu cookies:

```env
COOKIES=your_xiaohongshu_cookie_here
```

If you do not have Google Chrome installed, install Playwright Chromium:

```bash
python3 -m playwright install chromium
```

## Smoke test

```bash
npm run check
python3 ./xhs_tools.py search --keyword "AI Agent" --limit 3 --scrolls 1
```

## MCP config

Use an absolute path for your machine:

```json
{
  "mcpServers": {
    "spider-xhs": {
      "command": "node",
      "args": ["/absolute/path/to/spider-xhs-mcp/mcp-server.mjs"],
      "cwd": "/absolute/path/to/spider-xhs-mcp",
      "env": {
        "SPIDER_XHS_PYTHON": "python3"
      }
    }
  }
}
```


## One-shot installer skill

If you want to share this with someone who has an agent that supports skills, send them this folder:

```text
skill/spider-xhs-mcp-installer
```

They can drop that installer skill into their agent, then ask:

```text
Install spider-xhs-mcp for me.
```

The installer skill tells the agent to clone this repo, install dependencies, create `.env`, configure MCP, install the companion skill, and run a smoke test. It still requires the user to provide their own Xiaohongshu cookies locally.

## Optional OpenClaw skill

Copy the bundled skill into your OpenClaw workspace skills directory:

```bash
mkdir -p ~/.openclaw/workspace/skills
cp -R ./skill/spider-xhs-mcp ~/.openclaw/workspace/skills/
openclaw skills check
```

Then you can ask naturally, for example:

- `搜一下小红书 AI Agent，返回 10 条`
- `找 20 条 AI资讯`
- `把这些小红书结果按主题分一下`

## Security notes

- Never commit `.env`.
- Cookies are personal credentials. Use your own account and keep them private.
- This project is for personal automation and research. Do not use it for abusive scraping or high-volume collection.
- Xiaohongshu page structure changes often; extraction logic may need updates.

## Development

```bash
npm run check
npm run mcp
```
