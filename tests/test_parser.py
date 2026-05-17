"""
Tests for language parsers.
"""

import unittest

from repograph.parser.base import (
    BaseParser,
    CodeEdge,
    CodeNode,
    EdgeType,
    NodeType,
    ParseResult,
)
from repograph.parser.python_parser import PythonParser
from repograph.parser.js_parser import JavaScriptParser
from repograph.parser.ts_parser import TypeScriptParser
from repograph.parser.go_parser import GoParser
from repograph.parser.rust_parser import RustParser
from repograph.parser.java_parser import JavaParser
from repograph.parser import get_parser, PARSER_REGISTRY


class TestBaseParser(unittest.TestCase):
    """Tests for BaseParser."""

    def setUp(self):
        """Set up test fixtures."""
        # Create a concrete implementation for testing BaseParser methods
        class ConcreteParser(BaseParser):
            language = "concrete"
            extensions = [".test"]
            def parse(self, source, file_path):
                return ParseResult(file_path=file_path, language=self.language)
        self.parser = ConcreteParser()

    def test_abstract_parse(self):
        """Test that BaseParser cannot be directly instantiated."""
        with self.assertRaises(TypeError):
            BaseParser()

    def test_strip_comments_python_style(self):
        """Test stripping Python-style comments."""
        parser = PythonParser()
        source = '# comment\ncode\n# another comment'
        result = parser.strip_comments(source)
        self.assertIn("code", result)
        self.assertNotIn("comment", result.split("\n")[0].strip())

    def test_count_lines(self):
        """Test line counting."""
        parser = PythonParser()
        source = "line1\n\nline3\n  \nline5"
        self.assertEqual(parser.count_lines(source), 3)


class TestPythonParser(unittest.TestCase):
    """Tests for PythonParser."""

    def setUp(self):
        """Set up test fixtures."""
        self.parser = PythonParser()

    def test_parse_function(self):
        """Test parsing a simple function."""
        source = '''
def hello(name):
    """Say hello."""
    print(f"Hello, {name}")
'''
        result = self.parser.parse(source, "test.py")
        func_names = [n.name for n in result.nodes if n.node_type == NodeType.FUNCTION]
        self.assertIn("hello", func_names)

    def test_parse_class(self):
        """Test parsing a class with methods."""
        source = '''
class MyClass:
    """A test class."""

    def __init__(self):
        self.value = 42

    def get_value(self):
        return self.value
'''
        result = self.parser.parse(source, "test.py")
        class_names = [n.name for n in result.nodes if n.node_type == NodeType.CLASS]
        method_names = [n.name for n in result.nodes if n.node_type == NodeType.METHOD]

        self.assertIn("MyClass", class_names)
        self.assertIn("MyClass.__init__", method_names)
        self.assertIn("MyClass.get_value", method_names)

    def test_parse_imports(self):
        """Test parsing import statements."""
        source = '''
import os
import sys
from collections import defaultdict
from typing import List, Dict
'''
        result = self.parser.parse(source, "test.py")
        import_edges = [e for e in result.edges if e.edge_type == EdgeType.IMPORTS]

        self.assertTrue(len(import_edges) >= 3)

    def test_parse_decorator(self):
        """Test parsing decorators."""
        source = '''
@staticmethod
def my_static():
    pass

@property
def my_prop(self):
    return self._prop
'''
        result = self.parser.parse(source, "test.py")
        decorator_edges = [e for e in result.edges if e.edge_type == EdgeType.DECORATES]
        self.assertTrue(len(decorator_edges) >= 2)

    def test_parse_inheritance(self):
        """Test parsing class inheritance."""
        source = '''
class Animal:
    pass

class Dog(Animal):
    pass
'''
        result = self.parser.parse(source, "test.py")
        inherit_edges = [e for e in result.edges if e.edge_type == EdgeType.INHERITS]
        self.assertTrue(any(e.source == "Dog" and e.target == "Animal" for e in inherit_edges))

    def test_parse_async_function(self):
        """Test parsing async functions."""
        source = '''
async def fetch_data():
    return await api.get()
'''
        result = self.parser.parse(source, "test.py")
        func_names = [n.name for n in result.nodes if n.node_type == NodeType.FUNCTION]
        self.assertIn("fetch_data", func_names)

    def test_total_lines(self):
        """Test total line counting."""
        source = '''def foo():
    x = 1
    return x
'''
        result = self.parser.parse(source, "test.py")
        self.assertGreater(result.total_lines, 0)


