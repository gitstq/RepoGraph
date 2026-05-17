"""
CLI entry point for RepoGraph.
Provides command-line interface for indexing, querying, and exporting code knowledge graphs.
"""

from __future__ import annotations

import argparse
import os
import sys
from typing import Optional

from . import __version__


def create_parser() -> argparse.ArgumentParser:
    """Create the argument parser for the CLI."""
    parser = argparse.ArgumentParser(
        prog="repograph",
        description="RepoGraph: A lightweight code repository knowledge graph generator and query tool.",
        epilog="Examples:\n"
               "  repograph index ./my-project\n"
               "  repograph query find-function parse\n"
               "  repograph query stats\n"
               "  repograph repl\n"
               "  repograph export --format dot -o graph.dot\n"
               "  repograph stats\n",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )

    parser.add_argument(
        "--version",
        action="version",
        version=f"RepoGraph v{__version__}",
    )

    parser.add_argument(
        "--json",
        action="store_true",
        default=False,
        help="Output results in JSON format",
    )

    parser.add_argument(
        "--db",
        type=str,
        default=".repograph/graph.db",
        help="Path to the SQLite database file (default: .repograph/graph.db)",
    )

    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # index command
    index_parser = subparsers.add_parser(
        "index",
        help="Index a code repository",
        description="Parse and index a code repository to build the knowledge graph.",
    )
    index_parser.add_argument(
        "path",
        type=str,
        help="Path to the code repository directory",
    )
    index_parser.add_argument(
        "--no-incremental",
        action="store_true",
        default=False,
        help="Disable incremental indexing (re-parse all files)",
    )
    index_parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        default=False,
        help="Show detailed progress information",
    )

    # query command
    query_parser = subparsers.add_parser(
        "query",
        help="Execute a query against the indexed graph",
        description="Execute various queries against the code knowledge graph.",
    )
    query_parser.add_argument(
        "query_type",
        type=str,
        help="Type of query: find-function, find-class, find, list-imports, "
             "call-graph, deps, stats, export, help",
    )
    query_parser.add_argument(
        "args",
        nargs="*",
        type=str,
        help="Arguments for the query",
    )
    query_parser.add_argument(
        "--depth",
        type=int,
        default=1,
        help="Depth for call-graph queries (default: 1)",
    )

    # repl command
    repl_parser = subparsers.add_parser(
        "repl",
        help="Start interactive query REPL",
        description="Start an interactive REPL session for exploring the code knowledge graph.",
    )

    # stats command
    stats_parser = subparsers.add_parser(
        "stats",
        help="Show repository statistics",
        description="Display statistics about the indexed code repository.",
    )

    # export command
    export_parser = subparsers.add_parser(
        "export",
        help="Export the knowledge graph",
        description="Export the code knowledge graph to various formats.",
    )
    export_parser.add_argument(
        "--format",
        type=str,
        choices=["json", "dot"],
        default="json",
        help="Export format: json or dot (default: json)",
    )
    export_parser.add_argument(
        "-o", "--output",
        type=str,
        default=None,
        help="Output file path (default: stdout for json, graph.dot for dot)",
    )

    # clean command
    clean_parser = subparsers.add_parser(
        "clean",
        help="Clear all indexed data",
        description="Remove all indexed data from the database.",
    )
    clean_parser.add_argument(
        "--all",
        action="store_true",
        default=False,
        help="Also remove the database file itself",
    )

    return parser


def main(argv: Optional[list[str]] = None) -> int:
    """Main entry point for the CLI.

    Args:
        argv: Command-line arguments (defaults to sys.argv[1:]).

    Returns:
        Exit code (0 for success, non-zero for errors).
    """
    parser = create_parser()
    args = parser.parse_args(argv)

    if not args.command:
        parser.print_help()
        return 0

    # Import display utility
    from .utils.display import Display
    display = Display(use_rich=True, json_output=args.json)

    try:
        if args.command == "index":
            return cmd_index(args, display)
        elif args.command == "query":
            return cmd_query(args, display)
        elif args.command == "repl":
            return cmd_repl(args, display)
        elif args.command == "stats":
            return cmd_stats(args, display)
        elif args.command == "export":
            return cmd_export(args, display)
        elif args.command == "clean":
            return cmd_clean(args, display)
        else:
            parser.print_help()
            return 1

    except KeyboardInterrupt:
        display.print("\nOperation cancelled.")
        return 130
    except Exception as e:
        display.print_error(str(e))
        return 1


