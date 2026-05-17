"""
TypeScript source code parser.
Extends JavaScript parsing with TypeScript-specific features (interfaces, types, enums).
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
from .js_parser import JavaScriptParser


class TypeScriptParser(JavaScriptParser):
    """Parser for TypeScript source files."""

    language = "typescript"
    extensions = [".ts", ".tsx"]

    # Additional TypeScript patterns
    RE_INTERFACE = re.compile(
        r"(?:export\s+)?interface\s+(\w+)(?:\s+extends\s+([\w,\s]+))?\s*\{",
    )
    RE_TYPE_ALIAS = re.compile(
        r"(?:export\s+)?type\s+(\w+)\s*(?:<[^>]*>)?\s*=",
    )
    RE_ENUM = re.compile(
        r"(?:export\s+)?(?:const\s+)?enum\s+(\w+)\s*\{",
    )
    RE_GENERIC_FUNC = re.compile(
        r"(?:export\s+)?(?:async\s+)?function\s+(\w+)\s*<[^>]*>\s*\(([^)]*)\)",
    )
    RE_GENERIC_ARROW = re.compile(
        r"(?:export\s+)?(?:const|let|var)\s+(\w+)\s*(?:<[^>]*>)?\s*=\s*(?:async\s+)?\([^)]*\)\s*=>",
    )
    RE_DECORATOR = re.compile(r"@(\w+)(?:\([^)]*\))?", re.MULTILINE)

    def parse(self, source: str, file_path: str) -> ParseResult:
        """Parse TypeScript source code."""
        result = ParseResult(file_path=file_path, language=self.language)
        result.total_lines = self.count_lines(source)

        lines = source.split("\n")
        current_class: Optional[str] = None
        brace_depth = 0
        class_brace_depth = 0
        pending_decorators: list[str] = []

        for i, line in enumerate(lines):
            stripped = line.strip()

            if not stripped or stripped.startswith("//"):
                continue

            # Collect decorators
            for dec_match in self.RE_DECORATOR.finditer(stripped):
                if stripped.startswith("@"):
                    pending_decorators.append(dec_match.group(1))
                    continue

            brace_depth += stripped.count("{") - stripped.count("}")

            # Interface definition
            interface_match = self.RE_INTERFACE.search(stripped)
            if interface_match:
                interface_name = interface_match.group(1)
                extends = interface_match.group(2) or ""

                node = CodeNode(
                    name=interface_name,
                    node_type=NodeType.CLASS,  # Treat interfaces as class-like nodes
                    file_path=file_path,
                    line_number=i + 1,
                    signature=f"interface {interface_name}",
                    metadata={"subtype": "interface"},
                )
                result.nodes.append(node)

                if extends:
                    for ext in extends.split(","):
                        ext = ext.strip()
                        if ext:
                            result.edges.append(
                                CodeEdge(
                                    source=interface_name,
                                    target=ext,
                                    edge_type=EdgeType.IMPLEMENTS,
                                    file_path=file_path,
                                    line_number=i + 1,
                                )
                            )
                pending_decorators = []
                continue

            # Type alias
            type_match = self.RE_TYPE_ALIAS.search(stripped)
            if type_match:
                type_name = type_match.group(1)
                node = CodeNode(
                    name=type_name,
                    node_type=NodeType.VARIABLE,
                    file_path=file_path,
                    line_number=i + 1,
                    signature=f"type {type_name}",
                    metadata={"subtype": "type_alias"},
                )
                result.nodes.append(node)
                pending_decorators = []
                continue

            # Enum definition
            enum_match = self.RE_ENUM.search(stripped)
            if enum_match:
                enum_name = enum_match.group(1)
                node = CodeNode(
                    name=enum_name,
                    node_type=NodeType.VARIABLE,
                    file_path=file_path,
                    line_number=i + 1,
                    signature=f"enum {enum_name}",
                    metadata={"subtype": "enum"},
                )
                result.nodes.append(node)
                pending_decorators = []
                continue

            # Class definition (reuse parent logic)
            class_match = self.RE_CLASS.search(stripped)
            if class_match:
                class_name = class_match.group(1)
                parent_class = class_match.group(2)
                current_class = class_name
                class_brace_depth = brace_depth

                docstring = self.extract_docstring(lines, i - 5)
                node = CodeNode(
                    name=class_name,
                    node_type=NodeType.CLASS,
                    file_path=file_path,
                    line_number=i + 1,
                    signature=f"class {class_name}" + (f" extends {parent_class}" if parent_class else ""),
                    docstring=docstring,
                    decorators=list(pending_decorators),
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

                for dec in pending_decorators:
                    result.edges.append(
                        CodeEdge(
                            source=dec,
                            target=class_name,
                            edge_type=EdgeType.DECORATES,
                            file_path=file_path,
                            line_number=i + 1,
                        )
                    )
                pending_decorators = []
                continue

            if current_class and brace_depth <= class_brace_depth:
                current_class = None

            # Generic function
            gen_func_match = self.RE_GENERIC_FUNC.search(stripped)
            if gen_func_match:
                func_name = gen_func_match.group(1)
                params = gen_func_match.group(2) or ""
                full_name = f"{current_class}.{func_name}" if current_class else func_name

                node = CodeNode(
                    name=full_name,
                    node_type=NodeType.METHOD if current_class else NodeType.FUNCTION,
                    file_path=file_path,
                    line_number=i + 1,
                    signature=f"function {func_name}<{params}>",
                    parent=current_class,
                    decorators=list(pending_decorators),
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
                pending_decorators = []
                continue

            # Regular function (fallback)
            func_match = self.RE_FUNCTION.search(stripped)
            if func_match:
                func_name = func_match.group(1)
                params = func_match.group(2) or ""
                full_name = f"{current_class}.{func_name}" if current_class else func_name

                node = CodeNode(
                    name=full_name,
                    node_type=NodeType.METHOD if current_class else NodeType.FUNCTION,
                    file_path=file_path,
                    line_number=i + 1,
                    signature=f"function {func_name}({params})",
                    parent=current_class,
                    decorators=list(pending_decorators),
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
                pending_decorators = []
                continue

            # Arrow function
            arrow_match = self.RE_GENERIC_ARROW.search(stripped) or self.RE_ARROW.search(stripped)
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
                pending_decorators = []
                continue

        # Extract imports and calls using parent class methods
        self._extract_imports(source, file_path, result)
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
