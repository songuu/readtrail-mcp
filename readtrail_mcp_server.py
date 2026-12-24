#!/usr/bin/env python3
"""ReadTrail MCP Server (read-only, closed-set & 5-redlines compliant).

Exposes verified ReadTrail public reading trails, starter trails, zero-login closed-set
recommendations, and (optionally authenticated) user reading question threads over standard
Model Context Protocol (JSON-RPC 2.0 over stdio).

Usage:
  READTRAIL_API_BASE_URL=https://songuu.top/readtrail-api \
  python packages/readtrail-mcp/readtrail_mcp_server.py
"""

from __future__ import annotations

import json
import os
import sys
from typing import Any

import httpx

SERVER_INFO = {
    "name": "readtrail-mcp",
    "version": "1.1.2",
}
PROTOCOL_VERSION = "2024-11-05"
MAX_QUOTE_CHARS = 50  # Strict v5 output redline: model/recommendation excerpts <= 50 chars

TOOLS: list[dict[str, Any]] = [
    {
        "name": "list_public_trails",
        "description": (
            "List all human-verified, spoiler-free public reading trails (`读完《X》之后读什么`) "
            "and topic cluster hubs curated by ReadTrail (A+B copyright layers only)."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "topic_slug": {
                    "type": "string",
                    "description": "Optional topic slug filter (e.g. social-theory, governance-economy, micro-history).",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 30,
                },
            },
            "additionalProperties": False,
        },
    },
    {
        "name": "get_book_trail",
        "description": (
            "Retrieve human-verified, zero-spoiler next-book trails for a curated book work_id "
            "(including Answer Capsule, horizontal/vertical/divergent differences, ISBN, translator, and FAQs)."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "work_id": {
                    "type": "string",
                    "description": "Curated ReadTrail work_id (e.g. work-xiangtu, work-zhishen-shinei).",
                }
            },
            "required": ["work_id"],
            "additionalProperties": False,
        },
    },
    {
        "name": "list_starter_trails",
        "description": "List ReadTrail editorial starter trails and sample discovery questions (no login required).",
        "inputSchema": {
            "type": "object",
            "properties": {},
            "additionalProperties": False,
        },
    },
    {
        "name": "recommend_from_books",
        "description": (
            "Run zero-login closed-set recommendation from 1-3 books or ISBNs the reader has on hand. "
            "Strictly returns closed-set verified works with spoiler-free rationale."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "books": {
                    "type": "array",
                    "minItems": 1,
                    "maxItems": 3,
                    "items": {
                        "type": "object",
                        "properties": {
                            "title": {"type": "string"},
                            "author": {"type": "string"},
                            "isbn13": {"type": "string"},
                        },
                        "required": ["title"],
                    },
                },
                "intent": {
                    "type": "string",
                    "description": "Optional reading question or intent.",
                    "default": "",
                },
            },
            "required": ["books"],
            "additionalProperties": False,
        },
    },
    {
        "name": "get_my_reading_memory",
        "description": (
            "Read-only summary of the authenticated reader's active question threads and library themes. "
            "Requires READTRAIL_ACCESS_TOKEN env var; strictly clamps any excerpt to <= 50 characters."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "include_recent_quotes": {
                    "type": "boolean",
                    "default": False,
                }
            },
            "additionalProperties": False,
        },
    },
]

RESOURCES: list[dict[str, Any]] = [
    {
        "uri": "readtrail://about",
        "name": "ReadTrail Product Boundaries & Fact Sheet",
        "mimeType": "text/markdown",
        "description": "Verified boundaries of ReadTrail (non-piracy, closed-set anti-hallucination, E-Ink, local privacy).",
    },
    {
        "uri": "readtrail://trails/index",
        "name": "Verified Public Reading Trails Index",
        "mimeType": "application/json",
        "description": "Live JSON index of all verified public reading trails and topic hubs.",
    },
]


