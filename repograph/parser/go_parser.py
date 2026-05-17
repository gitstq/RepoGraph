"""
Go source code parser.
Extracts functions, structs, interfaces, imports, and call relationships.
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


class GoParser(BaseParser):
    """Parser for Go source files."""

    language = "go"
    extensions = [".go"]
    single_line_comment = "//"
    multi_line_comment_start = "/*"
    multi_line_comment_end = "*/"

    # Regex patterns
    RE_PACKAGE = re.compile(r"^package\s+(\w+)", re.MULTILINE)
    RE_IMPORT = re.compile(r'import\s+(?:\(\s*)?["\x60]([^"\x60]+)["\x60]', re.MULTILINE)
    RE_IMPORT_BLOCK = re.compile(r'import\s+\(([^)]+)\)', re.DOTALL)
    RE_FUNC = re.compile(
        r"func\s+(?:\([^)]+\)\s+)?(\w+)\s*\(([^)]*)\)",
    )
    RE_STRUCT = re.compile(r"type\s+(\w+)\s+struct\s*\{")
    RE_INTERFACE = re.compile(r"type\s+(\w+)\s+interface\s*\{")
    RE_METHOD = re.compile(
        r"func\s+\(([^)]+)\)\s*(\w+)\s*\(([^)]*)\)",
    )
    RE_TYPE_ALIAS = re.compile(r"type\s+(\w+)\s+(?:=\s*)?(\w+)")
    RE_FUNC_CALL = re.compile(r"(\w+)\s*\(")
    RE_VAR = re.compile(r"^(?:var|const)\s+(\w+)", re.MULTILINE)

    def parse(self, source: str, file_path: str) -> ParseResult:
        """Parse Go source code."""
        result = ParseResult(file_path=file_path, language=self.language)
        result.total_lines = self.count_lines(source)

        lines = source.split("\n")

        # Extract package name
        pkg_match = self.RE_PACKAGE.search(source)
        package_name = pkg_match.group(1) if pkg_match else "main"

        for i, line in enumerate(lines):
            stripped = line.strip()

            if not stripped or stripped.startswith("//"):
                continue

            # Struct definition
            struct_match = self.RE_STRUCT.search(stripped)
            if struct_match:
                struct_name = struct_match.group(1)
                node = CodeNode(
                    name=struct_name,
                    node_type=NodeType.CLASS,
                    file_path=file_path,
                    line_number=i + 1,
                    signature=f"type {struct_name} struct",
                    metadata={"subtype": "struct"},
                )
                result.nodes.append(node)
                continue

            # Interface definition
            interface_match = self.RE_INTERFACE.search(stripped)
            if interface_match:
                interface_name = interface_match.group(1)
                node = CodeNode(
                    name=interface_name,
                    node_type=NodeType.CLASS,
                    file_path=file_path,
                    line_number=i + 1,
                    signature=f"type {interface_name} interface",
                    metadata={"subtype": "interface"},
                )
                result.nodes.append(node)
                continue

            # Method definition (receiver function)
            method_match = self.RE_METHOD.search(stripped)
            if method_match:
                receiver = method_match.group(1)
                method_name = method_match.group(2)
                params = method_match.group(3) or ""

                # Extract receiver type
                receiver_type = self._extract_receiver_type(receiver)
                full_name = f"{receiver_type}.{method_name}" if receiver_type else method_name

                node = CodeNode(
                    name=full_name,
                    node_type=NodeType.METHOD,
                    file_path=file_path,
                    line_number=i + 1,
                    signature=f"func ({receiver}) {method_name}({params})",
                    parent=receiver_type,
                )
                result.nodes.append(node)

                if receiver_type:
                    result.edges.append(
                        CodeEdge(
                            source=receiver_type,
                            target=full_name,
                            edge_type=EdgeType.CONTAINS,
                            file_path=file_path,
                            line_number=i + 1,
                        )
                    )
                continue

            # Function definition
            func_match = self.RE_FUNC.search(stripped)
            if func_match:
                func_name = func_match.group(1)
                params = func_match.group(2) or ""

                if func_name not in ("func", "type", "var", "const", "import", "package"):
                    node = CodeNode(
                        name=func_name,
                        node_type=NodeType.FUNCTION,
                        file_path=file_path,
                        line_number=i + 1,
                        signature=f"func {func_name}({params})",
                    )
                    result.nodes.append(node)
                continue

            # Type alias
            type_match = self.RE_TYPE_ALIAS.search(stripped)
            if type_match:
                alias_name = type_match.group(1)
                target_type = type_match.group(2)
                node = CodeNode(
                    name=alias_name,
                    node_type=NodeType.VARIABLE,
                    file_path=file_path,
                    line_number=i + 1,
                    signature=f"type {alias_name} = {target_type}",
                    metadata={"subtype": "type_alias", "target_type": target_type},
                )
                result.nodes.append(node)
                continue

            # Var/const declarations
            var_match = self.RE_VAR.match(stripped)
            if var_match:
                var_name = var_match.group(1)
                node = CodeNode(
                    name=var_name,
                    node_type=NodeType.VARIABLE,
                    file_path=file_path,
                    line_number=i + 1,
                )
                result.nodes.append(node)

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

    def _extract_receiver_type(self, receiver: str) -> str:
        """Extract the type name from a Go receiver declaration."""
        # e.g., "s *Server" -> "Server", "r Reader" -> "Reader"
        parts = receiver.strip().split()
        if len(parts) >= 2:
            return parts[-1].lstrip("*")
        return ""

    def _extract_imports(self, source: str, file_path: str, result: ParseResult) -> None:
        """Extract import statements."""
        # Single imports
        for match in self.RE_IMPORT.finditer(source):
            module = match.group(1)
            result.nodes.append(
                CodeNode(
                    name=module,
                    node_type=NodeType.IMPORT,
                    file_path=file_path,
                    metadata={"style": "go"},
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

        # Import block
        block_match = self.RE_IMPORT_BLOCK.search(source)
        if block_match:
            block_content = block_match.group(1)
            for imp_match in re.finditer(r'["\x60]([^"\x60]+)["\x60]', block_content):
                module = imp_match.group(1)
                result.nodes.append(
                    CodeNode(
                        name=module,
                        node_type=NodeType.IMPORT,
                        file_path=file_path,
                        metadata={"style": "go_block"},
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
        go_builtins = {
            "func", "var", "const", "type", "struct", "interface", "map",
            "chan", "go", "defer", "return", "if", "else", "for", "range",
            "switch", "case", "default", "break", "continue", "fallthrough",
            "select", "package", "import", "make", "new", "len", "cap",
            "append", "copy", "delete", "close", "panic", "recover",
            "print", "println", "fmt", "true", "false", "nil", "iota",
            "string", "int", "int8", "int16", "int32", "int64",
            "uint", "uint8", "uint16", "uint32", "uint64",
            "float32", "float64", "complex64", "complex128",
            "byte", "rune", "error", "bool",
        }

        func_names = {n.name for n in result.nodes if n.node_type in (NodeType.FUNCTION, NodeType.METHOD)}

        for match in self.RE_FUNC_CALL.finditer(source):
            call_name = match.group(1)
            if call_name not in go_builtins and call_name not in func_names:
                result.edges.append(
                    CodeEdge(
                        source=file_path,
                        target=call_name,
                        edge_type=EdgeType.CALLS,
                        file_path=file_path,
                    )
                )
