#!/usr/bin/env node
import { spawn } from 'node:child_process';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { z } from 'zod';
import { McpServer } from '@modelcontextprotocol/sdk/server/mcp.js';
import { StdioServerTransport } from '@modelcontextprotocol/sdk/server/stdio.js';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const PYTHON = process.env.SPIDER_XHS_PYTHON || 'python3';
const TOOL_RUNNER = path.join(__dirname, 'xhs_tools.py');

const server = new McpServer({ name: 'spider-xhs', version: '0.1.0' });

function runPython(args) {
  return new Promise((resolve, reject) => {
    const child = spawn(PYTHON, [TOOL_RUNNER, ...args], {
      cwd: __dirname,
      env: process.env,
      stdio: ['ignore', 'pipe', 'pipe'],
    });

    let stdout = '';
    let stderr = '';
    child.stdout.on('data', chunk => { stdout += chunk.toString(); });
    child.stderr.on('data', chunk => { stderr += chunk.toString(); });
    child.on('error', reject);
    child.on('close', code => {
      if (code !== 0) {
        reject(new Error(stderr.trim() || `xhs_tools.py exited with code ${code}`));
        return;
      }
      try {
        resolve(JSON.parse(stdout));
      } catch (error) {
        reject(new Error(`failed to parse Python JSON: ${error.message}\n${stdout.slice(0, 500)}`));
      }
    });
  });
}

function toolResult(result) {
  return {
    content: [{ type: 'text', text: JSON.stringify(result, null, 2) }],
    structuredContent: result,
  };
}

server.registerTool(
  'search_xhs',
  {
    title: 'Search Xiaohongshu Notes',
    description: 'Search Xiaohongshu notes using the login cookies in .env. Returns title, author, likes, note_id and URL.',
    inputSchema: {
      keyword: z.string().min(1).describe('Search keyword, e.g. AI资讯'),
      limit: z.number().int().min(1).max(50).default(20).describe('Maximum notes to return'),
      scrolls: z.number().int().min(0).max(20).default(5).describe('How many times to scroll results before extraction'),
    },
  },
  async ({ keyword, limit = 20, scrolls = 5 }) => {
    const result = await runPython(['search', '--keyword', keyword, '--limit', String(limit), '--scrolls', String(scrolls)]);
    return toolResult(result);
  }
);

server.registerTool(
  'fetch_ai_news',
  {
    title: 'Fetch AI News from Xiaohongshu',
    description: 'Shortcut for search_xhs(keyword="AI资讯").',
    inputSchema: {
      limit: z.number().int().min(1).max(50).default(20),
    },
  },
  async ({ limit = 20 }) => {
    const result = await runPython(['ai-news', '--limit', String(limit)]);
    return toolResult(result);
  }
);

server.registerTool(
  'note_url',
  {
    title: 'Build Xiaohongshu Note URL',
    description: 'Build a canonical Xiaohongshu note URL from a note_id. The xsec_token parameter is required for the URL to be accessible.',
    inputSchema: {
      note_id: z.string().min(1),
      xsec_token: z.string().min(1).optional().describe('Required xsec_token from search_xhs result'),
    },
  },
  async ({ note_id, xsec_token }) => {
    const clean = note_id.trim().replace(/^https?:\/\/www\.xiaohongshu\.com\/explore\//, '').split('?')[0];
    let url = `https://www.xiaohongshu.com/explore/${clean}`;
    if (xsec_token) {
      url += `?xsec_token=${xsec_token}&xsec_source=pc_search`;
    }
    const result = { note_id: clean, url, xsec_token: xsec_token || '' };
    return toolResult(result);
  }
);

const transport = new StdioServerTransport();
await server.connect(transport);