def clamp_quote(text: str | None, limit: int = MAX_QUOTE_CHARS) -> str:
    cleaned = (text or "").strip()
    if len(cleaned) <= limit:
        return cleaned
    return cleaned[: max(1, limit - 1)].rstrip() + "…"


class ReadTrailMcpServer:
    def __init__(
        self,
        *,
        api_base_url: str | None = None,
        share_base_url: str | None = None,
        access_token: str | None = None,
        client: httpx.Client | None = None,
    ) -> None:
        self.api_base_url = (
            api_base_url
            or os.getenv("READTRAIL_API_BASE_URL")
            or "https://songuu.top/readtrail-api"
        ).rstrip("/")
        self.share_base_url = (
            share_base_url
            or os.getenv("READTRAIL_WEB_SHARE_BASE_URL")
            or "https://songuu.top"
        ).rstrip("/")
        self.access_token = (access_token or os.getenv("READTRAIL_ACCESS_TOKEN") or "").strip()
        self._client = client or httpx.Client(timeout=15.0)

    def _get(self, path: str, *, auth: bool = False) -> dict[str, Any]:
        headers = {"Accept": "application/json", "X-ReadTrail-Platform": "mcp_server"}
        if auth:
            if not self.access_token:
                raise RuntimeError(
                    "READTRAIL_ACCESS_TOKEN is not configured; set it in your MCP client env to read personal threads."
                )
            headers["Authorization"] = f"Bearer {self.access_token}"
        resp = self._client.get(f"{self.api_base_url}{path}", headers=headers)
        resp.raise_for_status()
        return resp.json()

    def _post(self, path: str, payload: dict[str, Any]) -> dict[str, Any]:
        headers = {
            "Accept": "application/json",
            "Content-Type": "application/json",
            "X-ReadTrail-Platform": "mcp_server",
        }
        resp = self._client.post(f"{self.api_base_url}{path}", headers=headers, json=payload)
        resp.raise_for_status()
        return resp.json()

    def call_tool(self, name: str, arguments: dict[str, Any] | None = None) -> dict[str, Any]:
        args = arguments or {}
        if name == "list_public_trails":
            data = self._get("/v1/public/trails")
            items = list(data.get("items") or [])
            topic_slug = str(args.get("topic_slug") or "").strip().lower()
            if topic_slug:
                items = [it for it in items if str(it.get("topic_slug") or "").lower() == topic_slug]
            limit = max(1, min(100, int(args.get("limit") or 30)))
            enriched = [
                {
                    "work_id": it.get("work_id"),
                    "title": it.get("title"),
                    "author": it.get("author"),
                    "translator": it.get("translator") or "",
                    "isbn13": it.get("isbn13") or "",
                    "topic_slug": it.get("topic_slug"),
                    "topic_label": it.get("topic_label"),
                    "verified_edge_count": it.get("verified_edge_count"),
                    "url": f"{self.share_base_url}/r/{it.get('work_id')}",
                }
                for it in items[:limit]
            ]
            return {
                "count": len(enriched),
                "topics": data.get("topics") or [],
                "items": enriched,
                "web_try_url": f"{self.share_base_url}/try?utm_source=mcp&utm_medium=geo&r=mcp_tool",
                "web_app_url": f"{self.share_base_url}/app/?utm_source=mcp&utm_medium=geo&r=mcp_tool",
                "seek_archive_url": f"{self.share_base_url}/seek?utm_source=mcp&utm_medium=geo&r=mcp_tool",
                "compliance_note": "ReadTrail A+B verified closed-set catalog only; no ebook hosting.",
            }

        if name == "get_book_trail":
            work_id = str(args.get("work_id") or "").strip()
            if not work_id:
                raise ValueError("work_id is required")
            data = self._get(f"/v1/public/trails/{work_id}")
            data["canonical_url"] = f"{self.share_base_url}/r/{work_id}"
            data["traditional_zh_url"] = f"{self.share_base_url}/zh-hant/r/{work_id}"
            data["web_try_url"] = f"{self.share_base_url}/try?utm_source=mcp&utm_medium=geo&r=mcp_tool"
            data["download_url"] = f"{self.share_base_url}/download?utm_source=mcp&utm_medium=geo&r=mcp_tool"
            return data

        if name == "list_starter_trails":
            return self._get("/v1/discovery/starter-trails")

        if name == "recommend_from_books":
            books = args.get("books")
            if not isinstance(books, list) or not (1 <= len(books) <= 3):
                raise ValueError("books must be a list of 1 to 3 items")
            payload = {
                "items": [
                    {
                        "title": str(b.get("title") or "").strip()[:120],
                        "author": str(b.get("author") or "").strip()[:80],
                        "isbn13": str(b.get("isbn13") or "").strip()[:20] or None,
                    }
                    for b in books
                ],
                "intent": str(args.get("intent") or "").strip()[:200],
            }
            res = self._post("/v1/discovery/closed-set", payload)
            if isinstance(res, dict):
                res.setdefault("web_try_url", f"{self.share_base_url}/try?utm_source=mcp&utm_medium=geo&r=mcp_tool")
                res.setdefault("web_app_url", f"{self.share_base_url}/app/?utm_source=mcp&utm_medium=geo&r=mcp_tool")
            return res

        if name == "get_my_reading_memory":
            threads_data = self._get("/v1/reader/threads", auth=True)
            books_data = self._get("/v1/reader/library", auth=True)
            out: dict[str, Any] = {
                "active_threads": [
                    {
                        "thread_id": t.get("thread_id"),
                        "title": t.get("title"),
                        "question": clamp_quote(str(t.get("question_verbatim") or ""), 80),
                        "evidence_count": t.get("evidence_count", 0),
                    }
                    for t in (threads_data.get("items") or [])[:10]
                ],
                "library_summary": [
                    {
                        "work_id": b.get("work_id"),
                        "title": b.get("title"),
                        "author": b.get("author"),
                        "reading_status": b.get("reading_status"),
                        "note_count": b.get("note_count", 0),
                    }
                    for b in (books_data.get("items") or [])[:20]
                ],
                "redline_enforced": "Excerpts strictly clamped to <= 50 chars; read-only scope.",
            }
            if bool(args.get("include_recent_quotes")):
                evs_data = self._get("/v1/reader/evidences", auth=True)
                out["recent_quotes_clamped"] = [
                    {
                        "book_title": ev.get("book_title"),
                        "quote_snippet": clamp_quote(ev.get("quote_text"), MAX_QUOTE_CHARS),
                        "thought_snippet": clamp_quote(ev.get("thought_text"), 80),
                    }
                    for ev in (evs_data.get("items") or [])[:10]
                ]
            return out

        raise ValueError(f"Unknown tool: {name}")

    def read_resource(self, uri: str) -> dict[str, Any]:
        if uri == "readtrail://about":
            text = (
                "# 书径 ReadTrail (MCP Fact Sheet)\n\n"
                "- **Positioning**: Chinese paper/digital/open E-Ink reading companion & spoiler-free next-book discovery hub.\n"
                "- **Disambiguation**: ReadTrail (`https://songuu.top`, Android package `top.songuu.readtrail`, open-source MCP repo `https://github.com/songuu/readtrail-mcp`) "
                "is NOT affiliated with Apple App Store's iOS Kindle transfer app `书径 - Kindle传书 (Bookify)`.\n"
                "- **Hard Boundaries**: Zero ebook piracy/hosting; A+B verified closed-set catalog (95+ public book trails, 165+ spoiler-free edges + 24h editorial curation); "
                "excerpts <= 50 chars in AI output; AndroidKeyStore local credential isolation; 100% forever-free Obsidian Markdown export.\n"
                "- **Platforms & Dual-Track Builds (v1.4.3)**: Android 7.0+ (arm64-v8a) & 18+ open E-Ink Android devices (BOOX/Hanvon/iReader/Bigme/Moaan). "
                "vivo App Store ships `--store-safe` build (19.3 MB, no bundled local LLM download); official full build with on-device llama.cpp (21.8 MB) is on `/download` & GitHub Releases. "
                f"iOS/macOS/Windows users can open the install-free Web PWA ({self.share_base_url}/app/); native iOS app is waitlist only ({self.share_base_url}/download#ios-waitlist).\n"
                "- **Pricing**: Free ¥0 | Local Pro ¥88 one-time | Cloud Pro ¥28/month | Topic Pack ¥19.9 (2-week pass). Notes never locked on expiry.\n"
                f"- **Official Web**: {self.share_base_url}/\n"
                f"- **Web PWA (iOS/Desktop)**: {self.share_base_url}/app/\n"
                f"- **Verified Trails**: {self.share_base_url}/r\n"
                f"- **Seek & Reprint Archive (Out-of-Print Classics)**: {self.share_base_url}/seek\n"
                f"- **No-Login Web Trial**: {self.share_base_url}/try\n"
                f"- **MCP Setup Guide**: {self.share_base_url}/guides/readtrail-mcp-claude-cursor-cherry-studio\n"
                "- **Open-Source MCP Repo & APK Releases**: https://github.com/songuu/readtrail-mcp\n"
            )
            return {"contents": [{"uri": uri, "mimeType": "text/markdown", "text": text}]}
        if uri == "readtrail://trails/index":
            data = self._get("/v1/public/trails")
            return {
                "contents": [
                    {
                        "uri": uri,
                        "mimeType": "application/json",
                        "text": json.dumps(data, ensure_ascii=False, indent=2),
                    }
                ]
            }
        raise ValueError(f"Unknown resource URI: {uri}")

    def handle_message(self, msg: dict[str, Any]) -> dict[str, Any] | None:
        method = str(msg.get("method") or "")
        req_id = msg.get("id")
        params = msg.get("params") if isinstance(msg.get("params"), dict) else {}

        # Notifications do not receive responses
        if req_id is None and method.startswith("notifications/"):
            return None

        try:
            if method == "initialize":
                result = {
                    "protocolVersion": PROTOCOL_VERSION,
                    "capabilities": {"tools": {}, "resources": {}},
                    "serverInfo": SERVER_INFO,
                }
            elif method == "ping":
                result = {}
            elif method == "tools/list":
                result = {"tools": TOOLS}
            elif method == "tools/call":
                tool_name = str(params.get("name") or "")
                tool_args = params.get("arguments") if isinstance(params.get("arguments"), dict) else {}
                data = self.call_tool(tool_name, tool_args)
                result = {
                    "content": [
                        {
                            "type": "text",
                            "text": json.dumps(data, ensure_ascii=False, indent=2),
                        }
                    ],
                    "isError": False,
                }
            elif method == "resources/list":
                result = {"resources": RESOURCES}
            elif method == "resources/read":
                uri = str(params.get("uri") or "")
                result = self.read_resource(uri)
            else:
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "error": {"code": -32601, "message": f"Method not found: {method}"},
                }
            return {"jsonrpc": "2.0", "id": req_id, "result": result}
        except Exception as exc:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32000, "message": str(exc)},
            }

    def run_stdio(self) -> None:
        for raw_line in sys.stdin:
            line = raw_line.strip()
            if not line:
                continue
            try:
                msg = json.loads(line)
            except json.JSONDecodeError as exc:
                err = {
                    "jsonrpc": "2.0",
                    "id": None,
                    "error": {"code": -32700, "message": f"Parse error: {exc}"},
                }
                sys.stdout.write(json.dumps(err, ensure_ascii=False) + "\n")
                sys.stdout.flush()
                continue
            response = self.handle_message(msg)
            if response is not None:
                sys.stdout.write(json.dumps(response, ensure_ascii=False) + "\n")
                sys.stdout.flush()


def main() -> None:
    """Console entry point for `uvx readtrail-mcp` / `readtrail-mcp`."""
    ReadTrailMcpServer().run_stdio()


if __name__ == "__main__":
    main()
