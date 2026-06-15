"""Run SmartPark Stage 3 MCP-style server."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import uvicorn


sys.path.insert(0, str(Path(__file__).parent.parent))


def main() -> None:
    host = os.getenv("MCP_SERVER_HOST", "127.0.0.1")
    port = int(os.getenv("MCP_SERVER_PORT", "8100"))
    uvicorn.run("src.mcp_server:app", host=host, port=port, reload=False)


if __name__ == "__main__":
    main()