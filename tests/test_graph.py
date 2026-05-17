"""
Tests for the graph module (models, builder, storage).
"""

import json
import os
import shutil
import tempfile
import unittest

from repograph.graph.models import CodeGraph, GraphEdge, GraphNode
from repograph.graph.builder import GraphBuilder
from repograph.graph.storage import GraphStorage
from repograph.parser.base import (
    CodeEdge as ParseCodeEdge,
    CodeNode as ParseCodeNode,
    EdgeType,
    NodeType,
    ParseResult,
)
from repograph.parser.python_parser import PythonParser


class TestGraphNode(unittest.TestCase):
    """Tests for GraphNode."""

    def test_to_dict(self):
        """Test converting GraphNode to dictionary."""
        node = GraphNode(
            id=1,
            name="MyClass",
            node_type="class",
            file_path="test.py",
            line_number=10,
            signature="class MyClass",
            decorators='["@dataclass"]',
            metadata='{"key": "value"}',
        )
        d = node.to_dict()
        self.assertEqual(d["name"], "MyClass")
        self.assertEqual(d["node_type"], "class")
        self.assertEqual(d["decorators"], ["@dataclass"])
        self.assertEqual(d["metadata"], {"key": "value"})


class TestGraphEdge(unittest.TestCase):
    """Tests for GraphEdge."""

    def test_to_dict(self):
        """Test converting GraphEdge to dictionary."""
        edge = GraphEdge(
            id=1,
            source="Dog",
            target="Animal",
            edge_type="inherits",
            file_path="test.py",
            line_number=5,
        )
        d = edge.to_dict()
        self.assertEqual(d["source"], "Dog")
        self.assertEqual(d["target"], "Animal")
        self.assertEqual(d["edge_type"], "inherits")


class TestCodeGraph(unittest.TestCase):
    """Tests for CodeGraph."""

    def setUp(self):
        """Set up test fixtures."""
        self.graph = CodeGraph()
        self.graph.nodes = [
            GraphNode(name="file1.py", node_type="file", file_path="file1.py", metadata='{"total_lines": 100}'),
            GraphNode(name="MyClass", node_type="class", file_path="file1.py"),
            GraphNode(name="my_func", node_type="function", file_path="file1.py"),
            GraphNode(name="MyClass.method", node_type="method", file_path="file1.py"),
            GraphNode(name="os", node_type="import", file_path="file1.py"),
        ]
        self.graph.edges = [
            GraphEdge(source="file1.py", target="os", edge_type="imports"),
            GraphEdge(source="MyClass", target="MyClass.method", edge_type="contains"),
            GraphEdge(source="my_func", target="print", edge_type="calls"),
            GraphEdge(source="Dog", target="Animal", edge_type="inherits"),
        ]

    def test_get_node_by_name(self):
        """Test finding a node by name."""
        node = self.graph.get_node_by_name("MyClass")
        self.assertIsNotNone(node)
        self.assertEqual(node.name, "MyClass")

    def test_get_node_by_name_not_found(self):
        """Test finding a non-existent node."""
        node = self.graph.get_node_by_name("NonExistent")
        self.assertIsNone(node)

    def test_get_nodes_by_type(self):
        """Test filtering nodes by type."""
        classes = self.graph.get_nodes_by_type("class")
        self.assertEqual(len(classes), 1)
        self.assertEqual(classes[0].name, "MyClass")

    def test_get_nodes_by_file(self):
        """Test filtering nodes by file."""
        nodes = self.graph.get_nodes_by_file("file1.py")
        self.assertEqual(len(nodes), 5)

    def test_get_edges_from(self):
        """Test getting edges from a source."""
        edges = self.graph.get_edges_from("file1.py")
        self.assertEqual(len(edges), 1)
        self.assertEqual(edges[0].target, "os")

    def test_get_edges_to(self):
        """Test getting edges to a target."""
        edges = self.graph.get_edges_to("os")
        self.assertEqual(len(edges), 1)
        self.assertEqual(edges[0].source, "file1.py")

    def test_get_edges_by_type(self):
        """Test filtering edges by type."""
        edges = self.graph.get_edges_by_type("imports")
        self.assertEqual(len(edges), 1)

    def test_get_call_graph(self):
        """Test building a call graph."""
        call_graph = self.graph.get_call_graph("my_func", depth=1)
        self.assertEqual(call_graph["name"], "my_func")
        self.assertEqual(len(call_graph["calls"]), 1)

    def test_get_dependency_graph(self):
        """Test building a dependency graph."""
        deps = self.graph.get_dependency_graph("file1.py")
        self.assertEqual(deps["file"], "file1.py")
        self.assertIn("os", deps["imports"])

    def test_get_stats(self):
        """Test computing statistics."""
        stats = self.graph.get_stats()
        self.assertEqual(stats["total_files"], 1)
        self.assertEqual(stats["total_classes"], 1)
        self.assertEqual(stats["total_functions"], 1)
        self.assertEqual(stats["total_methods"], 1)
        self.assertEqual(stats["total_lines"], 100)

    def test_to_dict(self):
        """Test converting the entire graph to a dictionary."""
        d = self.graph.to_dict()
        self.assertIn("nodes", d)
        self.assertIn("edges", d)
        self.assertIn("stats", d)
        self.assertEqual(len(d["nodes"]), 5)
        self.assertEqual(len(d["edges"]), 4)


