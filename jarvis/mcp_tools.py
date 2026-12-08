"""MCP 연결: ~/Jarvis/mcp.json 에 적은 서버의 도구들을 자비스 도구로 등록한다.

{ "mcpServers": { "time": {"command": "python", "args": ["-m", "mcp_server_time"]},
                  "site": {"url": "https://example.com/mcp", "headers": {"Authorization": "Bearer ..."}} } }
"""
import asyncio
import json
import os
import re
import shutil
import sys
import threading
import time
from types import SimpleNamespace

from .config import NOTES_DIR

CONFIG = NOTES_DIR.parent / "mcp.json"
CONNECT_SECONDS = 25
_loop = None


def _name(server, tool):
    return re.sub(r"[^A-Za-z0-9_]", "_", f"mcp_{server}_{tool}")[:64]


def _text(result):
    out = "\n".join(b.text for b in result.content if getattr(b, "type", "") == "text")[:8000]
    if result.isError:
        raise RuntimeError(out or "MCP 도구 오류")
    return out or "(결과 없음)"


async def _serve(server, cfg, found):
    """서버 하나와 연결을 유지한다. 연결 문맥은 이 작업 안에서 열고 닫아야 해서 오래 사는 작업으로 둔다."""
    from contextlib import AsyncExitStack

    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client
    from mcp.client.streamable_http import streamablehttp_client

    try:
        async with AsyncExitStack() as stack:
            if "url" in cfg:
                read, write, _ = await stack.enter_async_context(
                    streamablehttp_client(cfg["url"], headers=cfg.get("headers")))
            else:
                cmd = cfg["command"]
                cmd = sys.executable if cmd in ("python", "python3") else shutil.which(cmd) or cmd  # npx → npx.cmd 등
                params = StdioServerParameters(command=cmd, args=cfg.get("args", []), env=cfg.get("env"))
                read, write = await stack.enter_async_context(stdio_client(params))
            session = await stack.enter_async_context(ClientSession(read, write))
            await session.initialize()
            found[server] = (session, (await session.list_tools()).tools)
            await asyncio.Event().wait()  # 프로그램이 끝날 때까지 연결 유지
    except Exception as e:
        found[server] = e


def _make(server, session, tool):
    def run(**args):
        future = asyncio.run_coroutine_threadsafe(session.call_tool(tool.name, args), _loop)
        return _text(future.result(120))

    schema = tool.inputSchema or {}
    read_only = bool(getattr(getattr(tool, "annotations", None), "readOnlyHint", False))
    return SimpleNamespace(
        DESCRIPTION=f"[{server}] {tool.description or tool.name}", PROPERTIES=schema.get("properties", {}),
        REQUIRED=schema.get("required", []), DANGEROUS=not read_only,  # 모르는 도구는 먼저 허락을 받는다
        run=run)


def load(tools):
    """설정된 MCP 서버에 연결해 도구를 tools.TOOLS / tools.SCHEMAS에 넣는다. 실패해도 자비스는 계속 켜진다."""
    global _loop
    try:
        servers = json.loads(CONFIG.read_text(encoding="utf-8")).get("mcpServers", {}) if CONFIG.is_file() else {}
    except (OSError, ValueError) as e:
        print(f"(mcp.json을 읽지 못함: {e})")
        return
    if not servers:
        return
    _loop = asyncio.new_event_loop()
    threading.Thread(target=_loop.run_forever, daemon=True).start()
    found = {}
    for server, cfg in servers.items():
        asyncio.run_coroutine_threadsafe(_serve(server, cfg, found), _loop)
    end = time.monotonic() + CONNECT_SECONDS
    while len(found) < len(servers) and time.monotonic() < end:
        time.sleep(0.2)
    for server in servers:
        got = found.get(server)
        if not isinstance(got, tuple):
            print(f"(MCP '{server}' 연결 실패: {got or '시간 초과'})")
            continue
        session, listed = got
        for tool in listed:
            mod, name = _make(server, session, tool), _name(server, tool.name)
            tools.TOOLS[name] = mod
            tools.SCHEMAS.append({"name": name, "description": mod.DESCRIPTION,
                                  "input_schema": {"type": "object", "properties": mod.PROPERTIES, "required": mod.REQUIRED}})
        print(f"MCP '{server}': 도구 {len(listed)}개")