class TestJavaScriptParser(unittest.TestCase):
    """Tests for JavaScriptParser."""

    def setUp(self):
        """Set up test fixtures."""
        self.parser = JavaScriptParser()

    def test_parse_function(self):
        """Test parsing a function declaration."""
        source = '''
function greet(name) {
    console.log("Hello, " + name);
}
'''
        result = self.parser.parse(source, "test.js")
        func_names = [n.name for n in result.nodes if n.node_type == NodeType.FUNCTION]
        self.assertIn("greet", func_names)

    def test_parse_class(self):
        """Test parsing a class."""
        source = '''
class Rectangle {
    constructor(width, height) {
        this.width = width;
        this.height = height;
    }

    area() {
        return this.width * this.height;
    }
}
'''
        result = self.parser.parse(source, "test.js")
        class_names = [n.name for n in result.nodes if n.node_type == NodeType.CLASS]
        self.assertIn("Rectangle", class_names)

    def test_parse_imports(self):
        """Test parsing ES6 imports."""
        source = '''
import React from 'react';
import { useState } from 'react';
const fs = require('fs');
'''
        result = self.parser.parse(source, "test.js")
        import_edges = [e for e in result.edges if e.edge_type == EdgeType.IMPORTS]
        self.assertTrue(len(import_edges) >= 2)

    def test_parse_arrow_function(self):
        """Test parsing arrow functions."""
        source = '''
const add = (a, b) => a + b;
'''
        result = self.parser.parse(source, "test.js")
        func_names = [n.name for n in result.nodes if n.node_type == NodeType.FUNCTION]
        self.assertIn("add", func_names)


class TestTypeScriptParser(unittest.TestCase):
    """Tests for TypeScriptParser."""

    def setUp(self):
        """Set up test fixtures."""
        self.parser = TypeScriptParser()

    def test_parse_interface(self):
        """Test parsing an interface."""
        source = '''
interface User {
    name: string;
    age: number;
}
'''
        result = self.parser.parse(source, "test.ts")
        class_nodes = [n for n in result.nodes if n.node_type == NodeType.CLASS]
        self.assertTrue(any(n.metadata.get("subtype") == "interface" for n in class_nodes))

    def test_parse_enum(self):
        """Test parsing an enum."""
        source = '''
enum Color {
    Red,
    Green,
    Blue,
}
'''
        result = self.parser.parse(source, "test.ts")
        var_nodes = [n for n in result.nodes if n.node_type == NodeType.VARIABLE]
        self.assertTrue(any(n.metadata.get("subtype") == "enum" for n in var_nodes))

    def test_parse_type_alias(self):
        """Test parsing a type alias."""
        source = '''
type ID = string | number;
'''
        result = self.parser.parse(source, "test.ts")
        var_nodes = [n for n in result.nodes if n.node_type == NodeType.VARIABLE]
        self.assertTrue(any(n.metadata.get("subtype") == "type_alias" for n in var_nodes))


class TestGoParser(unittest.TestCase):
    """Tests for GoParser."""

    def setUp(self):
        """Set up test fixtures."""
        self.parser = GoParser()

    def test_parse_function(self):
        """Test parsing a function."""
        source = '''
func main() {
    fmt.Println("Hello, World!")
}
'''
        result = self.parser.parse(source, "main.go")
        func_names = [n.name for n in result.nodes if n.node_type == NodeType.FUNCTION]
        self.assertIn("main", func_names)

    def test_parse_struct(self):
        """Test parsing a struct."""
        source = '''
type Server struct {
    host string
    port int
}
'''
        result = self.parser.parse(source, "server.go")
        class_nodes = [n for n in result.nodes if n.node_type == NodeType.CLASS]
        self.assertTrue(any(n.name == "Server" for n in class_nodes))

    def test_parse_method(self):
        """Test parsing a method with receiver."""
        source = '''
func (s *Server) Start() error {
    return nil
}
'''
        result = self.parser.parse(source, "server.go")
        method_names = [n.name for n in result.nodes if n.node_type == NodeType.METHOD]
        self.assertIn("Server.Start", method_names)

    def test_parse_imports(self):
        """Test parsing imports."""
        source = '''
import (
    "fmt"
    "os"
    "net/http"
)
'''
        result = self.parser.parse(source, "main.go")
        import_edges = [e for e in result.edges if e.edge_type == EdgeType.IMPORTS]
        self.assertTrue(len(import_edges) >= 3)


