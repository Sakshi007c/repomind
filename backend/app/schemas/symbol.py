from __future__ import annotations

import uuid

from pydantic import BaseModel


class SymbolSummary(BaseModel):
    """Lightweight symbol row for browse/search lists and graph neighbors."""

    id: uuid.UUID
    name: str
    qualified_name: str
    kind: str
    path: str
    start_line: int
    end_line: int
    signature: str | None = None

    model_config = {"from_attributes": True}


class SymbolDetail(SymbolSummary):
    """A single symbol with its docstring and reconstructed source."""

    docstring: str | None = None
    source: str | None = None


class RelatedEdge(BaseModel):
    """A graph neighbour of a symbol, with the edge that connects them."""

    edge_type: str
    direction: str  # "outgoing" (this -> neighbour) | "incoming" (neighbour -> this)
    symbol: SymbolSummary
