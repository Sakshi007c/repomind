"""RepoMind MCP server package.

Exposes the indexed code graph, grounded search and the durable memory layer
to any MCP-speaking agent (Claude Desktop, Cursor, ...). This is the
tool-agnostic surface: knowledge written here survives tool and session
switches.

NOTE: `import mcp` inside this package resolves to the installed top-level
`mcp` SDK (absolute imports), never to this `app.mcp` package.
"""

from app.mcp.server import build_mcp, http_app, run_stdio

__all__ = ["build_mcp", "http_app", "run_stdio"]
