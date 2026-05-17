"""
Base parser class for all language parsers.
Defines the interface and common data structures for code parsing.
"""

from __future__ import annotations

import re
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


class NodeType(str, Enum):
    """Types of code nodes that can be extracted."""

    FILE = "file"
    CLASS = "class"
    FUNCTION = "function"
    METHOD = "method"
    VARIABLE = "variable"
    IMPORT = "import"
    MODULE = "module"


class EdgeType(str, Enum):
    """Types of relationships between code nodes."""

    CALLS = "calls"
    IMPORTS = "imports"
    INHERITS = "inherits"
    CONTAINS = "contains"
    IMPLEMENTS = "implements"
    DECORATES = "decorates"


@dataclass
class CodeNode:
    """Represents a node in the code graph."""

    name: str
    node_type: NodeType
    file_path: str
    line_number: int = 0
    end_line: int = 0
    signature: str = ""
    docstring: str = ""
    decorators: list[str] = field(default_factory=list)
    parent: Optional[str] = None  # Parent scope name (e.g., class for a method)
    metadata: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        """Convert to dictionary for serialization."""
        return {
            "name": self.name,
            "node_type": self.node_type.value,
            "file_path": self.file_path,
            "line_number": self.line_number,
            "end_line": self.end_line,
            "signature": self.signature,
            "docstring": self.docstring,
            "decorators": self.decorators,
            "parent": self.parent,
            "metadata": self.metadata,
        }


@dataclass
class CodeEdge:
    """Represents an edge (relationship) in the code graph."""

    source: str  # Source node name
    target: str  # Target node name
    edge_type: EdgeType
    file_path: str = ""
    line_number: int = 0
    metadata: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        """Convert to dictionary for serialization."""
        return {
            "source": self.source,
            "target": self.target,
            "edge_type": self.edge_type.value,
            "file_path": self.file_path,
            "line_number": self.line_number,
            "metadata": self.metadata,
        }


@dataclass
class ParseResult:
    """Result of parsing a source file."""

    file_path: str
    language: str
    nodes: list[CodeNode] = field(default_factory=list)
    edges: list[CodeEdge] = field(default_factory=list)
    total_lines: int = 0
    errors: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        """Convert to dictionary for serialization."""
        return {
            "file_path": self.file_path,
            "language": self.language,
            "nodes": [n.to_dict() for n in self.nodes],
            "edges": [e.to_dict() for e in self.edges],
            "total_lines": self.total_lines,
            "errors": self.errors,
        }


class BaseParser(ABC):
    """Abstract base class for all language parsers."""

    # Language identifier
    language: str = "unknown"

    # File extensions this parser handles
    extensions: list[str] = []

    # Patterns for single-line comments
    single_line_comment: str = r""

    # Patterns for multi-line comments (start, end)
    multi_line_comment_start: str = ""
    multi_line_comment_end: str = ""

    def strip_comments(self, source: str) -> str:
        """Remove comments from source code while preserving line numbers."""
        lines = source.split("\n")
        result: list[str] = []

        in_multiline = False
        for line in lines:
            if in_multiline:
                end_idx = line.find(self.multi_line_comment_end)
                if end_idx != -1:
                    in_multiline = False
                    # Keep the part after the comment end
                    line = line[end_idx + len(self.multi_line_comment_end):]
                else:
                    result.append("")
                    continue

            # Remove multi-line comment starts
            start_idx = line.find(self.multi_line_comment_start)
            while start_idx != -1:
                end_idx = line.find(self.multi_line_comment_end, start_idx)
                if end_idx != -1:
                    line = line[:start_idx] + line[end_idx + len(self.multi_line_comment_end):]
                    start_idx = line.find(self.multi_line_comment_start, start_idx)
                else:
                    line = line[:start_idx]
                    in_multiline = True
                    break

            # Remove single-line comments
            if self.single_line_comment and not in_multiline:
                idx = line.find(self.single_line_comment)
                if idx != -1:
                    # Check if the comment marker is inside a string
                    before = line[:idx]
                    single_quotes = before.count("'") - before.count("\\'")
                    double_quotes = before.count('"') - before.count('\\"')
                    if single_quotes % 2 == 0 and double_quotes % 2 == 0:
                        line = before

            result.append(line)

        return "\n".join(result)

    def count_lines(self, source: str) -> int:
        """Count non-empty lines in source code."""
        return sum(1 for line in source.split("\n") if line.strip())

    def extract_docstring(self, lines: list[str], start_line: int) -> str:
        """Extract docstring/comment block following a definition at start_line."""
        # Clamp start_line to valid range
        if start_line < 0:
            start_line = 0
        if start_line >= len(lines):
            return ""

        # Look at the next few lines for a docstring or comment block
        doc_lines: list[str] = []
        for i in range(start_line, min(start_line + 10, len(lines))):
            stripped = lines[i].strip()
            if not stripped:
                if doc_lines:
                    break
                continue
            # Triple-quoted docstring (Python)
            if '"""' in stripped or "'''" in stripped:
                quote = '"""' if '"""' in stripped else "'''"
                if stripped.count(quote) >= 2:
                    # Single-line docstring
                    doc = stripped.replace(quote, "").strip()
                    if doc:
                        doc_lines.append(doc)
                    break
                else:
                    # Multi-line docstring
                    doc_lines.append(stripped.split(quote, 1)[1].strip())
                    for j in range(i + 1, len(lines)):
                        if quote in lines[j]:
                            end_part = lines[j].split(quote, 1)[0].strip()
                            if end_part:
                                doc_lines.append(end_part)
                            break
                        doc_lines.append(lines[j].strip())
                    break
            # JSDoc / JavaDoc style
            if stripped.startswith("/**"):
                doc_lines.append(stripped.lstrip("/* *"))
                for j in range(i + 1, len(lines)):
                    s = lines[j].strip()
                    if s.startswith("*/"):
                        break
                    doc_lines.append(s.lstrip(" *"))
                break
            # Single-line comment doc
            if stripped.startswith("#") or stripped.startswith("//"):
                doc_lines.append(stripped.lstrip("#/ ").strip())
                continue
            # If we hit code, stop
            break

        return "\n".join(doc_lines).strip()

    @abstractmethod
    def parse(self, source: str, file_path: str) -> ParseResult:
        """
        Parse source code and extract structural information.

        Args:
            source: The source code text.
            file_path: Path to the source file.

        Returns:
            A ParseResult containing extracted nodes and edges.
        """
        ...
