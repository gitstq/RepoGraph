"""
Tests for the query engine.
"""

import os
import shutil
import tempfile
import unittest

from repograph.graph.builder import GraphBuilder
from repograph.graph.models import CodeGraph, GraphEdge, GraphNode
from repograph.query.engine import QueryEngine, QueryResult


class TestQueryResult(unittest.TestCase):
    """Tests for QueryResult."""

    def test_is_empty_with_list(self):
        """Test is_empty with empty list."""
        result = QueryResult("test", data=[])
        self.assertTrue(result.is_empty)

    def test_is_empty_with_nonempty_list(self):
        """Test is_empty with non-empty list."""
        result = QueryResult("test", data=[1, 2, 3])
        self.assertFalse(result.is_empty)

    def test_is_empty_with_dict(self):
        """Test is_empty with empty dict."""
        result = QueryResult("test", data={})
        self.assertTrue(result.is_empty)

    def test_is_error(self):
        """Test is_error."""
        result = QueryResult("test", error="something went wrong")
        self.assertTrue(result.is_error)

    def test_to_dict(self):
        """Test to_dict conversion."""
        result = QueryResult("find-function", data=["item1"], message="Found 1 item")
        d = result.to_dict()
        self.assertEqual(d["query_type"], "find-function")
        self.assertEqual(d["data"], ["item1"])
        self.assertEqual(d["message"], "Found 1 item")


class TestQueryEngine(unittest.TestCase):
    """Tests for QueryEngine."""

    def setUp(self):
        """Set up test fixtures with a sample graph."""
        self.graph = CodeGraph()
        self.graph.nodes = [
            GraphNode(name="main.py", node_type="file", file_path="main.py", metadata='{"total_lines": 50}'),
            GraphNode(name="utils.py", node_type="file", file_path="utils.py", metadata='{"total_lines": 30}'),
            GraphNode(name="Parser", node_type="class", file_path="main.py", line_number=5, signature="class Parser"),
            GraphNode(name="parse", node_type="function", file_path="main.py", line_number=10, signature="def parse()"),
            GraphNode(name="format_output", node_type="function", file_path="utils.py", line_number=5, signature="def format_output()"),
            GraphNode(name="Parser.parse", node_type="method", file_path="main.py", line_number=15, signature="def parse(self)"),
            GraphNode(name="os", node_type="import", file_path="main.py"),
            GraphNode(name="sys", node_type="import", file_path="main.py"),
            GraphNode(name="json", node_type="import", file_path="utils.py"),
        ]
        self.graph.edges = [
            GraphEdge(source="main.py", target="os", edge_type="imports"),
            GraphEdge(source="main.py", target="sys", edge_type="imports"),
            GraphEdge(source="utils.py", target="json", edge_type="imports"),
            GraphEdge(source="Parser", target="Parser.parse", edge_type="contains"),
            GraphEdge(source="parse", target="format_output", edge_type="calls"),
            GraphEdge(source="parse", target="print", edge_type="calls"),
            GraphEdge(source="format_output", target="json.dumps", edge_type="calls"),
        ]
        self.engine = QueryEngine(self.graph)

    def test_find_function(self):
        """Test finding functions by name."""
        result = self.engine.find_function("parse")
        self.assertFalse(result.is_error)
        self.assertEqual(len(result.data), 2)  # parse and Parser.parse

    def test_find_function_regex(self):
        """Test finding functions by regex."""
        result = self.engine.find_function("format.*")
        self.assertFalse(result.is_error)
        self.assertEqual(len(result.data), 1)
        self.assertEqual(result.data[0]["name"], "format_output")

    def test_find_function_invalid_regex(self):
        """Test finding functions with invalid regex."""
        result = self.engine.find_function("[invalid")
        self.assertTrue(result.is_error)

    def test_find_class(self):
        """Test finding classes by name."""
        result = self.engine.find_class("Parser")
        self.assertFalse(result.is_error)
        self.assertEqual(len(result.data), 1)
        self.assertEqual(result.data[0]["name"], "Parser")

    def test_find_class_regex(self):
        """Test finding classes by regex."""
        result = self.engine.find_class("P.*r")
        self.assertFalse(result.is_error)
        self.assertEqual(len(result.data), 1)

    def test_find(self):
        """Test finding any node."""
        result = self.engine.find("parse")
        self.assertFalse(result.is_error)
        # Should find parse function and Parser class and Parser.parse method
        self.assertGreaterEqual(len(result.data), 2)

    def test_list_imports(self):
        """Test listing imports."""
        result = self.engine.list_imports("main.py")
        self.assertFalse(result.is_error)
        self.assertEqual(len(result.data), 2)

    def test_list_imports_partial_match(self):
        """Test listing imports with partial file path match."""
        result = self.engine.list_imports("utils")
        self.assertFalse(result.is_error)
        self.assertEqual(len(result.data), 1)

    def test_call_graph(self):
        """Test getting call graph."""
        result = self.engine.call_graph("parse", depth=1)
        self.assertFalse(result.is_error)
        self.assertEqual(result.data["name"], "parse")
        self.assertEqual(len(result.data["calls"]), 2)

    def test_call_graph_not_found(self):
        """Test getting call graph for non-existent function."""
        result = self.engine.call_graph("nonexistent")
        self.assertTrue(result.is_error)

    def test_deps(self):
        """Test getting dependencies."""
        result = self.engine.deps("main.py")
        self.assertFalse(result.is_error)
        self.assertIn("os", result.data["imports"])
        self.assertIn("sys", result.data["imports"])

    def test_stats(self):
        """Test getting statistics."""
        result = self.engine.stats()
        self.assertFalse(result.is_error)
        self.assertEqual(result.data["total_files"], 2)
        self.assertEqual(result.data["total_classes"], 1)
        self.assertEqual(result.data["total_functions"], 2)
        self.assertEqual(result.data["total_methods"], 1)
        self.assertEqual(result.data["total_lines"], 80)

    def test_export_json(self):
        """Test exporting as JSON."""
        result = self.engine.export("json")
        self.assertFalse(result.is_error)
        # The data should be a JSON string
        import json
        data = json.loads(result.data)
        self.assertIn("nodes", data)
        self.assertIn("edges", data)

    def test_export_dict(self):
        """Test exporting as dict."""
        result = self.engine.export("dict")
        self.assertFalse(result.is_error)
        self.assertIsInstance(result.data, dict)
        self.assertIn("nodes", result.data)

    def test_export_invalid_format(self):
        """Test exporting with invalid format."""
        result = self.engine.export("xml")
        self.assertTrue(result.is_error)

    def test_help(self):
        """Test getting help."""
        result = self.engine.help()
        self.assertFalse(result.is_error)
        self.assertIn("queries", result.data)
        self.assertGreater(len(result.data["queries"]), 0)

    def test_unknown_query(self):
        """Test executing an unknown query."""
        result = self.engine.execute("nonexistent-query")
        self.assertTrue(result.is_error)

    def test_execute_dispatch(self):
        """Test that execute dispatches to the correct handler."""
        result = self.engine.execute("stats")
        self.assertEqual(result.query_type, "stats")
        self.assertFalse(result.is_error)


