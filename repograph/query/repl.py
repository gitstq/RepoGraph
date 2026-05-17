"""
Interactive REPL for RepoGraph query engine.
Provides auto-completion and command history.
"""

from __future__ import annotations

import cmd
import os
import readline
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .engine import QueryEngine


class ReplSession(cmd.Cmd):
    """Interactive REPL session for querying the code knowledge graph."""

    intro = (
        "RepoGraph Interactive Query REPL\n"
        "Type 'help' for available commands, 'quit' to exit."
    )
    prompt = "repograph> "

    def __init__(self, engine: QueryEngine) -> None:
        """Initialize the REPL session.

        Args:
            engine: The query engine to use for executing queries.
        """
        super().__init__()
        self.engine = engine

        # Set up command history
        history_file = os.path.expanduser("~/.repograph_history")
        if os.path.exists(history_file):
            try:
                readline.read_history_file(history_file)
            except (OSError, IOError):
                pass

        readline.set_completer_delims(" \t\n")
        readline.parse_and_bind("tab: complete")

        # Store history file path for saving on exit
        self._history_file = history_file

    def precmd(self, line: str) -> str:
        """Pre-process command line."""
        return line.strip()

    def default(self, line: str) -> bool | None:
        """Handle unknown commands as query expressions."""
        if not line:
            return False

        # Parse the query
        parts = line.split(None, 1)
        query_type = parts[0]
        args = parts[1] if len(parts) > 1 else ""

        # Execute the query
        result = self._execute_query(query_type, args)
        self._display_result(result)
        return False

    def do_help(self, arg: str) -> None:
        """Show help information."""
        result = self.engine.execute("help")
        self._display_result(result)

    def do_quit(self, arg: str) -> bool:
        """Exit the REPL session."""
        # Save history
        try:
            readline.write_history_file(self._history_file)
        except (OSError, IOError):
            pass
        print("Goodbye!")
        return True

    def do_exit(self, arg: str) -> bool:
        """Exit the REPL session."""
        return self.do_quit(arg)

    def do_find_function(self, arg: str) -> None:
        """Find functions by name pattern."""
        if not arg:
            print("Usage: find-function <pattern>")
            return
        result = self._execute_query("find-function", arg)
        self._display_result(result)

    def do_find_class(self, arg: str) -> None:
        """Find classes by name pattern."""
        if not arg:
            print("Usage: find-class <pattern>")
            return
        result = self._execute_query("find-class", arg)
        self._display_result(result)

    def do_find(self, arg: str) -> None:
        """Find any node by name pattern."""
        if not arg:
            print("Usage: find <pattern>")
            return
        result = self._execute_query("find", arg)
        self._display_result(result)

    def do_list_imports(self, arg: str) -> None:
        """List imports for a file."""
        if not arg:
            print("Usage: list-imports <file>")
            return
        result = self._execute_query("list-imports", arg)
        self._display_result(result)

    def do_call_graph(self, arg: str) -> None:
        """Show call graph for a function."""
        if not arg:
            print("Usage: call-graph <func> [depth]")
            return
        parts = arg.split()
        func_name = parts[0]
        depth = int(parts[1]) if len(parts) > 1 else 1
        result = self._execute_query("call-graph", func_name, depth=depth)
        self._display_result(result)

    def do_deps(self, arg: str) -> None:
        """Show dependencies for a file."""
        if not arg:
            print("Usage: deps <file>")
            return
        result = self._execute_query("deps", arg)
        self._display_result(result)

    def do_stats(self, arg: str) -> None:
        """Show repository statistics."""
        result = self._execute_query("stats")
        self._display_result(result)

    def do_export(self, arg: str) -> None:
        """Export graph data."""
        fmt = arg.strip() or "json"
        result = self._execute_query("export", fmt)
        self._display_result(result)

    def complete(self, text: str, state: int) -> str | None:
        """Provide auto-completion for commands."""
        commands = [
            "find-function ", "find-class ", "find ",
            "list-imports ", "call-graph ", "deps ",
            "stats", "export ", "help", "quit", "exit",
        ]

        if not text:
            if state < len(commands):
                return commands[state]
            return None

        matches = [c for c in commands if c.startswith(text)]
        if state < len(matches):
            return matches[state]
        return None

    def _execute_query(self, query_type: str, arg: str = "", **kwargs) -> "QueryEngine":
        """Execute a query with the given arguments."""
        args = arg.split() if arg else []
        return self.engine.execute(query_type, *args, **kwargs)

    def _display_result(self, result) -> None:
        """Display a query result using the display utility."""
        from ..utils.display import Display

        display = Display()
        display.show_query_result(result)

    def run(self) -> None:
        """Start the REPL session."""
        try:
            self.cmdloop()
        except KeyboardInterrupt:
            print("\nInterrupted. Use 'quit' or 'exit' to exit.")
            self.run()
