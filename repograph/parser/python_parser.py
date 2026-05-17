"""
Python source code parser.
Extracts functions, classes, imports, decorators, and call relationships.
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


class PythonParser(BaseParser):
    """Parser for Python source files."""

    language = "python"
    extensions = [".py"]
    single_line_comment = "#"
    multi_line_comment_start = '"""'
    multi_line_comment_end = '"""'

    # Regex patterns
    RE_IMPORT = re.compile(
        r"^(?:from\s+([\w.]+)\s+)?import\s+(.+?)(?:\s+as\s+(\w+))?$",
        re.MULTILINE,
    )
    RE_CLASS = re.compile(
        r"^class\s+(\w+)(?:\(([^)]*)\))?\s*:",
        re.MULTILINE,
    )
    RE_FUNCTION = re.compile(
        r"^(?:async\s+)?def\s+(\w+)\s*\(([^)]*)\)\s*(?:->.*?)?:",
        re.MULTILINE,
    )
    RE_DECORATOR = re.compile(r"^@([\w.]+)(?:\([^)]*\))?\s*$", re.MULTILINE)
    RE_ASSIGNMENT = re.compile(r"^(\w+)\s*[:=]\s*", re.MULTILINE)
    RE_FUNC_CALL = re.compile(r"(\w+)\s*\(")

    def parse(self, source: str, file_path: str) -> ParseResult:
        """Parse Python source code."""
        result = ParseResult(file_path=file_path, language=self.language)
        result.total_lines = self.count_lines(source)

        lines = source.split("\n")

        # Track current class context for methods
        current_class: Optional[str] = None
        class_indent: int = -1  # Indentation level where the class was defined
        pending_decorators: list[str] = []

        for i, line in enumerate(lines):
            stripped = line.strip()

            # Skip empty lines and pure comments
            if not stripped or stripped.startswith("#"):
                continue

            # Track indentation to detect class scope exit
            if current_class is not None and stripped:
                current_indent = len(line) - len(line.lstrip())
                # If we're back at or below the class definition indent, exit class scope
                if current_indent <= class_indent:
                    current_class = None
                    class_indent = -1

            # Collect decorators
            dec_match = self.RE_DECORATOR.match(stripped)
            if dec_match:
                pending_decorators.append(dec_match.group(1))
                continue

            # Class definition
            class_match = self.RE_CLASS.match(stripped)
            if class_match:
                class_name = class_match.group(1)
                bases = class_match.group(2) or ""
                current_class = class_name
                class_indent = len(line) - len(line.lstrip())

                docstring = self.extract_docstring(lines, i + 1)
                node = CodeNode(
                    name=class_name,
                    node_type=NodeType.CLASS,
                    file_path=file_path,
                    line_number=i + 1,
                    signature=f"class {class_name}({bases})",
                    docstring=docstring,
                    decorators=list(pending_decorators),
                )
                result.nodes.append(node)

                # Inheritance edges
                for base in bases.split(","):
                    base = base.strip()
                    if base and base not in ("object", ""):
                        result.edges.append(
                            CodeEdge(
                                source=class_name,
                                target=base,
                                edge_type=EdgeType.INHERITS,
                                file_path=file_path,
                                line_number=i + 1,
                            )
                        )

                # Decorator edges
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

            # Function/method definition
            func_match = self.RE_FUNCTION.match(stripped)
            if func_match:
                func_name = func_match.group(1)
                params = func_match.group(2) or ""
                is_method = current_class is not None
                full_name = f"{current_class}.{func_name}" if current_class else func_name

                docstring = self.extract_docstring(lines, i + 1)
                node = CodeNode(
                    name=full_name,
                    node_type=NodeType.METHOD if is_method else NodeType.FUNCTION,
                    file_path=file_path,
                    line_number=i + 1,
                    signature=f"def {func_name}({params})",
                    docstring=docstring,
                    decorators=list(pending_decorators),
                    parent=current_class,
                )
                result.nodes.append(node)

                # Contains edge (class -> method)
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

                # Decorator edges
                for dec in pending_decorators:
                    result.edges.append(
                        CodeEdge(
                            source=dec,
                            target=full_name,
                            edge_type=EdgeType.DECORATES,
                            file_path=file_path,
                            line_number=i + 1,
                        )
                    )

                # Extract function calls within the function body
                # Look ahead until the next def/class at the same or lower indentation
                func_calls = self._extract_function_calls(lines, i + 1, current_class)
                for call_name, call_line in func_calls:
                    result.edges.append(
                        CodeEdge(
                            source=full_name,
                            target=call_name,
                            edge_type=EdgeType.CALLS,
                            file_path=file_path,
                            line_number=call_line,
                        )
                    )

                pending_decorators = []
                # Reset current_class if indentation goes back
                # (handled by checking indentation of next non-empty line)
                continue

            # Module-level assignment (potential variable)
            if current_class is None:
                assign_match = self.RE_ASSIGNMENT.match(stripped)
                if assign_match and not stripped.startswith(("if ", "for ", "while ", "with ", "try:", "except", "return ", "import ", "from ")):
                    var_name = assign_match.group(1)
                    if var_name not in ("__",) and not var_name.startswith("_"):
                        node = CodeNode(
                            name=var_name,
                            node_type=NodeType.VARIABLE,
                            file_path=file_path,
                            line_number=i + 1,
                            parent=None,
                        )
                        result.nodes.append(node)

        # Reset current_class tracking based on indentation
        # (simplified: a non-indented line after a class resets context)
        # This is already handled by the flow above since we only set current_class
        # on class def and it persists until next class def

        # Extract imports
        self._extract_imports(source, file_path, result)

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
        """Extract import statements and create import edges."""
        for match in self.RE_IMPORT.finditer(source):
            module = match.group(1) or ""
            names = match.group(2) or ""
            alias = match.group(3)

            if module:
                # from X import Y
                result.nodes.append(
                    CodeNode(
                        name=module,
                        node_type=NodeType.IMPORT,
                        file_path=file_path,
                        metadata={"alias": alias, "style": "from"},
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
                # Also track individual imported names
                for name in names.split(","):
                    name = name.strip()
                    if name:
                        imported_name = alias if alias else name
                        result.nodes.append(
                            CodeNode(
                                name=imported_name,
                                node_type=NodeType.IMPORT,
                                file_path=file_path,
                                metadata={"from_module": module, "style": "from_import"},
                            )
                        )
            else:
                # import X, Y, Z
                for name in names.split(","):
                    name = name.strip()
                    if name:
                        result.nodes.append(
                            CodeNode(
                                name=name,
                                node_type=NodeType.IMPORT,
                                file_path=file_path,
                                metadata={"style": "import"},
                            )
                        )
                        result.edges.append(
                            CodeEdge(
                                source=file_path,
                                target=name,
                                edge_type=EdgeType.IMPORTS,
                                file_path=file_path,
                            )
                        )

    def _extract_function_calls(
        self, lines: list[str], start: int, current_class: Optional[str]
    ) -> list[tuple[str, int]]:
        """Extract function calls within a function body."""
        calls: list[tuple[str, int]] = []
        base_indent = len(lines[start - 1]) - len(lines[start - 1].lstrip()) if start > 0 and start <= len(lines) else 0

        for i in range(start, len(lines)):
            line = lines[i]
            if not line.strip():
                continue

            # Check indentation
            current_indent = len(line) - len(line.lstrip())
            if current_indent <= base_indent and line.strip():
                # We've exited the function body
                break

            # Find function calls in this line
            for match in self.RE_FUNC_CALL.finditer(line):
                call_name = match.group(1)
                # Skip Python keywords and builtins
                if call_name in (
                    "if", "for", "while", "with", "class", "def", "return",
                    "print", "len", "range", "str", "int", "float", "list",
                    "dict", "set", "tuple", "bool", "type", "isinstance",
                    "hasattr", "getattr", "setattr", "super", "self",
                    "True", "False", "None", "assert", "raise", "yield",
                    "lambda", "not", "and", "or", "in", "is",
                ):
                    continue
                # Skip method calls on self/cls
                if "." in call_name:
                    parts = call_name.split(".")
                    if parts[0] in ("self", "cls"):
                        calls.append((call_name, i + 1))
                    continue
                calls.append((call_name, i + 1))

        return calls
