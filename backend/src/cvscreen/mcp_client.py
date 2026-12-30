"""Native MCP client, not direct Python tool invocation."""
from __future__ import annotations

import asyncio
from concurrent.futures import ThreadPoolExecutor
from contextlib import asynccontextmanager
import json
import os
import sys
from pathlib import Path
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

ROOT = Path(__file__).resolve().parents[2]

def run_sync(coro):
    # FastAPI sync worker + notebook (where a loop may already be active).
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(coro)
    with ThreadPoolExecutor(max_workers=1) as executor:
        return executor.submit(asyncio.run, coro).result()

@asynccontextmanager
async def mcp_session():
    env = {"PYTHONPATH": str(ROOT / "src")}
    for name in ("DATA_DIR", "DB_PATH"):
        if name in os.environ:
            env[name] = os.environ[name]
    params = StdioServerParameters(command=sys.executable,
        args=["-m", "cvscreen.mcp_server"], cwd=str(ROOT), env=env)
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            yield session

async def call_tool(session, name: str, args: dict) -> dict:
    result = await session.call_tool(name, arguments=args)
    if result.isError:
        raise RuntimeError("MCP tool error")
    structured = getattr(result, "structuredContent", None)
    if structured is not None:
        return structured
    for item in result.content:
        if getattr(item, "type", None) == "text":
            return json.loads(item.text)
    raise RuntimeError("MCP output missing")

async def training_lookup(skills: list[str]) -> dict[str, str]:
    if not skills:
        return {}
    suggestions = {}
    async with mcp_session() as session:
        for skill in dict.fromkeys(skills):
            data = await call_tool(session, "suggere_formation",
                                   {"competence_manquante": skill})
            if data.get("success"):
                suggestions[skill] = data["formation"]
    return suggestions

def get_training(skills: list[str]) -> dict[str, str]:
    return run_sync(training_lookup(skills))
