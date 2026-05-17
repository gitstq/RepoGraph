"""
JavaScript source code parser.
Extracts functions, classes, imports, and call relationships.
"""

from __future__ import annotations

import re
from typing import Optional

from .base import (
    BaseParser,
    CodeEdge,
    CodeNode,
    EdgeType,
    NodeType,
    ParseResult,
)


class JavaScriptParser(BaseParser):
    """Parser for JavaScript source files."""

    language = "javascript"
    extensions = [".js", ".jsx", ".mjs"]
    single_line_comment = "//"
    multi_line_comment_start = "/*"
    multi_line_comment_end = "*/"

    # Regex patterns
    RE_IMPORT = re.compile(
        r"import\s+(?:(?:\{[^}]*\}|\*\s+as\s+\w+|\w+)\s+from\s+)?['\"]([^'\"]+)['\"]",
    )
    RE_REQUIRE = re.compile(r"(?:const|let|var)\s+\w+\s*=\s*require\(['\"]([^'\"]+)['\"]\)")
    RE_CLASS = re.compile(
        r"class\s+(\w+)(?:\s+extends\s+(\w+))?\s*\{",
    )
    RE_FUNCTION = re.compile(
        r"(?:export\s+)?(?:async\s+)?function\s+(\w+)\s*\(([^)]*)\)",
    )
    RE_ARROW = re.compile(
        r"(?:export\s+)?(?:const|let|var)\s+(\w+)\s*=\s*(?:async\s+)?\([^)]*\)\s*=>",
    )
    RE_METHOD = re.compile(
        r"(?:async\s+)?(\w+)\s*\(([^)]*)\)\s*\{",
    )
    RE_FUNC_CALL = re.compile(r"(\w+)\s*\(")
    RE_EXPORT = re.compile(r"export\s+(?:default\s+)?(?:function|class|const|let|var)\s+(\w+)")

    def parse(self, source: str, file_path: str) -> ParseResult:
        """Parse JavaScript source code."""
        result = ParseResult(file_path=file_path, language=self.language)
        result.total_lines = self.count_lines(source)

        lines = source.split("\n")
        current_class: Optional[str] = None
        brace_depth = 0
        class_brace_depth = 0

        for i, line in enumerate(lines):
            stripped = line.strip()

            if not stripped or stripped.startswith("//"):
                continue

            # Track brace depth for class context
            brace_depth += stripped.count("{") - stripped.count("}")

            # Class definition
            class_match = self.RE_CLASS.search(stripped)
            if class_match:
                class_name = class_match.group(1)
                parent_class = class_match.group(2)
                current_class = class_name
                class_brace_depth = brace_depth

                docstring = self.extract_docstring(lines, i - 5)  # JSDoc is above
                node = CodeNode(
                    name=class_name,
                    node_type=NodeType.CLASS,
                    file_path=file_path,
                    line_number=i + 1,
                    signature=f"class {class_name}" + (f" extends {parent_class}" if parent_class else ""),
                    docstring=docstring,
                )
                result.nodes.append(node)

                if parent_class:
                    result.edges.append(
                        CodeEdge(
                            source=class_name,
                            target=parent_class,
                            edge_type=EdgeType.INHERITS,
                            file_path=file_path,
                            line_number=i + 1,
                        )
                    )
                continue

            # Reset class context when we exit the class braces
            if current_class and brace_depth <= class_brace_depth:
                current_class = None

            # Function declaration
            func_match = self.RE_FUNCTION.search(stripped)
            if func_match:
                func_name = func_match.group(1)
                params = func_match.group(2) or ""
                full_name = f"{current_class}.{func_name}" if current_class else func_name

                docstring = self.extract_docstring(lines, i - 5)
                node = CodeNode(
                    name=full_name,
                    node_type=NodeType.METHOD if current_class else NodeType.FUNCTION,
                    file_path=file_path,
                    line_number=i + 1,
                    signature=f"function {func_name}({params})",
                    docstring=docstring,
                    parent=current_class,
                )
                result.nodes.append(node)

                if current_class:
                    result.edges.append(
                        CodeEdge(
                            source=current_class,
                            target=full_name,
                            edge_type=EdgeType.CONTAINS,
                            file_path=file_path,
                            line_number=i + 1,
                        )
                    )
                continue

            # Arrow function
            arrow_match = self.RE_ARROW.search(stripped)
            if arrow_match:
                func_name = arrow_match.group(1)
                full_name = f"{current_class}.{func_name}" if current_class else func_name

                node = CodeNode(
                    name=full_name,
                    node_type=NodeType.FUNCTION,
                    file_path=file_path,
                    line_number=i + 1,
                    signature=f"const {func_name} = () => ...",
                    parent=current_class,
                )
                result.nodes.append(node)

                if current_class:
                    result.edges.append(
                        CodeEdge(
                            source=current_class,
                            target=full_name,
                            edge_type=EdgeType.CONTAINS,
                            file_path=file_path,
                            line_number=i + 1,
                        )
                    )
                continue

            # Method inside class (constructor, etc.)
            if current_class:
                method_match = self.RE_METHOD.search(stripped)
                if method_match and not stripped.startswith(("if", "for", "while", "switch", "return", "const", "let", "var", "function", "class")):
                    method_name = method_match.group(1)
                    if method_name not in ("if", "for", "while", "switch", "catch", "function"):
                        full_name = f"{current_class}.{method_name}"
                        params = method_match.group(2) or ""

                        node = CodeNode(
                            name=full_name,
                            node_type=NodeType.METHOD,
                            file_path=file_path,
                            line_number=i + 1,
                            signature=f"{method_name}({params})",
                            parent=current_class,
                        )
                        result.nodes.append(node)
                        result.edges.append(
                            CodeEdge(
                                source=current_class,
                                target=full_name,
                                edge_type=EdgeType.CONTAINS,
                                file_path=file_path,
                                line_number=i + 1,
                            )
                        )

        # Extract imports
        self._extract_imports(source, file_path, result)

        # Extract function calls
        self._extract_calls(source, file_path, result)

        # Add file node
        file_node = CodeNode(
            name=file_path,
            node_type=NodeType.FILE,
            file_path=file_path,
            line_number=0,
            metadata={"total_lines": result.total_lines},
        )
        result.nodes.insert(0, file_node)

        return result

    def _extract_imports(self, source: str, file_path: str, result: ParseResult) -> None:
        """Extract import statements."""
        # ES6 imports
        for match in self.RE_IMPORT.finditer(source):
            module = match.group(1)
            result.nodes.append(
                CodeNode(
                    name=module,
                    node_type=NodeType.IMPORT,
                    file_path=file_path,
                    metadata={"style": "es6"},
                )
            )
            result.edges.append(
                CodeEdge(
                    source=file_path,
                    target=module,
                    edge_type=EdgeType.IMPORTS,
                    file_path=file_path,
                )
            )

        # CommonJS require
        for match in self.RE_REQUIRE.finditer(source):
            module = match.group(1)
            result.nodes.append(
                CodeNode(
                    name=module,
                    node_type=NodeType.IMPORT,
                    file_path=file_path,
                    metadata={"style": "commonjs"},
                )
            )
            result.edges.append(
                CodeEdge(
                    source=file_path,
                    target=module,
                    edge_type=EdgeType.IMPORTS,
                    file_path=file_path,
                )
            )

    def _extract_calls(self, source: str, file_path: str, result: ParseResult) -> None:
        """Extract function calls from source."""
        # Get existing function/method names to avoid self-references
        func_names = {n.name for n in result.nodes if n.node_type in (NodeType.FUNCTION, NodeType.METHOD)}
        js_builtins = {
            "console", "require", "module", "exports", "process", "setTimeout",
            "setInterval", "clearTimeout", "clearInterval", "Promise", "JSON",
            "Object", "Array", "String", "Number", "Boolean", "Map", "Set",
            "Error", "TypeError", "RangeError", "parseInt", "parseFloat",
            "isNaN", "isFinite", "encodeURI", "decodeURI", "fetch", "document",
            "window", "global", "Buffer", "Math", "Date", "RegExp", "Symbol",
            "if", "for", "while", "switch", "return", "function", "class",
            "new", "delete", "typeof", "instanceof", "void", "throw",
        }

        for match in self.RE_FUNC_CALL.finditer(source):
            call_name = match.group(1)
            if call_name not in js_builtins and call_name not in func_names:
                # Only add calls to names that look like user-defined functions
                if call_name[0].islower() and len(call_name) > 1:
                    result.edges.append(
                        CodeEdge(
                            source=file_path,
                            target=call_name,
                            edge_type=EdgeType.CALLS,
                            file_path=file_path,
                        )
                    )
