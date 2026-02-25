"""CLI entry point for googledoc-md."""

import re
from datetime import datetime, timezone
from pathlib import Path

import click
import markdown as md_lib

from googledoc_md.auth import build_drive_service, get_credentials
from googledoc_md.drive import (
    check_markdown_import_support,
    export_as_markdown,
    get_doc_metadata,
    update_doc_content,
)
from googledoc_md.frontmatter import SyncMetadata, parse_doc_id, read_md_file, write_md_file
from googledoc_md.sync import check_local_changed, check_remote_changed, detect_conflict


def _slugify(name: str) -> str:
    """Convert a document title to a safe filename slug."""
    s = name.lower().strip()
    s = re.sub(r"[^\w\s-]", "", s)
    s = re.sub(r"[\s_]+", "-", s)
    s = re.sub(r"-+", "-", s)
    return s.strip("-")


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


@click.group()
def main():
    """Two-way sync between Google Docs and local Markdown files."""


@main.command()
@click.argument("doc_url_or_id")
@click.option("--output", "-o", type=click.Path(), default=None, help="Output file path.")
@click.option("--force", is_flag=True, help="Overwrite local file even if changed.")
def pull(doc_url_or_id: str, output: str | None, force: bool):
    """Pull a Google Doc to a local Markdown file."""
    doc_id = parse_doc_id(doc_url_or_id)

    creds = get_credentials()
    drive = build_drive_service(creds)

    meta = get_doc_metadata(drive, doc_id)
    doc_name = meta.get("name", doc_id)

    if output:
        out_path = Path(output)
    else:
        out_path = Path(f"{_slugify(doc_name)}.md")

    # Check for local changes if file already exists
    if out_path.exists():
        existing_metadata, _ = read_md_file(out_path)
        if existing_metadata and not force:
            if check_local_changed(out_path, existing_metadata):
                raise click.ClickException(
                    f"Local file '{out_path}' has been modified since last sync. "
                    "Use --force to overwrite."
                )

    content = export_as_markdown(drive, doc_id)

    sync_meta = SyncMetadata(
        google_doc_id=doc_id,
        google_doc_url=f"https://docs.google.com/document/d/{doc_id}/edit",
        last_synced=_now_iso(),
        remote_version=str(meta.get("version", "")),
        remote_modified=meta.get("modifiedTime", ""),
    )

    write_md_file(out_path, sync_meta, content)
    click.echo(f"Pulled '{doc_name}' -> {out_path}")


@main.command()
@click.argument("file", type=click.Path(exists=True))
@click.option("--force", is_flag=True, help="Push even if remote has changed.")
def push(file: str, force: bool):
    """Push a local Markdown file to its linked Google Doc."""
    path = Path(file)
    metadata, body = read_md_file(path)

    if not metadata:
        raise click.ClickException(
            f"File '{path}' has no googledoc-md frontmatter. Pull a doc first."
        )

    creds = get_credentials()
    drive = build_drive_service(creds)

    drive_meta = get_doc_metadata(drive, metadata.google_doc_id)

    if not force and detect_conflict(path, metadata, drive_meta):
        raise click.ClickException(
            "Conflict: both local file and remote doc have changed since last sync. "
            "Use --force to overwrite remote."
        )

    if not force and check_remote_changed(metadata, drive_meta):
        raise click.ClickException(
            "Remote doc has changed since last sync. Pull first, or use --force."
        )

    # Determine upload MIME type
    if check_markdown_import_support(drive):
        mime_type = "text/markdown"
        upload_content = body
    else:
        mime_type = "text/html"
        upload_content = md_lib.markdown(body, extensions=["tables", "fenced_code"])

    result = update_doc_content(drive, metadata.google_doc_id, upload_content, mime_type)

    # Update frontmatter with new sync state
    updated_metadata = SyncMetadata(
        google_doc_id=metadata.google_doc_id,
        google_doc_url=metadata.google_doc_url,
        last_synced=_now_iso(),
        remote_version=str(result.get("version", "")),
        remote_modified=result.get("modifiedTime", ""),
    )

    write_md_file(path, updated_metadata, body)
    click.echo(f"Pushed '{path}' -> {metadata.google_doc_url}")
