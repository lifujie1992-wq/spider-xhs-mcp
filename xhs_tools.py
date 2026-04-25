#!/usr/bin/env python3
"""Reusable Xiaohongshu scraping tools for the MCP server.

This module intentionally prints only JSON to stdout so it can be called safely
from the Node MCP wrapper. Diagnostic logs should go to stderr.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any
from urllib.parse import quote

from dotenv import load_dotenv
from playwright.sync_api import sync_playwright

PROJECT_DIR = Path(__file__).resolve().parent
load_dotenv(PROJECT_DIR / ".env")

XHS_COOKIE = os.getenv("COOKIES", "")
DEFAULT_USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
)


@dataclass
class XhsNote:
    title: str
    note_id: str
    url: str
    author: str = ""
    likes: str = ""
    xsec_token: str = ""


def _cookie_items(cookie_str: str) -> list[dict[str, str]]:
    cookies: list[dict[str, str]] = []
    for item in cookie_str.split(";"):
        item = item.strip()
        if not item or "=" not in item:
            continue
        key, value = item.split("=", 1)
        cookies.append(
            {
                "name": key.strip(),
                "value": value.strip(),
                "domain": ".xiaohongshu.com",
                "path": "/",
            }
        )
    return cookies


def _extract_notes(page) -> list[XhsNote]:
    """Extract notes from XHS search results.

    Prefer window.__INITIAL_STATE__ because it contains xsecToken. Plain
    /explore/<note_id> links often 404 on XHS now; the working URL needs
    ?xsec_token=...&xsec_source=pc_search.
    """
    raw_notes: list[dict[str, Any]] = page.evaluate(
        r"""
        () => {
          const out = [];
          const seenObj = new WeakSet();
          const seenId = new Set();

          function firstImage(noteCard) {
            const cover = noteCard?.cover || {};
            return cover.urlDefault || cover.urlPre || '';
          }

          function normalize(item) {
            const noteCard = item.noteCard || item.note_card || {};
            const user = noteCard.user || {};
            const interact = noteCard.interactInfo || noteCard.interact_info || {};
            const noteId = item.id || noteCard.noteId || noteCard.note_id || '';
            if (!noteId || seenId.has(noteId)) return;
            seenId.add(noteId);
            const xsecToken = item.xsecToken || item.xsec_token || '';
            const title = noteCard.displayTitle || noteCard.display_title || noteCard.title || '';
            if (!title) return;
            out.push({
              title,
              noteId,
              xsecToken,
              author: user.nickname || user.nickName || '',
              likes: String(interact.likedCount || interact.liked_count || interact.likes || ''),
              image: firstImage(noteCard),
            });
          }

          function walk(obj, depth) {
            if (!obj || depth > 9 || out.length >= 80) return;
            if (typeof obj !== 'object') return;
            if (seenObj.has(obj)) return;
            seenObj.add(obj);

            if ((obj.modelType === 'note' || obj.model_type === 'note' || obj.noteCard || obj.note_card) && (obj.id || obj.noteCard || obj.note_card)) {
              normalize(obj);
            }

            if (Array.isArray(obj)) {
              for (const v of obj.slice(0, 120)) walk(v, depth + 1);
            } else {
              for (const k of Object.keys(obj).slice(0, 160)) walk(obj[k], depth + 1);
            }
          }

          walk(window.__INITIAL_STATE__, 0);

          // Fallback to visible DOM cards if initial state shape changes.
          if (out.length === 0) {
            const links = document.querySelectorAll('a[href*="/explore/"]');
            for (const link of links) {
              const href = link.href || '';
              const noteId = href.split('/explore/')[1]?.split('?')[0] || '';
              if (!noteId || seenId.has(noteId)) continue;
              const card = link.closest('section, article, div[class*="card"], div[class*="item"], div[class*="note"]') || link.parentElement;
              const lines = ((card?.innerText || link.innerText || '') + '').split('\n').map(s => s.trim()).filter(Boolean);
              const title = lines[0] || '';
              if (!title) continue;
              seenId.add(noteId);
              out.push({ title, noteId, href, author: lines[1] || '', likes: lines[lines.length - 1] || '' });
            }
          }
          return out;
        }
        """
    )

    notes: list[XhsNote] = []
    seen: set[str] = set()
    for item in raw_notes:
        note_id = str(item.get("noteId") or "").strip()
        title = str(item.get("title") or "").strip()
        xsec_token = str(item.get("xsecToken") or "").strip()
        href = str(item.get("href") or "").strip()
        if not note_id or not title or note_id in seen:
            continue
        seen.add(note_id)
        if not href:
            href = f"https://www.xiaohongshu.com/explore/{note_id}"
            if xsec_token:
                href += f"?xsec_token={xsec_token}&xsec_source=pc_search"
        notes.append(
            XhsNote(
                title=title,
                note_id=note_id,
                url=href,
                author=str(item.get("author") or "").strip(),
                likes=str(item.get("likes") or "").strip(),
                xsec_token=xsec_token,
            )
        )
    return notes

def search_xhs(keyword: str, limit: int = 20, scrolls: int = 5, headless: bool = True) -> dict[str, Any]:
    if not keyword.strip():
        raise ValueError("keyword is required")
    if not XHS_COOKIE:
        raise RuntimeError("COOKIES is missing in .env")

    limit = max(1, min(int(limit), 50))
    scrolls = max(0, min(int(scrolls), 20))
    url = f"https://www.xiaohongshu.com/search_result?keyword={quote(keyword)}&source=web_search_result_notes"

    with sync_playwright() as p:
        try:
            browser = p.chromium.launch(headless=headless)
        except Exception as exc:
            # The bundled Playwright browser is not always installed on this Mac.
            # Fall back to the system Chrome to avoid a heavy browser download.
            if "Executable doesn't exist" not in str(exc):
                raise
            browser = p.chromium.launch(channel="chrome", headless=headless)
        try:
            context = browser.new_context(user_agent=DEFAULT_USER_AGENT)
            context.add_cookies(_cookie_items(XHS_COOKIE))
            page = context.new_page()
            page.goto(url, wait_until="networkidle", timeout=30000)
            time.sleep(2)
            for _ in range(scrolls):
                page.evaluate("window.scrollBy(0, 1000)")
                time.sleep(0.8)

            notes = _extract_notes(page)
            return {
                "keyword": keyword,
                "count": min(limit, len(notes)),
                "total_found": len(notes),
                "source_url": url,
                "notes": [asdict(note) for note in notes[:limit]],
            }
        finally:
            browser.close()


def fetch_ai_news(limit: int = 20) -> dict[str, Any]:
    return search_xhs("AI资讯", limit=limit)


def main() -> int:
    parser = argparse.ArgumentParser(description="Spider_XHS JSON tool runner")
    sub = parser.add_subparsers(dest="command", required=True)

    search = sub.add_parser("search", help="Search Xiaohongshu notes")
    search.add_argument("--keyword", required=True)
    search.add_argument("--limit", type=int, default=20)
    search.add_argument("--scrolls", type=int, default=5)
    search.add_argument("--headed", action="store_true")

    ai = sub.add_parser("ai-news", help="Fetch AI news notes")
    ai.add_argument("--limit", type=int, default=20)

    args = parser.parse_args()

    try:
        if args.command == "search":
            result = search_xhs(args.keyword, args.limit, args.scrolls, headless=not args.headed)
        elif args.command == "ai-news":
            result = fetch_ai_news(args.limit)
        else:
            raise ValueError(f"unknown command: {args.command}")
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    except Exception as exc:  # MCP wrapper expects a clean JSON error too.
        print(json.dumps({"error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