def cmd_index(args: argparse.Namespace, display: Display) -> int:
    """Handle the 'index' command."""
    from .graph.builder import GraphBuilder

    path = args.path
    if not os.path.isdir(path):
        display.print_error(f"Not a directory: {path}")
        return 1

    display.print_header("Indexing Repository")
    display.print(f"  Path: {os.path.abspath(path)}")
    display.print(f"  Database: {args.db}")
    display.print()

    builder = GraphBuilder(db_path=args.db)
    graph = builder.index_directory(
        root_path=path,
        incremental=not args.no_incremental,
        verbose=args.verbose,
    )

    stats = graph.get_stats()
    display.print_success(
        f"Indexing complete: {stats['total_files']} files, "
        f"{stats['total_functions']} functions, "
        f"{stats['total_classes']} classes, "
        f"{stats['total_lines']} lines of code"
    )

    return 0


def cmd_query(args: argparse.Namespace, display: Display) -> int:
    """Handle the 'query' command."""
    from .graph.builder import GraphBuilder
    from .query.engine import QueryEngine

    builder = GraphBuilder(db_path=args.db)

    try:
        graph = builder.load_graph()
    except Exception:
        display.print_error(
            "No indexed data found. Run 'repograph index <path>' first."
        )
        return 1

    if not graph.nodes:
        display.print_error(
            "The graph is empty. Run 'repograph index <path>' first."
        )
        return 1

    engine = QueryEngine(graph)
    query_args = args.args or []

    # Handle call-graph depth
    kwargs = {}
    if args.query_type == "call-graph" and args.depth:
        kwargs["depth"] = args.depth

    result = engine.execute(args.query_type, *query_args, **kwargs)
    display.show_query_result(result)

    return 0 if not result.is_error else 1


def cmd_repl(args: argparse.Namespace, display: Display) -> int:
    """Handle the 'repl' command."""
    from .graph.builder import GraphBuilder
    from .query.engine import QueryEngine
    from .query.repl import ReplSession

    builder = GraphBuilder(db_path=args.db)

    try:
        graph = builder.load_graph()
    except Exception:
        display.print_error(
            "No indexed data found. Run 'repograph index <path>' first."
        )
        return 1

    if not graph.nodes:
        display.print_error(
            "The graph is empty. Run 'repograph index <path>' first."
        )
        return 1

    engine = QueryEngine(graph)
    repl = ReplSession(engine)
    display.show_banner()
    repl.run()

    return 0


def cmd_stats(args: argparse.Namespace, display: Display) -> int:
    """Handle the 'stats' command."""
    from .graph.builder import GraphBuilder
    from .query.engine import QueryEngine

    builder = GraphBuilder(db_path=args.db)

    try:
        graph = builder.load_graph()
    except Exception:
        display.print_error(
            "No indexed data found. Run 'repograph index <path>' first."
        )
        return 1

    if not graph.nodes:
        display.print_error(
            "The graph is empty. Run 'repograph index <path>' first."
        )
        return 1

    engine = QueryEngine(graph)
    result = engine.execute("stats")
    display.show_query_result(result)

    return 0


def cmd_export(args: argparse.Namespace, display: Display) -> int:
    """Handle the 'export' command."""
    from .graph.builder import GraphBuilder

    builder = GraphBuilder(db_path=args.db)

    try:
        graph = builder.load_graph()
    except Exception:
        display.print_error(
            "No indexed data found. Run 'repograph index <path>' first."
        )
        return 1

    if not graph.nodes:
        display.print_error(
            "The graph is empty. Run 'repograph index <path>' first."
        )
        return 1

    fmt = args.format
    output_path = args.output

    if output_path is None:
        if fmt == "json":
            output_path = "repograph_export.json"
        else:
            output_path = "repograph_export.dot"

    display.print_header(f"Exporting Graph ({fmt.upper()})")

    try:
        if fmt == "json":
            builder.export_json(output_path)
        elif fmt == "dot":
            builder.export_dot(output_path)

        display.print_success(f"Graph exported to: {output_path}")
        return 0

    except Exception as e:
        display.print_error(f"Export failed: {e}")
        return 1


def cmd_clean(args: argparse.Namespace, display: Display) -> int:
    """Handle the 'clean' command."""
    from .graph.builder import GraphBuilder

    builder = GraphBuilder(db_path=args.db)
    builder.clear()

    display.print_success("Indexed data cleared.")

    if args.all:
        import os
        db_path = args.db
        if os.path.exists(db_path):
            os.remove(db_path)
            display.print_success(f"Database file removed: {db_path}")

        # Also remove the .repograph directory if empty
        db_dir = os.path.dirname(db_path)
        if db_dir and os.path.exists(db_dir):
            try:
                os.rmdir(db_dir)
                display.print_success(f"Directory removed: {db_dir}")
            except OSError:
                pass  # Directory not empty

    return 0


if __name__ == "__main__":
    sys.exit(main())
