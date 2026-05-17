"""
SQLite storage for the code knowledge graph.
Provides persistent storage for nodes, edges, and metadata.
"""

from __future__ import annotations

import json
import os
import sqlite3
from typing import Optional

from .models import CodeGraph, GraphEdge, GraphNode


class GraphStorage:
    """SQLite-based storage for the code knowledge graph."""

    def __init__(self, db_path: str = ".repograph/graph.db") -> None:
        """Initialize storage.

        Args:
            db_path: Path to the SQLite database file.
        """
        self.db_path = db_path
        self._conn: Optional[sqlite3.Connection] = None

    def _get_conn(self) -> sqlite3.Connection:
        """Get or create a database connection."""
        if self._conn is None:
            # Ensure the directory exists
            db_dir = os.path.dirname(self.db_path)
            if db_dir:
                os.makedirs(db_dir, exist_ok=True)

            self._conn = sqlite3.connect(self.db_path)
            self._conn.row_factory = sqlite3.Row
            self._conn.execute("PRAGMA journal_mode=WAL")
            self._conn.execute("PRAGMA foreign_keys=ON")
        return self._conn

    def init_db(self) -> None:
        """Initialize the database schema."""
        conn = self._get_conn()
        cursor = conn.cursor()

        # Create nodes table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS nodes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                node_type TEXT NOT NULL,
                file_path TEXT NOT NULL DEFAULT '',
                line_number INTEGER NOT NULL DEFAULT 0,
                end_line INTEGER NOT NULL DEFAULT 0,
                signature TEXT NOT NULL DEFAULT '',
                docstring TEXT NOT NULL DEFAULT '',
                decorators TEXT NOT NULL DEFAULT '[]',
                parent TEXT,
                metadata TEXT NOT NULL DEFAULT '{}',
                UNIQUE(name, node_type, file_path, line_number)
            )
        """)

        # Create edges table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS edges (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                source TEXT NOT NULL,
                target TEXT NOT NULL,
                edge_type TEXT NOT NULL,
                file_path TEXT NOT NULL DEFAULT '',
                line_number INTEGER NOT NULL DEFAULT 0,
                metadata TEXT NOT NULL DEFAULT '{}',
                UNIQUE(source, target, edge_type, file_path, line_number)
            )
        """)

        # Create metadata table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS metadata (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            )
        """)

        # Create file_hashes table for incremental updates
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS file_hashes (
                file_path TEXT PRIMARY KEY,
                file_hash TEXT NOT NULL
            )
        """)

        # Create indexes for common queries
        cursor.execute(
            "CREATE INDEX IF NOT EXISTS idx_nodes_name ON nodes(name)"
        )
        cursor.execute(
            "CREATE INDEX IF NOT EXISTS idx_nodes_type ON nodes(node_type)"
        )
        cursor.execute(
            "CREATE INDEX IF NOT EXISTS idx_nodes_file ON nodes(file_path)"
        )
        cursor.execute(
            "CREATE INDEX IF NOT EXISTS idx_edges_source ON edges(source)"
        )
        cursor.execute(
            "CREATE INDEX IF NOT EXISTS idx_edges_target ON edges(target)"
        )
        cursor.execute(
            "CREATE INDEX IF NOT EXISTS idx_edges_type ON edges(edge_type)"
        )
        cursor.execute(
            "CREATE INDEX IF NOT EXISTS idx_edges_file ON edges(file_path)"
        )

        conn.commit()

    def save_graph(self, graph: CodeGraph) -> None:
        """Save the graph to the database.

        Args:
            graph: The CodeGraph to save.
        """
        conn = self._get_conn()
        cursor = conn.cursor()

        # Clear existing data
        cursor.execute("DELETE FROM nodes")
        cursor.execute("DELETE FROM edges")

        # Insert nodes
        for node in graph.nodes:
            cursor.execute(
                """
                INSERT OR IGNORE INTO nodes
                    (name, node_type, file_path, line_number, end_line,
                     signature, docstring, decorators, parent, metadata)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    node.name,
                    node.node_type,
                    node.file_path,
                    node.line_number,
                    node.end_line,
                    node.signature,
                    node.docstring,
                    node.decorators,
                    node.parent,
                    node.metadata,
                ),
            )

        # Insert edges
        for edge in graph.edges:
            cursor.execute(
                """
                INSERT OR IGNORE INTO edges
                    (source, target, edge_type, file_path, line_number, metadata)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    edge.source,
                    edge.target,
                    edge.edge_type,
                    edge.file_path,
                    edge.line_number,
                    edge.metadata,
                ),
            )

        conn.commit()

    def load_graph(self) -> CodeGraph:
        """Load the graph from the database.

        Returns:
            The loaded CodeGraph.
        """
        conn = self._get_conn()
        cursor = conn.cursor()

        graph = CodeGraph()

        # Load nodes
        cursor.execute("SELECT * FROM nodes")
        for row in cursor.fetchall():
            node = GraphNode(
                id=row["id"],
                name=row["name"],
                node_type=row["node_type"],
                file_path=row["file_path"],
                line_number=row["line_number"],
                end_line=row["end_line"],
                signature=row["signature"],
                docstring=row["docstring"],
                decorators=row["decorators"],
                parent=row["parent"],
                metadata=row["metadata"],
            )
            graph.nodes.append(node)

        # Load edges
        cursor.execute("SELECT * FROM edges")
        for row in cursor.fetchall():
            edge = GraphEdge(
                id=row["id"],
                source=row["source"],
                target=row["target"],
                edge_type=row["edge_type"],
                file_path=row["file_path"],
                line_number=row["line_number"],
                metadata=row["metadata"],
            )
            graph.edges.append(edge)

        # Load metadata
        cursor.execute("SELECT * FROM metadata")
        for row in cursor.fetchall():
            graph.metadata[row["key"]] = row["value"]

        return graph

    def save_file_hashes(self, hashes: dict[str, str]) -> None:
        """Save file hashes for incremental updates.

        Args:
            hashes: Mapping of file paths to their SHA256 hashes.
        """
        conn = self._get_conn()
        cursor = conn.cursor()

        cursor.execute("DELETE FROM file_hashes")
        for file_path, file_hash in hashes.items():
            cursor.execute(
                "INSERT OR REPLACE INTO file_hashes (file_path, file_hash) VALUES (?, ?)",
                (file_path, file_hash),
            )

        conn.commit()

    def get_file_hashes(self) -> dict[str, str]:
        """Get stored file hashes.

        Returns:
            Mapping of file paths to their SHA256 hashes.
        """
        conn = self._get_conn()
        cursor = conn.cursor()

        cursor.execute("SELECT file_path, file_hash FROM file_hashes")
        return {row["file_path"]: row["file_hash"] for row in cursor.fetchall()}

    def save_metadata(self, metadata: dict[str, str]) -> None:
        """Save metadata key-value pairs.

        Args:
            metadata: Dictionary of metadata key-value pairs.
        """
        conn = self._get_conn()
        cursor = conn.cursor()

        for key, value in metadata.items():
            cursor.execute(
                "INSERT OR REPLACE INTO metadata (key, value) VALUES (?, ?)",
                (key, str(value)),
            )

        conn.commit()

    def get_metadata(self, key: str) -> Optional[str]:
        """Get a metadata value by key.

        Args:
            key: The metadata key.

        Returns:
            The metadata value, or None if not found.
        """
        conn = self._get_conn()
        cursor = conn.cursor()

        cursor.execute("SELECT value FROM metadata WHERE key = ?", (key,))
        row = cursor.fetchone()
        return row["value"] if row else None

    def clear(self) -> None:
        """Clear all data from the database."""
        conn = self._get_conn()
        cursor = conn.cursor()

        cursor.execute("DELETE FROM nodes")
        cursor.execute("DELETE FROM edges")
        cursor.execute("DELETE FROM metadata")
        cursor.execute("DELETE FROM file_hashes")

        conn.commit()

    def close(self) -> None:
        """Close the database connection."""
        if self._conn is not None:
            self._conn.close()
            self._conn = None
