"""Entrypoint for the RepoMind MCP server.

    python -m app.mcp                      # stdio (token from REPOMIND_API_TOKEN)
    python -m app.mcp --http --port 9000   # streamable-HTTP (token per request)
"""

from __future__ import annotations

import argparse

from app.mcp.server import http_app, run_stdio


def main() -> None:
    parser = argparse.ArgumentParser(prog="app.mcp", description="RepoMind MCP server")
    parser.add_argument("--http", action="store_true", help="serve streamable-HTTP instead of stdio")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=9000)
    args = parser.parse_args()

    if args.http:
        import uvicorn

        uvicorn.run(http_app(), host=args.host, port=args.port)
    else:
        run_stdio()


if __name__ == "__main__":
    main()