class TestQueryEngineIntegration(unittest.TestCase):
    """Integration tests for the query engine with real parsed data."""

    def setUp(self):
        """Set up a temporary directory with test files."""
        self.temp_dir = tempfile.mkdtemp()
        self.db_path = os.path.join(self.temp_dir, "test.db")

        # Create test Python files
        with open(os.path.join(self.temp_dir, "main.py"), "w") as f:
            f.write("""
import os
import sys
from utils import helper

class App:
    def __init__(self):
        self.name = "test"

    def run(self):
        helper()
        self.setup()

    def setup(self):
        os.getcwd()

def main():
    app = App()
    app.run()
""")

        with open(os.path.join(self.temp_dir, "utils.py"), "w") as f:
            f.write("""
import json

def helper():
    return json.dumps({})
""")

        # Index the directory
        self.builder = GraphBuilder(self.db_path)
        self.graph = self.builder.index_directory(self.temp_dir, incremental=False)
        self.engine = QueryEngine(self.graph)

    def tearDown(self):
        """Clean up temporary directory."""
        self.builder.storage.close()
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_integration_find_function(self):
        """Test finding functions in a real indexed project."""
        result = self.engine.find_function("main")
        self.assertFalse(result.is_error)
        self.assertTrue(any(n["name"] == "main" for n in result.data))

    def test_integration_find_class(self):
        """Test finding classes in a real indexed project."""
        result = self.engine.find_class("App")
        self.assertFalse(result.is_error)
        self.assertEqual(len(result.data), 1)
        self.assertEqual(result.data[0]["name"], "App")

    def test_integration_stats(self):
        """Test stats on a real indexed project."""
        result = self.engine.stats()
        self.assertFalse(result.is_error)
        self.assertEqual(result.data["total_files"], 2)
        self.assertGreater(result.data["total_lines"], 0)

    def test_integration_call_graph(self):
        """Test call graph on a real indexed project."""
        result = self.engine.call_graph("App.run", depth=1)
        self.assertFalse(result.is_error)
        # Should find calls to helper and setup
        call_names = {c["name"] for c in result.data.get("calls", [])}
        self.assertTrue(len(call_names) > 0)


if __name__ == "__main__":
    unittest.main()
