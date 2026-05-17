"""
Rust source code parser.
Extracts functions, structs, traits, enums, impls, imports, and call relationships.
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


class RustParser(BaseParser):
    """Parser for Rust source files."""

    language = "rust"
    extensions = [".rs"]
    single_line_comment = "//"
    multi_line_comment_start = "/*"
    multi_line_comment_end = "*/"

    # Regex patterns
    RE_USE = re.compile(r"use\s+([\w:]+)(?:::\{[^}]+\})?(?:\s+as\s+(\w+))?\s*;", re.MULTILINE)
    RE_MOD = re.compile(r"mod\s+(\w+)\s*;", re.MULTILINE)
    RE_FN = re.compile(
        r"(?:pub\s+)?(?:async\s+)?fn\s+(\w+)\s*(?:<[^>]*>)?\s*\(([^)]*)\)",
    )
    RE_STRUCT = re.compile(r"(?:pub\s+)?struct\s+(\w+)(?:<[^>]*>)?\s*(?:\([^)]*\)|\{)?")
    RE_ENUM = re.compile(r"(?:pub\s+)?enum\s+(\w+)(?:<[^>]*>)?\s*\{")
    RE_TRAIT = re.compile(r"(?:pub\s+)?trait\s+(\w+)(?:<[^>]*>)?(?:\s*:\s*([\w,\s]+))?\s*\{")
    RE_IMPL = re.compile(
        r"(?:pub\s+)?impl(?:<[^>]*>)?\s+(\w+)(?:<[^>]*>)?\s*(?:for\s+(\w+)(?:<[^>]*>)?)?\s*\{",
    )
    RE_MACRO_CALL = re.compile(r"(\w+)!\s*\(")
    RE_FUNC_CALL = re.compile(r"(\w+)\s*\(")
    RE_STATIC_CONST = re.compile(r"(?:pub\s+)?(?:static|const)\s+(\w+)", re.MULTILINE)

    def parse(self, source: str, file_path: str) -> ParseResult:
        """Parse Rust source code."""
        result = ParseResult(file_path=file_path, language=self.language)
        result.total_lines = self.count_lines(source)

        lines = source.split("\n")
        current_impl: Optional[str] = None  # The type being implemented
        current_impl_for: Optional[str] = None  # The trait being implemented for
        brace_depth = 0
        impl_brace_depth = 0

        for i, line in enumerate(lines):
            stripped = line.strip()

            if not stripped or stripped.startswith("//"):
                continue

            brace_depth += stripped.count("{") - stripped.count("}")

            # Reset impl context
            if current_impl and brace_depth <= impl_brace_depth:
                current_impl = None
                current_impl_for = None

            # use statement
            use_match = self.RE_USE.search(stripped)
            if use_match:
                module_path = use_match.group(1)
                alias = use_match.group(2)
                result.nodes.append(
                    CodeNode(
                        name=module_path,
                        node_type=NodeType.IMPORT,
                        file_path=file_path,
                        line_number=i + 1,
                        metadata={"alias": alias, "style": "use"},
                    )
                )
                result.edges.append(
                    CodeEdge(
                        source=file_path,
                        target=module_path,
                        edge_type=EdgeType.IMPORTS,
                        file_path=file_path,
                        line_number=i + 1,
                    )
                )
                continue

            # mod statement
            mod_match = self.RE_MOD.search(stripped)
            if mod_match:
                mod_name = mod_match.group(1)
                result.nodes.append(
                    CodeNode(
                        name=mod_name,
                        node_type=NodeType.MODULE,
                        file_path=file_path,
                        line_number=i + 1,
                    )
                )
                continue

            # impl block
            impl_match = self.RE_IMPL.search(stripped)
            if impl_match:
                current_impl = impl_match.group(1)
                current_impl_for = impl_match.group(2)
                impl_brace_depth = brace_depth

                if current_impl_for:
                    # impl Trait for Type
                    result.edges.append(
                        CodeEdge(
                            source=current_impl_for,
                            target=current_impl,
                            edge_type=EdgeType.IMPLEMENTS,
                            file_path=file_path,
                            line_number=i + 1,
                        )
                    )
                continue

            # Trait definition
            trait_match = self.RE_TRAIT.search(stripped)
            if trait_match:
                trait_name = trait_match.group(1)
                super_traits = trait_match.group(2) or ""

                node = CodeNode(
                    name=trait_name,
                    node_type=NodeType.CLASS,
                    file_path=file_path,
                    line_number=i + 1,
                    signature=f"trait {trait_name}",
                    metadata={"subtype": "trait"},
                )
                result.nodes.append(node)

                if super_traits:
                    for st in super_traits.split(","):
                        st = st.strip()
                        if st:
                            result.edges.append(
                                CodeEdge(
                                    source=trait_name,
                                    target=st,
                                    edge_type=EdgeType.INHERITS,
                                    file_path=file_path,
                                    line_number=i + 1,
                                )
                            )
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
                    signature=f"struct {struct_name}",
                    metadata={"subtype": "struct"},
                )
                result.nodes.append(node)
                continue

            # Enum definition
            enum_match = self.RE_ENUM.search(stripped)
            if enum_match:
                enum_name = enum_match.group(1)
                node = CodeNode(
                    name=enum_name,
                    node_type=NodeType.CLASS,
                    file_path=file_path,
                    line_number=i + 1,
                    signature=f"enum {enum_name}",
                    metadata={"subtype": "enum"},
                )
                result.nodes.append(node)
                continue

            # Function/method definition
            fn_match = self.RE_FN.search(stripped)
            if fn_match:
                fn_name = fn_match.group(1)
                params = fn_match.group(2) or ""

                if fn_name in ("if", "else", "for", "while", "loop", "match", "let", "mut"):
                    continue

                is_method = current_impl is not None
                full_name = f"{current_impl}::{fn_name}" if current_impl else fn_name

                node = CodeNode(
                    name=full_name,
                    node_type=NodeType.METHOD if is_method else NodeType.FUNCTION,
                    file_path=file_path,
                    line_number=i + 1,
                    signature=f"fn {fn_name}({params})",
                    parent=current_impl,
                )
                result.nodes.append(node)

                if current_impl:
                    result.edges.append(
                        CodeEdge(
                            source=current_impl,
                            target=full_name,
                            edge_type=EdgeType.CONTAINS,
                            file_path=file_path,
                            line_number=i + 1,
                        )
                    )
                continue

            # Static/const
            sc_match = self.RE_STATIC_CONST.search(stripped)
            if sc_match:
                var_name = sc_match.group(1)
                node = CodeNode(
                    name=var_name,
                    node_type=NodeType.VARIABLE,
                    file_path=file_path,
                    line_number=i + 1,
                )
                result.nodes.append(node)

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

    def _extract_calls(self, source: str, file_path: str, result: ParseResult) -> None:
        """Extract function calls from source."""
        rust_builtins = {
            "fn", "let", "mut", "const", "static", "struct", "enum", "trait",
            "impl", "use", "mod", "pub", "crate", "super", "self", "Self",
            "if", "else", "for", "while", "loop", "match", "return", "break",
            "continue", "where", "type", "as", "in", "ref", "move", "async",
            "await", "unsafe", "extern", "true", "false", "Some", "None",
            "Ok", "Err", "Vec", "String", "Box", "Rc", "Arc", "Option",
            "Result", "HashMap", "HashSet", "println", "eprintln", "print",
            "format", "panic", "assert", "assert_eq", "assert_ne",
            "todo", "unimplemented", "unreachable", "dbg", "vec",
            "String::new", "String::from", "Vec::new", "to_string",
            "clone", "to_owned", "into", "iter", "collect", "map", "filter",
            "fold", "unwrap", "expect", "is_some", "is_none", "is_ok", "is_err",
        }

        func_names = {n.name for n in result.nodes if n.node_type in (NodeType.FUNCTION, NodeType.METHOD)}

        for match in self.RE_FUNC_CALL.finditer(source):
            call_name = match.group(1)
            if call_name not in rust_builtins and call_name not in func_names:
                result.edges.append(
                    CodeEdge(
                        source=file_path,
                        target=call_name,
                        edge_type=EdgeType.CALLS,
                        file_path=file_path,
                    )
                )
