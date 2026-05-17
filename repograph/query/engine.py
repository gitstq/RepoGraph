"""
Query engine for RepoGraph.
Supports various query types for exploring the code knowledge graph.
"""

from __future__ import annotations

import json
import re
from typing import Any, Optional

from ..graph.models import CodeGraph, GraphNode


class QueryResult:
    """Container for query results."""

    def __init__(
        self,
        query_type: str,
        data: Any = None,
        message: str = "",
        error: str = "",
    ) -> None:
        self.query_type = query_type
        self.data = data if data is not None else []
        self.message = message
        self.error = error

    @property
    def is_empty(self) -> bool:
        """Check if the result has no data."""
        if isinstance(self.data, list):
            return len(self.data) == 0
        if isinstance(self.data, dict):
            return len(self.data) == 0
        return self.data is None

    @property
    def is_error(self) -> bool:
        """Check if the result contains an error."""
        return bool(self.error)

    def to_dict(self) -> dict:
        """Convert to dictionary for JSON serialization."""
        return {
            "query_type": self.query_type,
            "data": self.data,
            "message": self.message,
            "error": self.error,
        }


class QueryEngine:
    """Engine for executing queries against the code knowledge graph."""

    def __init__(self, graph: CodeGraph) -> None:
        """Initialize the query engine.

        Args:
            graph: The code knowledge graph to query.
        """
        self.graph = graph

    def execute(self, query_type: str, *args: str, **kwargs: Any) -> QueryResult:
        """Execute a query.

        Args:
            query_type: The type of query to execute.
            *args: Positional arguments for the query.
            **kwargs: Keyword arguments for the query.

        Returns:
            A QueryResult containing the results.
        """
        handler = {
            "find-function": self.find_function,
            "find-class": self.find_class,
            "list-imports": self.list_imports,
            "call-graph": self.call_graph,
            "deps": self.deps,
            "stats": self.stats,
            "export": self.export,
            "find": self.find,
            "help": self.help,
        }.get(query_type)

        if handler is None:
            return QueryResult(
                query_type=query_type,
                error=f"Unknown query type: {query_type}. "
                      f"Available: find-function, find-class, list-imports, "
                      f"call-graph, deps, stats, export, find, help",
            )

        try:
            return handler(*args, **kwargs)
        except Exception as e:
            return QueryResult(query_type=query_type, error=str(e))

    def find_function(self, pattern: str, **kwargs: Any) -> QueryResult:
        """Find functions by name or regex pattern.

        Args:
            pattern: Function name or regex pattern to search for.
        """
        try:
            regex = re.compile(pattern, re.IGNORECASE)
        except re.error as e:
            return QueryResult("find-function", error=f"Invalid regex: {e}")

        results = []
        for node in self.graph.nodes:
            if node.node_type in ("function", "method") and regex.search(node.name):
                results.append(node.to_dict())

        message = f"Found {len(results)} function(s) matching '{pattern}'"
        return QueryResult("find-function", data=results, message=message)

    def find_class(self, pattern: str, **kwargs: Any) -> QueryResult:
        """Find classes by name or regex pattern.

        Args:
            pattern: Class name or regex pattern to search for.
        """
        try:
            regex = re.compile(pattern, re.IGNORECASE)
        except re.error as e:
            return QueryResult("find-class", error=f"Invalid regex: {e}")

        results = []
        for node in self.graph.nodes:
            if node.node_type == "class" and regex.search(node.name):
                results.append(node.to_dict())

        message = f"Found {len(results)} class(es) matching '{pattern}'"
        return QueryResult("find-class", data=results, message=message)

    def find(self, pattern: str, **kwargs: Any) -> QueryResult:
        """Find any node by name or regex pattern.

        Args:
            pattern: Node name or regex pattern to search for.
        """
        try:
            regex = re.compile(pattern, re.IGNORECASE)
        except re.error as e:
            return QueryResult("find", error=f"Invalid regex: {e}")

        results = []
        for node in self.graph.nodes:
            if node.node_type not in ("file", "import") and regex.search(node.name):
                results.append(node.to_dict())

        message = f"Found {len(results)} node(s) matching '{pattern}'"
        return QueryResult("find", data=results, message=message)

    def list_imports(self, file_path: str, **kwargs: Any) -> QueryResult:
        """List imports for a file or module.

        Args:
            file_path: File path or module name to list imports for.
        """
        results = []
        for edge in self.graph.edges:
            if edge.edge_type == "imports" and edge.source == file_path:
                results.append(edge.to_dict())

        if not results:
            # Try partial match
            for edge in self.graph.edges:
                if edge.edge_type == "imports" and file_path in edge.source:
                    results.append(edge.to_dict())

        message = f"Found {len(results)} import(s) for '{file_path}'"
        return QueryResult("list-imports", data=results, message=message)

    def call_graph(self, func_name: str, depth: int = 1, **kwargs: Any) -> QueryResult:
        """Get the call graph for a function.

        Args:
            func_name: Name of the function.
            depth: Depth of the call graph to traverse.
        """
        graph_data = self.graph.get_call_graph(func_name, depth)

        if not graph_data.get("calls"):
            # Check if the function exists
            node = self.graph.get_node_by_name(func_name)
            if node is None:
                return QueryResult(
                    "call-graph",
                    error=f"Function '{func_name}' not found in the graph",
                )

        message = f"Call graph for '{func_name}' (depth={depth})"
        return QueryResult("call-graph", data=graph_data, message=message)

    def deps(self, file_path: str = "", **kwargs: Any) -> QueryResult:
        """Get dependency information for a file or list all dependencies.

        Args:
            file_path: File path to get dependencies for. If empty, lists all.
        """
        if not file_path:
            # List all file-level dependencies
            all_deps = {}
            for node in self.graph.get_nodes_by_type("file"):
                dep_data = self.graph.get_dependency_graph(node.name)
                if dep_data["imports"] or dep_data["imported_by"]:
                    all_deps[node.name] = dep_data
            message = f"All file dependencies ({len(all_deps)} files with dependencies)"
            return QueryResult("deps", data=all_deps, message=message)

        dep_data = self.graph.get_dependency_graph(file_path)

        if not dep_data["imports"] and not dep_data["imported_by"]:
            # Try partial match
            for node in self.graph.get_nodes_by_type("file"):
                if file_path in node.name:
                    dep_data = self.graph.get_dependency_graph(node.name)
                    break

        message = f"Dependencies for '{file_path}'"
        return QueryResult("deps", data=dep_data, message=message)

    def stats(self, **kwargs: Any) -> QueryResult:
        """Get repository statistics."""
        stats_data = self.graph.get_stats()
        return QueryResult("stats", data=stats_data, message="Repository statistics")

    def export(self, format_type: str = "json", **kwargs: Any) -> QueryResult:
        """Export the graph in the specified format.

        Args:
            format_type: Export format ('json' or 'dict').
        """
        if format_type == "json":
            return QueryResult("export", data=json.dumps(self.graph.to_dict(), indent=2, ensure_ascii=False))
        elif format_type == "dict":
            return QueryResult("export", data=self.graph.to_dict())
        else:
            return QueryResult("export", error=f"Unknown export format: {format_type}")

    def help(self, **kwargs: Any) -> QueryResult:
        """Get help information about available queries."""
        help_text = {
            "queries": [
                {
                    "name": "find-function <pattern>",
                    "description": "Find functions by name or regex pattern",
                    "example": "find-function parse",
                },
                {
                    "name": "find-class <pattern>",
                    "description": "Find classes by name or regex pattern",
                    "example": "find-class Parser",
                },
                {
                    "name": "find <pattern>",
                    "description": "Find any node (function, class, variable) by name or regex",
                    "example": "find build",
                },
                {
                    "name": "list-imports <file>",
                    "description": "List imports for a file or module",
                    "example": "list-imports main.py",
                },
                {
                    "name": "call-graph <func> [depth]",
                    "description": "Show the call graph for a function",
                    "example": "call-graph main 2",
                },
                {
                    "name": "deps <file>",
                    "description": "Show dependency information for a file",
                    "example": "deps main.py",
                },
                {
                    "name": "stats",
                    "description": "Show repository statistics",
                    "example": "stats",
                },
                {
                    "name": "export [json|dict]",
                    "description": "Export the graph data",
                    "example": "export json",
                },
                {
                    "name": "help",
                    "description": "Show this help message",
                    "example": "help",
                },
            ]
        }
        return QueryResult("help", data=help_text, message="Available queries")
