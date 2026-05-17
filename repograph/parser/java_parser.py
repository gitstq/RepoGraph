"""
Java source code parser.
Extracts classes, interfaces, methods, imports, annotations, and call relationships.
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


class JavaParser(BaseParser):
    """Parser for Java source files."""

    language = "java"
    extensions = [".java"]
    single_line_comment = "//"
    multi_line_comment_start = "/*"
    multi_line_comment_end = "*/"

    # Regex patterns
    RE_PACKAGE = re.compile(r"^package\s+([\w.]+)\s*;", re.MULTILINE)
    RE_IMPORT = re.compile(r"^import\s+(?:static\s+)?([\w.]+)\s*;", re.MULTILINE)
    RE_CLASS = re.compile(
        r"(?:public|private|protected|abstract|final|static)?\s*class\s+(\w+)(?:\s+extends\s+(\w+))?(?:\s+implements\s+([\w,\s]+))?\s*\{",
    )
    RE_INTERFACE = re.compile(
        r"(?:public|private|protected|abstract)?\s*interface\s+(\w+)(?:\s+extends\s+([\w,\s]+))?\s*\{",
    )
    RE_ENUM = re.compile(
        r"(?:public|private|protected|static)?\s*enum\s+(\w+)(?:\s+implements\s+([\w,\s]+))?\s*\{",
    )
    RE_METHOD = re.compile(
        r"(?:(?:public|private|protected|static|final|abstract|synchronized|native)\s+)*"
        r"(?:<[^>]*>\s+)?"
        r"(\w+)\s+(\w+)\s*\(([^)]*)\)",
    )
    RE_CONSTRUCTOR = re.compile(
        r"(?:public|private|protected)\s+(\w+)\s*\(([^)]*)\)\s*\{",
    )
    RE_ANNOTATION = re.compile(r"@(\w+)(?:\([^)]*\))?")
    RE_FUNC_CALL = re.compile(r"(\w+)\s*\(")
    RE_FIELD = re.compile(
        r"(?:(?:public|private|protected|static|final|transient|volatile)\s+)+(\w+)\s+(\w+)\s*[;=]",
    )

    def parse(self, source: str, file_path: str) -> ParseResult:
        """Parse Java source code."""
        result = ParseResult(file_path=file_path, language=self.language)
        result.total_lines = self.count_lines(source)

        lines = source.split("\n")

        # Extract package name
        pkg_match = self.RE_PACKAGE.search(source)
        package_name = pkg_match.group(1) if pkg_match else ""

        current_class: Optional[str] = None
        brace_depth = 0
        class_brace_depth = 0
        pending_annotations: list[str] = []

        for i, line in enumerate(lines):
            stripped = line.strip()

            if not stripped or stripped.startswith("//"):
                continue

            # Collect annotations
            for ann_match in self.RE_ANNOTATION.finditer(stripped):
                if stripped.startswith("@"):
                    pending_annotations.append(ann_match.group(1))

            brace_depth += stripped.count("{") - stripped.count("}")

            # Reset class context
            if current_class and brace_depth <= class_brace_depth:
                current_class = None

            # Interface definition
            interface_match = self.RE_INTERFACE.search(stripped)
            if interface_match:
                interface_name = interface_match.group(1)
                extends = interface_match.group(2) or ""
                current_class = interface_name
                class_brace_depth = brace_depth

                node = CodeNode(
                    name=interface_name,
                    node_type=NodeType.CLASS,
                    file_path=file_path,
                    line_number=i + 1,
                    signature=f"interface {interface_name}",
                    docstring=self.extract_docstring(lines, i - 10),
                    decorators=list(pending_annotations),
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
                                    edge_type=EdgeType.INHERITS,
                                    file_path=file_path,
                                    line_number=i + 1,
                                )
                            )

                for ann in pending_annotations:
                    result.edges.append(
                        CodeEdge(
                            source=ann,
                            target=interface_name,
                            edge_type=EdgeType.DECORATES,
                            file_path=file_path,
                            line_number=i + 1,
                        )
                    )
                pending_annotations = []
                continue

            # Enum definition
            enum_match = self.RE_ENUM.search(stripped)
            if enum_match:
                enum_name = enum_match.group(1)
                implements = enum_match.group(2) or ""
                current_class = enum_name
                class_brace_depth = brace_depth

                node = CodeNode(
                    name=enum_name,
                    node_type=NodeType.CLASS,
                    file_path=file_path,
                    line_number=i + 1,
                    signature=f"enum {enum_name}",
                    docstring=self.extract_docstring(lines, i - 10),
                    decorators=list(pending_annotations),
                    metadata={"subtype": "enum"},
                )
                result.nodes.append(node)

                if implements:
                    for impl in implements.split(","):
                        impl = impl.strip()
                        if impl:
                            result.edges.append(
                                CodeEdge(
                                    source=enum_name,
                                    target=impl,
                                    edge_type=EdgeType.IMPLEMENTS,
                                    file_path=file_path,
                                    line_number=i + 1,
                                )
                            )

                for ann in pending_annotations:
                    result.edges.append(
                        CodeEdge(
                            source=ann,
                            target=enum_name,
                            edge_type=EdgeType.DECORATES,
                            file_path=file_path,
                            line_number=i + 1,
                        )
                    )
                pending_annotations = []
                continue

            # Class definition
            class_match = self.RE_CLASS.search(stripped)
            if class_match:
                class_name = class_match.group(1)
                extends = class_match.group(2)
                implements = class_match.group(3) or ""
                current_class = class_name
                class_brace_depth = brace_depth

                node = CodeNode(
                    name=class_name,
                    node_type=NodeType.CLASS,
                    file_path=file_path,
                    line_number=i + 1,
                    signature=f"class {class_name}" + (f" extends {extends}" if extends else ""),
                    docstring=self.extract_docstring(lines, i - 10),
                    decorators=list(pending_annotations),
                )
                result.nodes.append(node)

                if extends:
                    result.edges.append(
                        CodeEdge(
                            source=class_name,
                            target=extends,
                            edge_type=EdgeType.INHERITS,
                            file_path=file_path,
                            line_number=i + 1,
                        )
                    )

                if implements:
                    for impl in implements.split(","):
                        impl = impl.strip()
                        if impl:
                            result.edges.append(
                                CodeEdge(
                                    source=class_name,
                                    target=impl,
                                    edge_type=EdgeType.IMPLEMENTS,
                                    file_path=file_path,
                                    line_number=i + 1,
                                )
                            )

                for ann in pending_annotations:
                    result.edges.append(
                        CodeEdge(
                            source=ann,
                            target=class_name,
                            edge_type=EdgeType.DECORATES,
                            file_path=file_path,
                            line_number=i + 1,
                        )
                    )
                pending_annotations = []
                continue

            # Method definition (inside a class)
            if current_class:
                method_match = self.RE_METHOD.search(stripped)
                if method_match:
                    return_type = method_match.group(1)
                    method_name = method_match.group(2)
                    params = method_match.group(3) or ""

                    # Skip keywords that might match
                    if method_name in ("if", "else", "for", "while", "switch", "return", "new", "class", "interface", "enum"):
                        continue
                    if return_type in ("if", "else", "for", "while", "switch", "return", "new", "class", "interface", "enum", "import", "package"):
                        continue

                    full_name = f"{current_class}.{method_name}"

                    node = CodeNode(
                        name=full_name,
                        node_type=NodeType.METHOD,
                        file_path=file_path,
                        line_number=i + 1,
                        signature=f"{return_type} {method_name}({params})",
                        docstring=self.extract_docstring(lines, i - 10),
                        decorators=list(pending_annotations),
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

                    for ann in pending_annotations:
                        result.edges.append(
                            CodeEdge(
                                source=ann,
                                target=full_name,
                                edge_type=EdgeType.DECORATES,
                                file_path=file_path,
                                line_number=i + 1,
                            )
                        )
                    pending_annotations = []
                    continue

            pending_annotations = []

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
            metadata={"package": package_name, "total_lines": result.total_lines},
        )
        result.nodes.insert(0, file_node)

        return result

    def _extract_imports(self, source: str, file_path: str, result: ParseResult) -> None:
        """Extract import statements."""
        for match in self.RE_IMPORT.finditer(source):
            module = match.group(1)
            result.nodes.append(
                CodeNode(
                    name=module,
                    node_type=NodeType.IMPORT,
                    file_path=file_path,
                    metadata={"style": "java"},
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
        java_builtins = {
            "if", "else", "for", "while", "do", "switch", "case", "default",
            "break", "continue", "return", "try", "catch", "finally", "throw",
            "throws", "new", "class", "interface", "enum", "extends", "implements",
            "import", "package", "public", "private", "protected", "static",
            "final", "abstract", "synchronized", "volatile", "transient",
            "native", "void", "boolean", "byte", "char", "short", "int",
            "long", "float", "double", "true", "false", "null", "this", "super",
            "instanceof", "assert", "System", "String", "Integer", "Long",
            "Double", "Float", "Boolean", "Object", "Class", "Thread",
            "Runnable", "Exception", "RuntimeException", "List", "ArrayList",
            "Map", "HashMap", "Set", "HashSet", "Arrays", "Collections",
            "Math", "println", "print", "printf", "valueOf", "toString",
            "equals", "hashCode", "getClass", "clone", "finalize",
        }

        func_names = {n.name for n in result.nodes if n.node_type in (NodeType.FUNCTION, NodeType.METHOD)}

        for match in self.RE_FUNC_CALL.finditer(source):
            call_name = match.group(1)
            if call_name not in java_builtins and call_name not in func_names:
                result.edges.append(
                    CodeEdge(
                        source=file_path,
                        target=call_name,
                        edge_type=EdgeType.CALLS,
                        file_path=file_path,
                    )
                )
