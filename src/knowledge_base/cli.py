"""Command-line interface."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from knowledge_base.store import KnowledgeStore


def parser() -> argparse.ArgumentParser:
    root = argparse.ArgumentParser(prog="pkb", description="Your private local knowledge base.")
    root.add_argument("--db", default="knowledge.db", help="SQLite database path")
    commands = root.add_subparsers(dest="command", required=True)
    add = commands.add_parser("add", help="Add a text note")
    add.add_argument("title")
    add.add_argument("--text", help="Note content; otherwise read from stdin")
    add.add_argument("--source")
    add.add_argument("--tags", nargs="*", default=[])
    search = commands.add_parser("search", help="Search notes")
    search.add_argument("query")
    search.add_argument("--limit", type=int, default=10)
    show = commands.add_parser("show", help="Show a note")
    show.add_argument("id", type=int)
    commands.add_parser("list", help="List recent notes")
    delete = commands.add_parser("delete", help="Delete a note")
    delete.add_argument("id", type=int)
    export = commands.add_parser("export", help="Export all notes as JSON")
    export.add_argument("path")
    return root


def main() -> int:
    args = parser().parse_args()
    store = KnowledgeStore(Path(args.db).expanduser())
    try:
        if args.command == "add":
            content = args.text if args.text is not None else sys.stdin.read()
            note_id = store.add(args.title, content, args.source, args.tags)
            print(f"Saved note #{note_id}")
        elif args.command == "search":
            for item in store.search(args.query, args.limit):
                print(f"#{item['id']} {item['title']}\n  {item['excerpt']}")
        elif args.command == "show":
            item = store.get(args.id)
            if item is None:
                print("Note not found.", file=sys.stderr)
                return 1
            print(json.dumps(item, indent=2, ensure_ascii=False))
        elif args.command == "list":
            for item in store.list_notes():
                print(f"#{item['id']} {item['title']}")
        elif args.command == "delete":
            if not store.delete(args.id):
                print("Note not found.", file=sys.stderr)
                return 1
            print(f"Deleted note #{args.id}")
        elif args.command == "export":
            items = []
            for row in store.list_notes(limit=100):
                items.append(store.get(row["id"]))
            Path(args.path).expanduser().write_text(
                json.dumps(items, indent=2, ensure_ascii=False), encoding="utf-8"
            )
            print(f"Exported {len(items)} notes")
    except (ValueError, OSError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
