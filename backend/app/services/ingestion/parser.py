"""Tree-sitter parsing: source file -> symbols (+ referenced names).

Supports Python, JavaScript, TypeScript and TSX. We extract a pragmatic
symbol set (functions, methods, classes, interfaces, top-level arrow
functions) with container nesting, plus the set of identifier names each
symbol references — used later to build REFERENCE edges in the code graph.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from functools import lru_cache

from tree_sitter import Parser
from tree_sitter_language_pack import get_language

from app.constants import SymbolKind
from app.logging_config import get_logger

log = get_logger("app.ingestion.parser")


@lru_cache(maxsize=8)
def _get_parser(language: str) -> Parser:
    lang = get_language(language)
    try:
        return Parser(lang)
    except TypeError:  # older/newer core API fallback
        p = Parser()
        p.language = lang
        return p

# node.type -> SymbolKind, per grammar.
_DEFS: dict[str, dict[str, str]] = {
    "python": {
        "function_definition": SymbolKind.FUNCTION,
        "class_definition": SymbolKind.CLASS,
    },
    "javascript": {
        "function_declaration": SymbolKind.FUNCTION,
        "generator_function_declaration": SymbolKind.FUNCTION,
        "class_declaration": SymbolKind.CLASS,
        "method_definition": SymbolKind.METHOD,
    },
    "typescript": {
        "function_declaration": SymbolKind.FUNCTION,
        "generator_function_declaration": SymbolKind.FUNCTION,
        "class_declaration": SymbolKind.CLASS,
        "abstract_class_declaration": SymbolKind.CLASS,
        "method_definition": SymbolKind.METHOD,
        "method_signature": SymbolKind.METHOD,
        "interface_declaration": SymbolKind.INTERFACE,
        "type_alias_declaration": SymbolKind.VARIABLE,
        "enum_declaration": SymbolKind.CLASS,
    },
}
_DEFS["tsx"] = _DEFS["typescript"]

_VAR_DECL = {"lexical_declaration", "variable_declaration"}
_FUNC_VALUES = {"arrow_function", "function", "function_expression", "generator_function"}
_CONTAINERS = {SymbolKind.CLASS, SymbolKind.INTERFACE}

_STOPWORDS = frozenset(
    {
        "self", "this", "cls", "true", "false", "none", "null", "return", "const",
        "let", "var", "function", "class", "def", "import", "from", "export",
        "async", "await", "if", "else", "for", "while", "in", "of", "new",
        "string", "number", "boolean", "void", "any", "type", "interface",
    }
)
_MAX_REFS = 80


@dataclass
class ParsedSymbol:
    kind: str
    name: str
    qualified_name: str
    signature: str | None
    docstring: str | None
    start_line: int
    end_line: int
    parent_qname: str | None
    referenced_names: set[str] = field(default_factory=set)


def _text(src: bytes, node) -> str:
    return src[node.start_byte : node.end_byte].decode("utf-8", "replace")


def _collect_identifiers(src: bytes, node, own_name: str) -> set[str]:
    out: set[str] = set()
    stack = [node]
    while stack and len(out) < _MAX_REFS:
        n = stack.pop()
        if n.type in ("identifier", "property_identifier", "type_identifier"):
            name = _text(src, n)
            low = name.lower()
            if name != own_name and low not in _STOPWORDS and len(name) > 1:
                out.add(name)
        stack.extend(n.children)
    return out


def _python_docstring(src: bytes, node) -> str | None:
    body = node.child_by_field_name("body")
    if not body:
        return None
    for child in body.named_children:
        if child.type == "expression_statement" and child.named_children:
            s = child.named_children[0]
            if s.type == "string":
                return _text(src, s).strip("\"'").strip()[:500]
        break
    return None


def _signature(src: bytes, node, name: str) -> str | None:
    params = node.child_by_field_name("parameters")
    if params:
        sig = f"{name}{_text(src, params)}"
        ret = node.child_by_field_name("return_type")
        if ret:
            sig += f" -> {_text(src, ret).lstrip(': ')}"
        return sig[:400]
    return None


def parse_source(path: str, language: str, source: bytes) -> list[ParsedSymbol]:
    defs = _DEFS.get(language)
    if defs is None:
        return []
    try:
        parser = _get_parser(language)
        tree = parser.parse(source)
    except Exception as exc:  # pragma: no cover - defensive
        log.warning("parse failed for %s: %s", path, exc)
        return []

    symbols: list[ParsedSymbol] = []
    seen_qnames: set[str] = set()

    def make(node, kind: str, name: str, parent_qname: str | None, sig: str | None) -> ParsedSymbol:
        base = parent_qname if parent_qname else path
        qname = f"{base}::{name}"
        if qname in seen_qnames:  # disambiguate overloads / repeated local names
            qname = f"{qname}#{node.start_point[0] + 1}"
        seen_qnames.add(qname)
        sym = ParsedSymbol(
            kind=kind,
            name=name,
            qualified_name=qname,
            signature=sig,
            docstring=_python_docstring(source, node) if language == "python" else None,
            start_line=node.start_point[0] + 1,
            end_line=node.end_point[0] + 1,
            parent_qname=parent_qname,
            referenced_names=_collect_identifiers(source, node, name),
        )
        symbols.append(sym)
        return sym

    def visit(node, parent_qname: str | None, parent_is_container: bool) -> None:
        t = node.type

        if language != "python" and t in _VAR_DECL:
            for decl in node.named_children:
                if decl.type != "variable_declarator":
                    continue
                nm = decl.child_by_field_name("name")
                val = decl.child_by_field_name("value")
                if nm and val and val.type in _FUNC_VALUES:
                    make(decl, SymbolKind.FUNCTION, _text(source, nm), parent_qname,
                         _text(source, decl).splitlines()[0][:200])
            for ch in node.children:
                visit(ch, parent_qname, parent_is_container)
            return

        kind = defs.get(t)
        if kind:
            nm = node.child_by_field_name("name")
            name = _text(source, nm) if nm else "<anonymous>"
            if parent_is_container and kind == SymbolKind.FUNCTION:
                kind = SymbolKind.METHOD
            sym = make(node, kind, name, parent_qname, _signature(source, node, name))
            is_container = kind in _CONTAINERS
            for ch in node.children:
                visit(ch, sym.qualified_name, is_container)
            return

        for ch in node.children:
            visit(ch, parent_qname, parent_is_container)

    visit(tree.root_node, None, False)
    return symbols
