# googledoc-md

Two-way sync between Google Docs and local Markdown files.

## How it works

- **Pull** exports a Google Doc as Markdown via the Drive API and saves it locally with YAML frontmatter tracking the doc link and sync state.
- **Push** uploads local Markdown back to the linked Google Doc. If the Drive API doesn't support direct Markdown import, it automatically converts to HTML first.
- **Change detection** compares the Drive API `version` field (with `modifiedTime` fallback) against stored metadata and local file mtime to detect conflicts before overwriting.

## Setup

1. Create a Google Cloud project and enable the **Google Docs API** and **Google Drive API**.
2. Create an **OAuth 2.0 Client ID** (Desktop application type) at [Google Cloud Console](https://console.cloud.google.com/apis/credentials).
3. Download the credentials JSON and save it as `credentials.json` in the project root.
4. Install dependencies:
   ```
   uv sync
   ```
5. On first run the tool opens a browser for OAuth consent. The refresh token is saved to `token.json` (git-ignored).

## Usage

### Pull a Google Doc to Markdown

```bash
# Using a full URL
googledoc-md pull "https://docs.google.com/document/d/1aBcDeFg.../edit"

# Using a bare document ID
googledoc-md pull 1aBcDeFg...

# Specify an output file
googledoc-md pull 1aBcDeFg... -o notes.md

# Overwrite even if local file has been modified
googledoc-md pull 1aBcDeFg... --force
```

If no `-o` is given, the filename is derived from the document title (e.g. "My Cool Document" becomes `my-cool-document.md`).

The resulting Markdown file includes YAML frontmatter that links it back to the Google Doc:

```yaml
---
google_doc_id: 1aBcDeFg...
google_doc_url: https://docs.google.com/document/d/1aBcDeFg.../edit
last_synced: '2026-02-24T19:30:00+00:00'
remote_version: '42'
remote_modified: '2026-02-24T18:00:00Z'
---
```

### Push Markdown back to Google Doc

```bash
# Push changes to the linked doc
googledoc-md push notes.md

# Override conflict or remote-change checks
googledoc-md push notes.md --force
```

The file must have `googledoc-md` frontmatter (created by `pull`). On success the frontmatter is updated with the new sync state.

### Conflict handling

| Scenario | Default behaviour | With `--force` |
|---|---|---|
| Local file changed, remote unchanged | Push succeeds | Push succeeds |
| Remote changed, local unchanged | Error — pull first | Push overwrites remote |
| Both changed (conflict) | Error | Push overwrites remote |
| Local file changed on pull | Error — won't overwrite | Pull overwrites local |

## Development

```bash
uv sync                  # install deps
uv run pytest -v         # run tests
uv run ruff check        # lint
uv run ruff format       # format
```
