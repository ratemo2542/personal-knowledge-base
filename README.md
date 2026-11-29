# Personal Knowledge Base

A local-first, searchable knowledge library built with Python and SQLite. Your notes stay on your machine; there is no account, hosted database, telemetry, or external AI dependency.

## Features

- Add notes from a command argument or standard input.
- Search titles and note bodies using SQLite FTS5 full-text search.
- Apply tags and retain optional source references.
- Inspect, list, delete, and export notes as JSON.
- Parameterized SQL queries and input-size limits.
- Automated tests and security-focused GitHub workflows.

## Quick start

Install from a local clone:

    python -m pip install -e ".[dev]"

Add a note:

    pkb add "Project plan" --text "Build a small, reliable search tool" --tags projects ideas

Pipe longer content:

    cat meeting-notes.txt | pkb add "Meeting notes" --source "2026-11-29"

Search:

    pkb search "reliable search"

Show or delete:

    pkb show 1
    pkb delete 1

Export:

    pkb export backup.json

The database defaults to knowledge.db in the current directory. Select another location with the global --db option, which must appear before the subcommand.

## Design

SQLite stores canonical note records. An FTS5 virtual table and synchronization triggers keep the search index aligned with inserts, updates, and deletes. Tags are normalized and stored in relational tables. The application has no network code and does not send note contents anywhere.

## Current scope and honest limitations

This is a useful local knowledge store and retrieval foundation, not yet a semantic/vector search engine or a generative AI assistant. Search uses SQLite FTS5 syntax. The first version exports notes to JSON but does not yet import backups, ingest PDF/DOCX files, encrypt the database, or sync across devices. Do not store secrets in an unencrypted database.

## Development

    python -m pip install -e ".[dev]"
    ruff check .
    ruff format --check .
    pytest --cov=knowledge_base --cov-report=term-missing
    python -m build
    twine check dist/*

## Security

Report vulnerabilities privately through GitHub's security advisory feature where available. Do not open public issues containing private notes or sensitive data.
