"""
Graph builder for RepoGraph.
Constructs the code knowledge graph from parse results and supports incremental updates.
"""

from __future__ import annotations

import hashlib
import json
import os
from typing import Optional

from ..parser.base import ParseResult
from .models import CodeGraph, GraphEdge, GraphNode
from .storage import GraphStorage


class GraphBuilder:
    """Builds and manages the code knowledge graph."""

    def __init__(self, db_path: str = ".repograph/graph.db") -> None:
        """Initialize the graph builder.

        Args:
            db_path: Path to the SQLite database file.
        """
        self.storage = GraphStorage(db_path)
        self._graph: Optional[CodeGraph] = None

    def build_from_parse_results(self, results: list[ParseResult]) -> CodeGraph:
        """Build a complete graph from a list of parse results.

        Args:
            results: List of parse results from language parsers.

        Returns:
            The constructed CodeGraph.
        """
        graph = CodeGraph()

        for result in results:
            self._add_parse_result(graph, result)

        return graph

    def _add_parse_result(self, graph: CodeGraph, result: ParseResult) -> None:
        """Add a single parse result to the graph."""
        for node in result.nodes:
            graph_node = GraphNode(
                name=node.name,
                node_type=node.node_type.value,
                file_path=node.file_path,
                line_number=node.line_number,
                end_line=node.end_line,
                signature=node.signature,
                docstring=node.docstring,
                decorators=json.dumps(node.decorators),
                parent=node.parent,
                metadata=json.dumps(node.metadata),
            )
            graph.nodes.append(graph_node)

        for edge in result.edges:
            graph_edge = GraphEdge(
                source=edge.source,
                target=edge.target,
                edge_type=edge.edge_type.value,
                file_path=edge.file_path,
                line_number=edge.line_number,
                metadata=json.dumps(edge.metadata),
            )
            graph.edges.append(graph_edge)

    def index_directory(
        self,
        root_path: str,
        incremental: bool = True,
        verbose: bool = False,
    ) -> CodeGraph:
        """Index a directory and build the code knowledge graph.

        Args:
            root_path: Root directory of the code repository.
            incremental: If True, only re-parse changed files.
            verbose: If True, print progress information.

        Returns:
            The constructed CodeGraph.
        """
        from ..parser import get_parser

        root_path = os.path.abspath(root_path)
        if not os.path.isdir(root_path):
            raise ValueError(f"Not a directory: {root_path}")

        # Initialize storage
        self.storage.init_db()

        # Get file hashes for incremental update
        old_hashes: dict[str, str] = {}
        if incremental:
            old_hashes = self.storage.get_file_hashes()

        # Walk the directory
        new_hashes: dict[str, str] = {}
        results: list[ParseResult] = []
        skipped = 0
        parsed = 0

        for dirpath, dirnames, filenames in os.walk(root_path):
            # Skip hidden directories and common non-source directories
            dirnames[:] = [
                d for d in dirnames
                if not d.startswith(".")
                and d not in (
                    "node_modules", "venv", ".venv", "env", "__pycache__",
                    "dist", "build", "target", ".git", ".idea", ".vscode",
                    "vendor", "third_party", "third-party",
                )
            ]

            for filename in filenames:
                file_path = os.path.join(dirpath, filename)

                # Check if we have a parser for this file
                parser = get_parser(file_path)
                if parser is None:
                    continue

                # Compute file hash
                try:
                    file_hash = self._compute_file_hash(file_path)
                except (OSError, IOError):
                    continue

                new_hashes[file_path] = file_hash

                # Skip unchanged files in incremental mode
                if incremental and old_hashes.get(file_path) == file_hash:
                    skipped += 1
                    continue

                # Parse the file
                try:
                    with open(file_path, "r", encoding="utf-8", errors="replace") as f:
                        source = f.read()

                    result = parser.parse(source, file_path)
                    results.append(result)
                    parsed += 1

                    if verbose:
                        print(f"  Parsed: {file_path}")

                except Exception as e:
                    if verbose:
                        print(f"  Error parsing {file_path}: {e}")

        if verbose:
            print(f"  Parsed {parsed} files, skipped {skipped} unchanged files")

        # Build graph from results
        graph = self.build_from_parse_results(results)

        # Merge with existing data for incremental updates
        if incremental and skipped > 0:
            existing_graph = self.storage.load_graph()
            # Remove nodes/edges from skipped files and add new ones
            skipped_files = set(old_hashes.keys()) - set(new_hashes.keys())
            if skipped_files:
                graph.nodes = [
                    n for n in existing_graph.nodes
                    if n.file_path not in skipped_files
                ] + graph.nodes
                graph.edges = [
                    e for e in existing_graph.edges
                    if e.file_path not in skipped_files
                ] + graph.edges
            else:
                # Add existing nodes/edges for unchanged files
                changed_files = {r.file_path for r in results}
                existing_nodes = [
                    n for n in existing_graph.nodes
                    if n.file_path not in changed_files
                ]
                existing_edges = [
                    e for e in existing_graph.edges
                    if e.file_path not in changed_files
                ]
                graph.nodes = existing_nodes + graph.nodes
                graph.edges = existing_edges + graph.edges

        # Store graph and hashes
        self.storage.save_graph(graph)
        self.storage.save_file_hashes(new_hashes)

        # Store metadata
        graph.metadata = {
            "root_path": root_path,
            "total_files_indexed": parsed + skipped,
            "last_indexed": new_hashes and max(new_hashes.keys()) or "",
        }
        self.storage.save_metadata(graph.metadata)

        self._graph = graph
        return graph

    def load_graph(self) -> CodeGraph:
        """Load the graph from storage.

        Returns:
            The loaded CodeGraph.
        """
        self._graph = self.storage.load_graph()
        return self._graph

    def get_graph(self) -> CodeGraph:
        """Get the current graph, loading from storage if necessary.

        Returns:
            The current CodeGraph.
        """
        if self._graph is None:
            self._graph = self.storage.load_graph()
        return self._graph

    def clear(self) -> None:
        """Clear all stored graph data."""
        self.storage.clear()
        self._graph = None

    def export_json(self, output_path: str) -> None:
        """Export the graph as JSON.

        Args:
            output_path: Path to write the JSON file.
        """
        graph = self.get_graph()
        data = graph.to_dict()

        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

    def export_dot(self, output_path: str) -> None:
        """Export the graph as Graphviz DOT format.

        Args:
            output_path: Path to write the DOT file.
        """
        graph = self.get_graph()

        lines: list[str] = [
            "digraph CodeGraph {",
            "  rankdir=LR;",
            "  node [shape=box, fontname=\"Helvetica\"];",
            "  edge [fontname=\"Helvetica\"];",
            "",
        ]

        # Define node styles by type
        type_styles = {
            "file": "[shape=note, style=filled, fillcolor=#fffacd]",
            "class": "[shape=box, style=filled, fillcolor=#add8e6]",
            "function": "[shape=ellipse, style=filled, fillcolor=#90ee90]",
            "method": "[shape=ellipse, style=filled, fillcolor=#98fb98]",
            "variable": "[shape=diamond, style=filled, fillcolor=#ffa07a]",
            "import": "[shape=parallelogram, style=filled, fillcolor=#d3d3d3]",
            "module": "[shape=folder, style=filled, fillcolor=#ffe4b5]",
        }

        # Write nodes (deduplicate by name)
        seen_names: set[str] = set()
        for node in graph.nodes:
            if node.name in seen_names:
                continue
            seen_names.add(node.name)

            safe_name = self._dot_safe_name(node.name)
            style = type_styles.get(node.node_type, "")
            label = node.name
            if node.signature:
                label = f"{node.name}\\n{node.signature}"

            lines.append(f'  {safe_name} {style} label="{label}";')

        lines.append("")

        # Write edges
        edge_colors = {
            "calls": "#2e8b57",
            "imports": "#4169e1",
            "inherits": "#dc143c",
            "contains": "#696969",
            "implements": "#ff8c00",
            "decorates": "#9370db",
        }

        for edge in graph.edges:
            safe_source = self._dot_safe_name(edge.source)
            safe_target = self._dot_safe_name(edge.target)
            color = edge_colors.get(edge.edge_type, "#000000")
            label = edge.edge_type

            lines.append(
                f'  {safe_source} -> {safe_target} '
                f'[color="{color}", label="{label}"];'
            )

        lines.append("}")

        with open(output_path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))

    @staticmethod
    def _compute_file_hash(file_path: str) -> str:
        """Compute SHA256 hash of a file."""
        h = hashlib.sha256()
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(8192), b""):
                h.update(chunk)
        return h.hexdigest()

    @staticmethod
    def _dot_safe_name(name: str) -> str:
        """Convert a name to a DOT-safe identifier."""
        # Replace non-alphanumeric characters with underscores
        safe = "".join(c if c.isalnum() or c == "_" else "_" for c in name)
        # Ensure it starts with a letter or underscore
        if safe and safe[0].isdigit():
            safe = "_" + safe
        return safe or "_unknown"
