# googledoc-md

Two-way sync between Google Docs (online) and local Markdown files.

## Project Setup

- **Language**: Python 3.14
- **Package manager**: uv
- **Project config**: pyproject.toml

## Commands

- `uv sync` - Install dependencies
- `uv run <script>` - Run a script in the project venv
- `uv add <package>` - Add a dependency
- `uv run pytest` - Run tests
- `uv run ruff check` - Lint
- `uv run ruff format` - Format

## Architecture

### Modules

- **`auth.py`** — OAuth via `InstalledAppFlow`. Loads/refreshes tokens, builds Drive and Docs API services.
- **`drive.py`** — Drive API v3: export doc as markdown, fetch metadata (id/name/modifiedTime/version), check markdown import support, upload content.
- **`docs.py`** — Docs API v1: fetch full document with tabs. Currently only used for inspection; tab management not yet wired into CLI.
- **`frontmatter.py`** — YAML frontmatter read/write for `.md` files. Parses Google Doc URLs/IDs. `SyncMetadata` dataclass stores doc ID, URL, last-synced timestamp, remote version, and remote modified time.
- **`sync.py`** — Change detection: `check_remote_changed` (version comparison with modifiedTime fallback), `check_local_changed` (file mtime vs last_synced), `detect_conflict` (both changed).
- **`cli.py`** — Click CLI with `pull` and `push` commands. Handles auth, conflict checks, markdown/HTML fallback, frontmatter updates.

### Pull (Google Doc → Markdown)

Uses Drive API `files.export` with `mimeType=text/markdown`. Writes a `.md` file with YAML frontmatter containing:
- The Google Doc URL/ID (for linking back)
- Last-synced timestamp and revision metadata

### Push (Markdown → Google Doc)

Uploads local Markdown to the Google Doc via Drive API `files.update`. Checks `about.importFormats` at runtime — if `text/markdown` is supported, uploads as-is; otherwise converts Markdown → HTML locally (using the `markdown` library) and uploads as `text/html`.

After a successful push, frontmatter is updated with the new sync state (version, modifiedTime, last_synced).

### Change Detection

- **Remote changes**: Compare `version` field from Drive API `files.get`; falls back to `modifiedTime` if version is empty
- **Local changes**: Compare local file mtime against `last_synced` timestamp (1-second buffer)
- **Conflict**: Both local and remote changed since last sync
- If no baseline data exists, assumes changed

### Auth

- User OAuth via `InstalledAppFlow` (browser-based consent, refresh token stored locally)
- Scopes: `documents`, `drive.file`
- Credentials file: `credentials.json` (not committed)
- Token file: `token.json` (not committed)

## Key Concepts

- Uses the Drive API for export/import (not the Docs API structured JSON)
- Markdown is the local source-of-truth format
- Frontmatter stores sync state — files without it can't be pushed
- `--force` bypasses conflict and remote-change checks

## Conventions

- Use `src/googledoc_md/` for package source code
- Use `tests/` for tests (pytest)
- Type hints on all function signatures
- Format with `ruff format`, lint with `ruff check`
