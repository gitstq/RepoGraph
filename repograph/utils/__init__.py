"""
Utility display module for RepoGraph.
Provides rich terminal output with graceful fallback to plain text.
"""

from __future__ import annotations

import json
import os
import sys
from typing import Any, Optional

# Try to import rich for enhanced output
try:
    from rich.console import Console
    from rich.panel import Panel
    from rich.table import Table
    from rich.tree import Tree
    from rich.syntax import Syntax
    from rich import box

    HAS_RICH = True
except ImportError:
    HAS_RICH = False


class Display:
    """Terminal display utility with rich support and plain text fallback."""

    def __init__(self, use_rich: bool = True, json_output: bool = False) -> None:
        """Initialize the display.

        Args:
            use_rich: Whether to use rich for output (if available).
            json_output: Whether to output in JSON format.
        """
        self.use_rich = use_rich and HAS_RICH
        self.json_output = json_output
        self._console = Console() if self.use_rich else None

    def print(self, message: str = "", style: str = "") -> None:
        """Print a message to the terminal.

        Args:
            message: The message to print.
            style: Optional rich style string.
        """
        if self.json_output:
            return

        if self.use_rich and self._console:
            self._console.print(message, style=style)
        else:
            print(message)

    def print_error(self, message: str) -> None:
        """Print an error message."""
        if self.json_output:
            print(json.dumps({"error": message}, ensure_ascii=False))
            return

        if self.use_rich and self._console:
            self._console.print(f"[bold red]Error:[/bold red] {message}")
        else:
            print(f"Error: {message}", file=sys.stderr)

    def print_warning(self, message: str) -> None:
        """Print a warning message."""
        if self.json_output:
            return

        if self.use_rich and self._console:
            self._console.print(f"[bold yellow]Warning:[/bold yellow] {message}")
        else:
            print(f"Warning: {message}")

    def print_success(self, message: str) -> None:
        """Print a success message."""
        if self.json_output:
            return

        if self.use_rich and self._console:
            self._console.print(f"[bold green]{message}[/bold green]")
        else:
            print(message)

    def print_header(self, title: str) -> None:
        """Print a section header."""
        if self.json_output:
            return

        if self.use_rich and self._console:
            self._console.rule(f"[bold blue]{title}[/bold blue]")
        else:
            print(f"\n{'=' * 60}")
            print(f"  {title}")
            print(f"{'=' * 60}")

    def show_query_result(self, result: Any) -> None:
        """Display a query result.

        Args:
            result: A QueryResult object.
        """
        if self.json_output:
            print(json.dumps(result.to_dict(), indent=2, ensure_ascii=False))
            return

        if result.is_error:
            self.print_error(result.error)
            return

        if result.message:
            self.print(f"\n{result.message}")

        data = result.data

        if isinstance(data, list):
            self._show_list_result(data, result.query_type)
        elif isinstance(data, dict):
            self._show_dict_result(data, result.query_type)
        elif isinstance(data, str):
            self.print(data)
        elif result.is_empty:
            self.print_warning("No results found.")

    def _show_list_result(self, data: list, query_type: str) -> None:
        """Display a list result."""
        if not data:
            self.print_warning("No results found.")
            return

        if self.use_rich and self._console:
            if query_type in ("find-function", "find-class", "find"):
                table = Table(
                    title=f"Results ({len(data)})",
                    box=box.ROUNDED,
                    show_lines=True,
                )
                table.add_column("Name", style="cyan", no_wrap=True)
                table.add_column("Type", style="green")
                table.add_column("File", style="yellow")
                table.add_column("Line", style="magenta", justify="right")

                for item in data:
                    name = item.get("name", "")
                    node_type = item.get("node_type", "")
                    file_path = item.get("file_path", "")
                    line = str(item.get("line_number", ""))
                    # Shorten file path
                    if len(file_path) > 40:
                        file_path = "..." + file_path[-37:]
                    table.add_row(name, node_type, file_path, line)

                self._console.print(table)

            elif query_type == "list-imports":
                table = Table(
                    title=f"Imports ({len(data)})",
                    box=box.ROUNDED,
                )
                table.add_column("Source", style="cyan")
                table.add_column("Target", style="green")
                table.add_column("Type", style="yellow")

                for item in data:
                    table.add_row(
                        item.get("source", ""),
                        item.get("target", ""),
                        item.get("edge_type", ""),
                    )
                self._console.print(table)

            else:
                # Generic table
                if data:
                    keys = list(data[0].keys())
                    table = Table(
                        title=f"Results ({len(data)})",
                        box=box.ROUNDED,
                    )
                    for key in keys[:6]:  # Limit columns
                        table.add_column(key.replace("_", " ").title())
                    for item in data:
                        row = [str(item.get(k, "")) for k in keys[:6]]
                        table.add_row(*row)
                    self._console.print(table)
        else:
            # Plain text output
            for item in data:
                if isinstance(item, dict):
                    name = item.get("name", "")
                    node_type = item.get("node_type", "")
                    file_path = item.get("file_path", "")
                    line = item.get("line_number", "")
                    if query_type in ("find-function", "find-class", "find"):
                        print(f"  {name} [{node_type}] ({file_path}:{line})")
                    else:
                        print(f"  {name}: {node_type}")
                else:
                    print(f"  {item}")

    def _show_dict_result(self, data: dict, query_type: str) -> None:
        """Display a dictionary result."""
        if self.use_rich and self._console:
            if query_type == "stats":
                self._show_stats(data)
            elif query_type == "call-graph":
                self._show_call_graph(data)
            elif query_type == "deps":
                self._show_deps(data)
            elif query_type == "help":
                self._show_help(data)
            else:
                # Generic dict display
                self._console.print_json(json.dumps(data, indent=2, ensure_ascii=False))
        else:
            # Plain text output
            if query_type == "stats":
                self._show_stats_plain(data)
            elif query_type == "call-graph":
                self._show_call_graph_plain(data)
            elif query_type == "deps":
                self._show_deps_plain(data)
            elif query_type == "help":
                self._show_help_plain(data)
            else:
                print(json.dumps(data, indent=2, ensure_ascii=False))

    def _show_stats(self, data: dict) -> None:
        """Display statistics with rich formatting."""
        table = Table(title="Repository Statistics", box=box.ROUNDED)
        table.add_column("Metric", style="cyan")
        table.add_column("Value", style="green", justify="right")

        stats_items = [
            ("Total Files", data.get("total_files", 0)),
            ("Total Classes", data.get("total_classes", 0)),
            ("Total Functions", data.get("total_functions", 0)),
            ("Total Methods", data.get("total_methods", 0)),
            ("Total Variables", data.get("total_variables", 0)),
            ("Total Imports", data.get("total_imports", 0)),
            ("Total Nodes", data.get("total_nodes", 0)),
            ("Total Edges", data.get("total_edges", 0)),
            ("Total Lines", data.get("total_lines", 0)),
        ]

        for label, value in stats_items:
            table.add_row(label, str(value))

        self._console.print(table)

        # Show language breakdown
        languages = data.get("languages", {})
        if languages:
            lang_table = Table(title="Languages", box=box.ROUNDED)
            lang_table.add_column("Extension", style="cyan")
            lang_table.add_column("Files", style="green", justify="right")
            for ext, count in sorted(languages.items(), key=lambda x: -x[1]):
                lang_table.add_row(ext, str(count))
            self._console.print(lang_table)

    def _show_stats_plain(self, data: dict) -> None:
        """Display statistics in plain text."""
        print("\n  Repository Statistics")
        print("  " + "-" * 40)
        print(f"  Total Files:      {data.get('total_files', 0)}")
        print(f"  Total Classes:    {data.get('total_classes', 0)}")
        print(f"  Total Functions:  {data.get('total_functions', 0)}")
        print(f"  Total Methods:    {data.get('total_methods', 0)}")
        print(f"  Total Variables:  {data.get('total_variables', 0)}")
        print(f"  Total Imports:    {data.get('total_imports', 0)}")
        print(f"  Total Nodes:      {data.get('total_nodes', 0)}")
        print(f"  Total Edges:      {data.get('total_edges', 0)}")
        print(f"  Total Lines:      {data.get('total_lines', 0)}")

        languages = data.get("languages", {})
        if languages:
            print("\n  Languages:")
            for ext, count in sorted(languages.items(), key=lambda x: -x[1]):
                print(f"    {ext}: {count} files")

    def _show_call_graph(self, data: dict, depth: int = 0, tree: Optional[Any] = None) -> None:
        """Display a call graph as a tree."""
        if tree is None:
            tree = Tree(f"[bold]{data.get('name', 'root')}[/bold]")

        for call in data.get("calls", []):
            branch = tree.add(f"[green]{call.get('name', '?')}[/green]")
            if call.get("calls"):
                self._show_call_graph(call, depth + 1, branch)

        if depth == 0:
            self._console.print(tree)

    def _show_call_graph_plain(self, data: dict, indent: int = 0) -> None:
        """Display a call graph in plain text."""
        prefix = "  " * indent
        print(f"{prefix}{data.get('name', '?')}")
        for call in data.get("calls", []):
            self._show_call_graph_plain(call, indent + 1)

    def _show_deps(self, data: dict) -> None:
        """Display dependency information."""
        # Check if this is a multi-file deps result (dict of file -> deps)
        has_file_key = "file" in data or "imports" in data or "imported_by" in data
        if not has_file_key:
            # Multi-file deps: iterate over each file
            for file_name, dep_data in data.items():
                self._show_single_deps(dep_data if isinstance(dep_data, dict) else {"file": file_name})
            return

        self._show_single_deps(data)

    def _show_single_deps(self, data: dict) -> None:
        """Display dependency info for a single file."""
        file_name = data.get("file", "unknown")

        imports = data.get("imports", [])
        imported_by = data.get("imported_by", [])

        table = Table(title=f"Dependencies: {os.path.basename(file_name)}", box=box.ROUNDED)
        table.add_column("Direction", style="cyan")
        table.add_column("Module", style="green")

        for imp in imports:
            short = os.path.basename(imp) if len(imp) > 50 else imp
            table.add_row("imports", short)

        for imp_by in imported_by:
            short = os.path.basename(imp_by) if len(imp_by) > 50 else imp_by
            table.add_row("imported by", short)

        if imports or imported_by:
            self._console.print(table)
        else:
            self.print_warning("No dependencies found.")

    def _show_deps_plain(self, data: dict) -> None:
        """Display dependency information in plain text."""
        has_file_key = "file" in data or "imports" in data or "imported_by" in data
        if not has_file_key:
            for file_name, dep_data in data.items():
                self._show_single_deps_plain(dep_data if isinstance(dep_data, dict) else {"file": file_name})
            return

        self._show_single_deps_plain(data)

    def _show_single_deps_plain(self, data: dict) -> None:
        """Display dependency info for a single file in plain text."""
        file_name = data.get("file", "unknown")
        print(f"\n  Dependencies: {os.path.basename(file_name)}")
        print("  " + "-" * 40)

        imports = data.get("imports", [])
        imported_by = data.get("imported_by", [])

        if imports:
            print("  Imports:")
            for imp in imports:
                print(f"    -> {imp}")

        if imported_by:
            print("  Imported by:")
            for imp_by in imported_by:
                print(f"    <- {imp_by}")

        if not imports and not imported_by:
            print("  No dependencies found.")

    def _show_help(self, data: dict) -> None:
        """Display help information."""
        queries = data.get("queries", [])

        if self.use_rich and self._console:
            table = Table(title="Available Queries", box=box.ROUNDED)
            table.add_column("Command", style="cyan")
            table.add_column("Description", style="white")
            table.add_column("Example", style="green")

            for q in queries:
                table.add_row(
                    q.get("name", ""),
                    q.get("description", ""),
                    q.get("example", ""),
                )

            self._console.print(table)
        else:
            print("\n  Available Queries:")
            print("  " + "-" * 60)
            for q in queries:
                print(f"  {q.get('name', '')}")
                print(f"    {q.get('description', '')}")
                print(f"    Example: {q.get('example', '')}")
                print()

    def show_index_progress(self, file_path: str, total: int, current: int) -> None:
        """Show indexing progress."""
        if self.json_output:
            return

        if self.use_rich and self._console:
            self._console.print(
                f"  [dim][{current}/{total}][/dim] Parsing: {file_path}"
            )
        else:
            print(f"  [{current}/{total}] Parsing: {file_path}")

    def show_banner(self) -> None:
        """Show the RepoGraph banner."""
        if self.json_output:
            return

        banner = r"""
   ____              _            ____  _        _   _
  / ___| _ __  _ __(_)_ __   __ | __ )(_) ___  | |_| |__   ___
  \___ \| '_ \| '__| | '_ \ / _` |  _ \| |/ _ \ | __| '_ \ / _ \
   ___) | |_) | |  | | | | | (_| | |_) | |  __/ | |_| | | |  __/
  |____/| .__/|_|  |_|_| |_|\__, |____/|_|\___|  \__|_| |_|\___|
        |_|                  |___/
        """
        if self.use_rich and self._console:
            self._console.print(banner, style="bold blue")
        else:
            print(banner)
