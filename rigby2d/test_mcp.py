#!/usr/bin/env python3
"""Smoke test for the Rigby2D MCP server over stdio.

Usage:
    RIGBY2D_HOME=/path/to/rigby2d python3 rigby2d/test_mcp.py

The server is started, initialized, its tool list is read, and
``inspect_project`` is called on ``ralle-5s.rigby``.
"""
from __future__ import annotations

import json
import os
import select
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
RIGBY = Path(os.environ.get("RIGBY2D_HOME", "/tmp/rigby2d-check"))
PROJECT = HERE / "ralle-5s.rigby"


def main() -> int:
    server = RIGBY / "src" / "mcp" / "server.js"
    if not server.is_file():
        print(f"Rigby2D MCP server not found: {server}", file=sys.stderr)
        return 2
    process = subprocess.Popen(
        ["node", str(server), "--root", str(HERE)],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        text=True,
    )

    def send(message: dict) -> None:
        assert process.stdin is not None
        process.stdin.write(json.dumps(message) + "\n")
        process.stdin.flush()

    def receive() -> dict:
        assert process.stdout is not None
        ready, _, _ = select.select([process.stdout], [], [], 15)
        if not ready:
            raise TimeoutError("no response from Rigby2D MCP server")
        line = process.stdout.readline()
        if not line.strip():
            raise RuntimeError("empty response from Rigby2D MCP server")
        return json.loads(line)

    try:
        send({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
            "protocolVersion": "2024-11-05",
            "capabilities": {},
            "clientInfo": {"name": "wildwechsel-smoke-test", "version": "0.1"},
        }})
        init = receive()["result"]["serverInfo"]
        send({"jsonrpc": "2.0", "method": "notifications/initialized"})
        send({"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}})
        tools = receive()["result"]["tools"]
        send({"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {
            "name": "inspect_project",
            "arguments": {"path": str(PROJECT)},
        }})
        result = receive()["result"]["content"][0]["text"]
        print(f"server: {init['name']} {init['version']}")
        print(f"tools:  {len(tools)}")
        print(result)
        return 0
    finally:
        process.terminate()
        process.wait(timeout=10)


if __name__ == "__main__":
    raise SystemExit(main())
