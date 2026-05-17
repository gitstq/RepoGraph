"""
Parser module for RepoGraph.
Provides language-specific parsers that extract structural information from source code.
"""

from .base import BaseParser
from .python_parser import PythonParser
from .js_parser import JavaScriptParser
from .ts_parser import TypeScriptParser
from .go_parser import GoParser
from .rust_parser import RustParser
from .java_parser import JavaParser

__all__ = [
    "BaseParser",
    "PythonParser",
    "JavaScriptParser",
    "TypeScriptParser",
    "GoParser",
    "RustParser",
    "JavaParser",
]

# Mapping from file extension to parser class
PARSER_REGISTRY: dict[str, type[BaseParser]] = {
    ".py": PythonParser,
    ".js": JavaScriptParser,
    ".jsx": JavaScriptParser,
    ".ts": TypeScriptParser,
    ".tsx": TypeScriptParser,
    ".go": GoParser,
    ".rs": RustParser,
    ".java": JavaParser,
}


def get_parser(file_path: str) -> BaseParser | None:
    """Return the appropriate parser for the given file path, or None if unsupported."""
    import os

    _, ext = os.path.splitext(file_path)
    parser_cls = PARSER_REGISTRY.get(ext)
    if parser_cls is None:
        return None
    return parser_cls()