class TestRustParser(unittest.TestCase):
    """Tests for RustParser."""

    def setUp(self):
        """Set up test fixtures."""
        self.parser = RustParser()

    def test_parse_function(self):
        """Test parsing a function."""
        source = '''
fn main() {
    println!("Hello, World!");
}
'''
        result = self.parser.parse(source, "main.rs")
        func_names = [n.name for n in result.nodes if n.node_type == NodeType.FUNCTION]
        self.assertIn("main", func_names)

    def test_parse_struct(self):
        """Test parsing a struct."""
        source = '''
struct Config {
    name: String,
    value: i32,
}
'''
        result = self.parser.parse(source, "config.rs")
        class_nodes = [n for n in result.nodes if n.node_type == NodeType.CLASS]
        self.assertTrue(any(n.name == "Config" for n in class_nodes))

    def test_parse_impl(self):
        """Test parsing impl block with methods."""
        source = '''
impl Config {
    fn new(name: String) -> Self {
        Config { name, value: 0 }
    }
}
'''
        result = self.parser.parse(source, "config.rs")
        method_names = [n.name for n in result.nodes if n.node_type == NodeType.METHOD]
        self.assertIn("Config::new", method_names)

    def test_parse_trait(self):
        """Test parsing a trait."""
        source = '''
trait Display {
    fn format(&self) -> String;
}
'''
        result = self.parser.parse(source, "display.rs")
        class_nodes = [n for n in result.nodes if n.node_type == NodeType.CLASS]
        self.assertTrue(any(n.name == "Display" for n in class_nodes))

    def test_parse_use(self):
        """Test parsing use statements."""
        source = '''
use std::collections::HashMap;
use std::io::{self, Read};
'''
        result = self.parser.parse(source, "main.rs")
        import_edges = [e for e in result.edges if e.edge_type == EdgeType.IMPORTS]
        self.assertTrue(len(import_edges) >= 2)


class TestJavaParser(unittest.TestCase):
    """Tests for JavaParser."""

    def setUp(self):
        """Set up test fixtures."""
        self.parser = JavaParser()

    def test_parse_class(self):
        """Test parsing a class."""
        source = '''
public class HelloWorld {
    public static void main(String[] args) {
        System.out.println("Hello, World!");
    }
}
'''
        result = self.parser.parse(source, "HelloWorld.java")
        class_names = [n.name for n in result.nodes if n.node_type == NodeType.CLASS]
        self.assertIn("HelloWorld", class_names)

    def test_parse_interface(self):
        """Test parsing an interface."""
        source = '''
public interface Serializable {
    void serialize();
}
'''
        result = self.parser.parse(source, "Serializable.java")
        class_nodes = [n for n in result.nodes if n.node_type == NodeType.CLASS]
        self.assertTrue(any(n.metadata.get("subtype") == "interface" for n in class_nodes))

    def test_parse_imports(self):
        """Test parsing imports."""
        source = '''
import java.util.List;
import java.util.ArrayList;
'''
        result = self.parser.parse(source, "Main.java")
        import_edges = [e for e in result.edges if e.edge_type == EdgeType.IMPORTS]
        self.assertTrue(len(import_edges) >= 2)

    def test_parse_inheritance(self):
        """Test parsing class inheritance."""
        source = '''
public class Dog extends Animal {
}
'''
        result = self.parser.parse(source, "Dog.java")
        inherit_edges = [e for e in result.edges if e.edge_type == EdgeType.INHERITS]
        self.assertTrue(any(e.source == "Dog" and e.target == "Animal" for e in inherit_edges))


class TestParserRegistry(unittest.TestCase):
    """Tests for the parser registry."""

    def test_get_parser_python(self):
        """Test getting parser for Python files."""
        parser = get_parser("test.py")
        self.assertIsInstance(parser, PythonParser)

    def test_get_parser_javascript(self):
        """Test getting parser for JavaScript files."""
        parser = get_parser("test.js")
        self.assertIsInstance(parser, JavaScriptParser)

    def test_get_parser_typescript(self):
        """Test getting parser for TypeScript files."""
        parser = get_parser("test.ts")
        self.assertIsInstance(parser, TypeScriptParser)

    def test_get_parser_go(self):
        """Test getting parser for Go files."""
        parser = get_parser("main.go")
        self.assertIsInstance(parser, GoParser)

    def test_get_parser_rust(self):
        """Test getting parser for Rust files."""
        parser = get_parser("main.rs")
        self.assertIsInstance(parser, RustParser)

    def test_get_parser_java(self):
        """Test getting parser for Java files."""
        parser = get_parser("Main.java")
        self.assertIsInstance(parser, JavaParser)

    def test_get_parser_unsupported(self):
        """Test getting parser for unsupported files."""
        parser = get_parser("test.txt")
        self.assertIsNone(parser)

    def test_registry_completeness(self):
        """Test that all expected extensions are registered."""
        expected_extensions = {".py", ".js", ".jsx", ".ts", ".tsx", ".go", ".rs", ".java"}
        self.assertEqual(set(PARSER_REGISTRY.keys()), expected_extensions)


if __name__ == "__main__":
    unittest.main()
