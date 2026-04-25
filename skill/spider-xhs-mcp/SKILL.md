---
name: spider-xhs-mcp
description: Use this skill when the user wants to search Xiaohongshu/小红书/XHS/RedNote notes, fetch AI资讯, find AI Agent/Claude/OpenClaw/Hermes-related posts, collect note URLs, or inspect note_id links. Prefer the configured Spider_XHS MCP tools over terminal commands. Triggers include: 小红书, XHS, RedNote, xhs-mcp, AI资讯, 笔记搜索, 爆款笔记, note_id, 小红书链接.
---

# Spider XHS MCP

Use the `spider-xhs` MCP tools. Do **not** ask Sky to remember CLI commands.

## Default workflow

For searches:
1. Call `spider-xhs__search_xhs` with the user's keyword.
2. Default `limit` to 10 unless the user asks otherwise.
3. Default `scrolls` to 5 for normal searches; use 8-10 if the user wants more breadth.
4. Return title, author, likes, and URL.
5. Keep `xsec_token` out of the visible summary unless debugging; it should remain inside the URL.

For AI news:
- Use `spider-xhs__fetch_ai_news`.

For note IDs:
- Use `spider-xhs__note_url` only for quick URL construction.
- If a search result includes `xsec_token`, prefer the full URL returned by `search_xhs`; bare `/explore/<note_id>` may 404.

## Important link rule

Xiaohongshu frequently requires links like:

`https://www.xiaohongshu.com/explore/<note_id>?xsec_token=<token>&xsec_source=pc_search`

Do not strip query parameters from returned URLs. Naked note_id URLs can be wrong.

## Output style

Default concise format:

```markdown
1. **标题**
   作者：xxx｜赞：123
   URL
```

If the user asks for analysis, cluster results by theme and call out likely high-value posts by likes + title relevance.

## Local project

Implementation lives in the user-installed `spider-xhs-mcp` project. Key files:
- `mcp-server.mjs` — MCP stdio server
- `xhs_tools.py` — Playwright/XHS extraction logic

Only edit these if the MCP behavior is broken or the user explicitly asks for changes.
