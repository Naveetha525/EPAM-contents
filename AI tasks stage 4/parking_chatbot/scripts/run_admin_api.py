"""
Run SmartPark Admin REST API for Stage 2 human-in-the-loop decisions.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import uvicorn


sys.path.insert(0, str(Path(__file__).parent.parent))


def main() -> None:
    host = os.getenv("ADMIN_API_HOST", "127.0.0.1")
    port = int(os.getenv("ADMIN_API_PORT", "8000"))
    uvicorn.run("src.admin_api:app", host=host, port=port, reload=False)


if __name__ == "__main__":
    main()
