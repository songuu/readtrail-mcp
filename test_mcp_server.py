from __future__ import annotations

import json
import sys
from pathlib import Path

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parent))
from readtrail_mcp_server import ReadTrailMcpServer, clamp_quote  # noqa: E402


def _mock_client() -> httpx.Client:
    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if path == "/readtrail-api/v1/public/trails":
            return httpx.Response(
                200,
                json={
                    "count": 2,
                    "work_ids": ["work-xiangtu", "work-zhishen-shinei"],
                    "topics": [{"slug": "social-theory", "label": "理论社科", "trail_count": 1}],
                    "items": [
                        {
                            "work_id": "work-xiangtu",
                            "title": "乡土中国",
                            "author": "费孝通",
                            "isbn13": "9787301207130",
                            "topic_slug": "social-theory",
                            "topic_label": "理论社科与社会结构",
                            "verified_edge_count": 5,
                        },
                        {
                            "work_id": "work-zhishen-shinei",
                            "title": "置身事内",
                            "author": "兰小欢",
                            "isbn13": "9787208171336",
                            "topic_slug": "governance-economy",
                            "topic_label": "地方治理与经济制度",
                            "verified_edge_count": 3,
                        },
                    ],
                },
            )
        if path == "/readtrail-api/v1/public/trails/work-xiangtu":
            return httpx.Response(
                200,
                json={
                    "headline": "读完《乡土中国》之后读什么",
                    "anchor": {"work_id": "work-xiangtu", "title": "乡土中国", "author": "费孝通"},
                    "direct_answer_summary": "读完费孝通《乡土中国》之后推荐3条无剧透路线。",
                    "trails": [{"work_id": "work-jinyi", "title": "金翼", "slot_label": "同类延伸"}],
                },
            )
        if path == "/readtrail-api/v1/discovery/closed-set":
            return httpx.Response(200, json={"recommendations": [{"work_id": "work-jinyi", "title": "金翼"}]})
        if path == "/readtrail-api/v1/reader/threads":
            return httpx.Response(
                200,
                json={"items": [{"thread_id": "th-1", "title": "熟人社会", "question_verbatim": "熟人关系边界怎么变？"}]},
            )
        if path == "/readtrail-api/v1/reader/library":
            return httpx.Response(
                200,
                json={"items": [{"work_id": "work-xiangtu", "title": "乡土中国", "author": "费孝通", "note_count": 5}]},
            )
        if path == "/readtrail-api/v1/reader/evidences":
            return httpx.Response(
                200,
                json={"items": [{"book_title": "乡土中国", "quote_text": "这是一段超过五十字的超长测试引文内容用于验证书径五条红线的引文截断保护是否严格生效不会超限外泄原文段落。", "thought_text": "我的简短思考"}]},
            )
        return httpx.Response(404, json={"error": "not_found"})

    return httpx.Client(transport=httpx.MockTransport(handler))


def test_mcp_initialize_list_and_public_trail_tools():
    server = ReadTrailMcpServer(
        api_base_url="https://songuu.top/readtrail-api",
        share_base_url="https://songuu.top",
        client=_mock_client(),
    )

    init_res = server.handle_message({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}})
    assert init_res and init_res["result"]["serverInfo"]["name"] == "readtrail-mcp"
    assert init_res["result"]["serverInfo"]["version"] == "1.1.2"

    list_res = server.handle_message({"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}})
    tool_names = [t["name"] for t in list_res["result"]["tools"]]
    assert "list_public_trails" in tool_names
    assert "get_book_trail" in tool_names
    assert "recommend_from_books" in tool_names

    call_res = server.handle_message(
        {
            "jsonrpc": "2.0",
            "id": 3,
            "method": "tools/call",
            "params": {"name": "list_public_trails", "arguments": {"topic_slug": "social-theory"}},
        }
    )
    payload = json.loads(call_res["result"]["content"][0]["text"])
    assert payload["count"] == 1
    assert payload["items"][0]["url"] == "https://songuu.top/r/work-xiangtu"

    detail_res = server.handle_message(
        {
            "jsonrpc": "2.0",
            "id": 4,
            "method": "tools/call",
            "params": {"name": "get_book_trail", "arguments": {"work_id": "work-xiangtu"}},
        }
    )
    detail = json.loads(detail_res["result"]["content"][0]["text"])
    assert detail["canonical_url"] == "https://songuu.top/r/work-xiangtu"
    assert detail["traditional_zh_url"] == "https://songuu.top/zh-hant/r/work-xiangtu"


def test_mcp_personal_memory_enforces_50_char_quote_redline_and_resources():
    server = ReadTrailMcpServer(
        api_base_url="https://songuu.top/readtrail-api",
        share_base_url="https://songuu.top",
        access_token="tok_demo",
        client=_mock_client(),
    )
    res = server.handle_message(
        {
            "jsonrpc": "2.0",
            "id": 5,
            "method": "tools/call",
            "params": {"name": "get_my_reading_memory", "arguments": {"include_recent_quotes": True}},
        }
    )
    body = json.loads(res["result"]["content"][0]["text"])
    snippet = body["recent_quotes_clamped"][0]["quote_snippet"]
    assert len(snippet) <= 50
    assert clamp_quote("短句") == "短句"

    about = server.handle_message(
        {"jsonrpc": "2.0", "id": 6, "method": "resources/read", "params": {"uri": "readtrail://about"}}
    )
    about_text = about["result"]["contents"][0]["text"]
    assert "Zero ebook piracy" in about_text
    assert "Local Pro ¥88" in about_text
    assert "--store-safe" in about_text
    assert "https://songuu.top/download#ios-waitlist" in about_text
    assert "https://github.com/songuu/readtrail-mcp" in about_text
    assert "https://songuu.top/app/" in about_text
    assert "Bookify" in about_text
    assert "readtrail.app" not in about_text


def test_mcp_package_metadata_and_entrypoint():
    import tomllib

    import readtrail_mcp_server

    assert callable(readtrail_mcp_server.main)
    pyproject_path = Path(__file__).resolve().parent / "pyproject.toml"
    data = tomllib.loads(pyproject_path.read_text(encoding="utf-8"))
    assert data["project"]["name"] == "readtrail-mcp"
    assert data["project"]["scripts"]["readtrail-mcp"] == "readtrail_mcp_server:main"
    assert data["project"]["urls"]["Homepage"] == "https://songuu.top/"
