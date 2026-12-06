"""Shared string constants / lightweight enums used across models & services."""

from __future__ import annotations

from enum import StrEnum


class RepoStatus(StrEnum):
    QUEUED = "queued"
    CLONING = "cloning"
    PARSING = "parsing"
    EMBEDDING = "embedding"
    READY = "ready"
    FAILED = "failed"


class SymbolKind(StrEnum):
    FUNCTION = "function"
    METHOD = "method"
    CLASS = "class"
    INTERFACE = "interface"
    VARIABLE = "variable"
    MODULE = "module"


class EdgeType(StrEnum):
    IMPORT = "import"
    REFERENCE = "reference"
    CALL = "call"
    CONTAINS = "contains"


class AuthorType(StrEnum):
    HUMAN = "human"
    AGENT = "agent"


class MemorySource(StrEnum):
    DASHBOARD = "dashboard"
    MCP = "mcp"


# Languages we parse with tree-sitter (grammar name -> file extensions).
SUPPORTED_LANGUAGES: dict[str, tuple[str, ...]] = {
    "python": (".py",),
    "javascript": (".js", ".jsx", ".mjs", ".cjs"),
    "typescript": (".ts",),
    "tsx": (".tsx",),
}

# Directories never worth indexing.
IGNORED_DIRS = frozenset(
    {
        ".git",
        "node_modules",
        "venv",
        ".venv",
        "dist",
        "build",
        "__pycache__",
        ".next",
        ".turbo",
        "vendor",
        "target",
        ".mypy_cache",
        ".pytest_cache",
        "coverage",
        ".idea",
        ".vscode",
    }
)
