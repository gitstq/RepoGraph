"""
Data models for the code knowledge graph.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class GraphNode:
    """A node in the code knowledge graph."""

    id: int = 0  # Database ID
    name: str = ""
    node_type: str = ""  # file, class, function, method, variable, import, module
    file_path: str = ""
    line_number: int = 0
    end_line: int = 0
    signature: str = ""
    docstring: str = ""
    decorators: str = ""  # JSON-encoded list
    parent: Optional[str] = None
    metadata: str = ""  # JSON-encoded dict

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        import json

        return {
            "id": self.id,
            "name": self.name,
            "node_type": self.node_type,
            "file_path": self.file_path,
            "line_number": self.line_number,
            "end_line": self.end_line,
            "signature": self.signature,
            "docstring": self.docstring,
            "decorators": json.loads(self.decorators) if self.decorators else [],
            "parent": self.parent,
            "metadata": json.loads(self.metadata) if self.metadata else {},
        }


@dataclass
class GraphEdge:
    """An edge (relationship) in the code knowledge graph."""

    id: int = 0  # Database ID
    source: str = ""
    target: str = ""
    edge_type: str = ""  # calls, imports, inherits, contains, implements, decorates
    file_path: str = ""
    line_number: int = 0
    metadata: str = ""  # JSON-encoded dict

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        import json

        return {
            "id": self.id,
            "source": self.source,
            "target": self.target,
            "edge_type": self.edge_type,
            "file_path": self.file_path,
            "line_number": self.line_number,
            "metadata": json.loads(self.metadata) if self.metadata else {},
        }


@dataclass
class CodeGraph:
    """The complete code knowledge graph."""

    nodes: list[GraphNode] = field(default_factory=list)
    edges: list[GraphEdge] = field(default_factory=list)
    metadata: dict = field(default_factory=dict)

    def get_node_by_name(self, name: str) -> Optional[GraphNode]:
        """Find a node by its name."""
        for node in self.nodes:
            if node.name == name:
                return node
        return None

    def get_nodes_by_type(self, node_type: str) -> list[GraphNode]:
        """Get all nodes of a specific type."""
        return [n for n in self.nodes if n.node_type == node_type]

    def get_nodes_by_file(self, file_path: str) -> list[GraphNode]:
        """Get all nodes belonging to a specific file."""
        return [n for n in self.nodes if n.file_path == file_path]

    def get_edges_from(self, source: str) -> list[GraphEdge]:
        """Get all edges originating from a node."""
        return [e for e in self.edges if e.source == source]

    def get_edges_to(self, target: str) -> list[GraphEdge]:
        """Get all edges pointing to a node."""
        return [e for e in self.edges if e.target == target]

    def get_edges_by_type(self, edge_type: str) -> list[GraphEdge]:
        """Get all edges of a specific type."""
        return [e for e in self.edges if e.edge_type == edge_type]

    def get_call_graph(self, func_name: str, depth: int = 1) -> dict:
        """Build a call graph starting from a function, up to a given depth."""
        result: dict = {
            "name": func_name,
            "calls": [],
        }

        if depth <= 0:
            return result

        direct_calls = [
            e.target for e in self.get_edges_from(func_name)
            if e.edge_type == "calls"
        ]

        for call in direct_calls:
            sub_graph = self.get_call_graph(call, depth - 1)
            result["calls"].append(sub_graph)

        return result

    def get_dependency_graph(self, file_path: str) -> dict:
        """Build a dependency graph for a file."""
        imports = [
            e.target for e in self.get_edges_from(file_path)
            if e.edge_type == "imports"
        ]
        imported_by = [
            e.source for e in self.get_edges_to(file_path)
            if e.edge_type == "imports"
        ]
        return {
            "file": file_path,
            "imports": imports,
            "imported_by": imported_by,
        }

    def get_stats(self) -> dict:
        """Compute statistics about the graph."""
        file_nodes = self.get_nodes_by_type("file")
        class_nodes = self.get_nodes_by_type("class")
        func_nodes = self.get_nodes_by_type("function")
        method_nodes = self.get_nodes_by_type("method")
        import_nodes = self.get_nodes_by_type("import")
        var_nodes = self.get_nodes_by_type("variable")

        total_lines = 0
        for node in file_nodes:
            import json
            meta = json.loads(node.metadata) if node.metadata else {}
            total_lines += meta.get("total_lines", 0)

        languages: dict[str, int] = {}
        for node in file_nodes:
            import os
            _, ext = os.path.splitext(node.file_path)
            languages[ext] = languages.get(ext, 0) + 1

        return {
            "total_files": len(file_nodes),
            "total_classes": len(class_nodes),
            "total_functions": len(func_nodes),
            "total_methods": len(method_nodes),
            "total_imports": len(import_nodes),
            "total_variables": len(var_nodes),
            "total_nodes": len(self.nodes),
            "total_edges": len(self.edges),
            "total_lines": total_lines,
            "languages": languages,
        }

    def to_dict(self) -> dict:
        """Convert the entire graph to a dictionary."""
        return {
            "metadata": self.metadata,
            "nodes": [n.to_dict() for n in self.nodes],
            "edges": [e.to_dict() for e in self.edges],
            "stats": self.get_stats(),
        }