class TestGraphStorage(unittest.TestCase):
    """Tests for GraphStorage."""

    def setUp(self):
        """Set up a temporary database."""
        self.temp_dir = tempfile.mkdtemp()
        self.db_path = os.path.join(self.temp_dir, "test.db")
        self.storage = GraphStorage(self.db_path)
        self.storage.init_db()

    def tearDown(self):
        """Clean up temporary database."""
        self.storage.close()
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_init_db(self):
        """Test database initialization."""
        conn = self.storage._get_conn()
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = {row[0] for row in cursor.fetchall()}
        self.assertIn("nodes", tables)
        self.assertIn("edges", tables)
        self.assertIn("metadata", tables)
        self.assertIn("file_hashes", tables)

    def test_save_and_load_graph(self):
        """Test saving and loading a graph."""
        graph = CodeGraph()
        graph.nodes = [
            GraphNode(name="test_func", node_type="function", file_path="test.py"),
        ]
        graph.edges = [
            GraphEdge(source="test_func", target="print", edge_type="calls"),
        ]

        self.storage.save_graph(graph)
        loaded = self.storage.load_graph()

        self.assertEqual(len(loaded.nodes), 1)
        self.assertEqual(len(loaded.edges), 1)
        self.assertEqual(loaded.nodes[0].name, "test_func")
        self.assertEqual(loaded.edges[0].source, "test_func")

    def test_save_and_load_metadata(self):
        """Test saving and loading metadata."""
        self.storage.save_metadata({"root_path": "/tmp/test", "version": "1.0"})

        root = self.storage.get_metadata("root_path")
        version = self.storage.get_metadata("version")

        self.assertEqual(root, "/tmp/test")
        self.assertEqual(version, "1.0")

    def test_save_and_load_file_hashes(self):
        """Test saving and loading file hashes."""
        hashes = {"file1.py": "abc123", "file2.py": "def456"}
        self.storage.save_file_hashes(hashes)

        loaded = self.storage.get_file_hashes()
        self.assertEqual(loaded, hashes)

    def test_clear(self):
        """Test clearing the database."""
        graph = CodeGraph()
        graph.nodes = [GraphNode(name="test", node_type="function", file_path="test.py")]
        self.storage.save_graph(graph)

        self.storage.clear()
        loaded = self.storage.load_graph()
        self.assertEqual(len(loaded.nodes), 0)
        self.assertEqual(len(loaded.edges), 0)


class TestGraphBuilder(unittest.TestCase):
    """Tests for GraphBuilder."""

    def setUp(self):
        """Set up a temporary database."""
        self.temp_dir = tempfile.mkdtemp()
        self.db_path = os.path.join(self.temp_dir, "test.db")
        self.builder = GraphBuilder(self.db_path)

    def tearDown(self):
        """Clean up temporary database."""
        self.builder.storage.close()
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_build_from_parse_results(self):
        """Test building a graph from parse results."""
        parser = PythonParser()
        source = '''
class Animal:
    def speak(self):
        pass

class Dog(Animal):
    def speak(self):
        print("Woof!")
'''
        result = parser.parse(source, "animals.py")
        graph = self.builder.build_from_parse_results([result])

        self.assertGreater(len(graph.nodes), 0)
        self.assertGreater(len(graph.edges), 0)

        # Check for class nodes
        class_names = {n.name for n in graph.nodes if n.node_type == "class"}
        self.assertIn("Animal", class_names)
        self.assertIn("Dog", class_names)

    def test_index_directory(self):
        """Test indexing a directory."""
        # Create a temporary Python file
        test_file = os.path.join(self.temp_dir, "test_module.py")
        with open(test_file, "w") as f:
            f.write("""
def hello():
    print('Hello')

class Greeter:
    def greet(self, name):
        return f'Hello, {name}!'
""")

        graph = self.builder.index_directory(self.temp_dir, incremental=False)

        self.assertGreater(len(graph.nodes), 0)
        func_names = {n.name for n in graph.nodes if n.node_type == "function"}
        class_names = {n.name for n in graph.nodes if n.node_type == "class"}
        self.assertIn("hello", func_names)
        self.assertIn("Greeter", class_names)

    def test_incremental_index(self):
        """Test incremental indexing."""
        # Create a test file
        test_file = os.path.join(self.temp_dir, "test.py")
        with open(test_file, "w") as f:
            f.write("def foo(): pass\n")

        # First index
        graph1 = self.builder.index_directory(self.temp_dir, incremental=True)
        count1 = len(graph1.nodes)

        # Second index (should skip unchanged file)
        graph2 = self.builder.index_directory(self.temp_dir, incremental=True)
        count2 = len(graph2.nodes)

        self.assertEqual(count1, count2)

    def test_export_json(self):
        """Test JSON export."""
        test_file = os.path.join(self.temp_dir, "test.py")
        with open(test_file, "w") as f:
            f.write("def test(): pass\n")

        self.builder.index_directory(self.temp_dir, incremental=False)

        output_path = os.path.join(self.temp_dir, "export.json")
        self.builder.export_json(output_path)

        self.assertTrue(os.path.exists(output_path))
        with open(output_path) as f:
            data = json.load(f)
        self.assertIn("nodes", data)
        self.assertIn("edges", data)

    def test_export_dot(self):
        """Test DOT export."""
        test_file = os.path.join(self.temp_dir, "test.py")
        with open(test_file, "w") as f:
            f.write("def test(): pass\n")

        self.builder.index_directory(self.temp_dir, incremental=False)

        output_path = os.path.join(self.temp_dir, "export.dot")
        self.builder.export_dot(output_path)

        self.assertTrue(os.path.exists(output_path))
        with open(output_path) as f:
            content = f.read()
        self.assertIn("digraph", content)

    def test_clear(self):
        """Test clearing the builder."""
        test_file = os.path.join(self.temp_dir, "test.py")
        with open(test_file, "w") as f:
            f.write("def test(): pass\n")

        self.builder.index_directory(self.temp_dir, incremental=False)
        self.builder.clear()

        graph = self.builder.load_graph()
        self.assertEqual(len(graph.nodes), 0)


if __name__ == "__main__":
    unittest.main()
