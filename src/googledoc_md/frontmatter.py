"""YAML frontmatter read/write for Markdown files and Google Doc ID parsing."""

import re
from dataclasses import dataclass
from pathlib import Path

import yaml

# Matches Google Docs URLs like:
# https://docs.google.com/document/d/{ID}/edit
# https://docs.google.com/document/d/{ID}/edit#heading=h.abc
# https://docs.google.com/document/d/{ID}
_DOC_URL_PATTERN = re.compile(r"https://docs\.google\.com/document/d/([a-zA-Z0-9_-]+)")


@dataclass
class SyncMetadata:
    google_doc_id: str
    google_doc_url: str
    last_synced: str  # ISO 8601
    remote_version: str  # Drive API version field
    remote_modified: str  # ISO 8601


def parse_doc_id(url_or_id: str) -> str:
    """Extract a Google Doc ID from a full URL, or return as-is if already an ID."""
    match = _DOC_URL_PATTERN.search(url_or_id)
    if match:
        return match.group(1)
    # Assume it's a bare ID if it looks like one (alphanumeric, hyphens, underscores)
    if re.fullmatch(r"[a-zA-Z0-9_-]+", url_or_id):
        return url_or_id
    raise ValueError(f"Cannot parse Google Doc ID from: {url_or_id}")


def read_md_file(path: Path) -> tuple[SyncMetadata | None, str]:
    """Parse a Markdown file with optional YAML frontmatter.

    Returns (metadata, body) where metadata is None if no frontmatter is present.
    """
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        return None, text

    # Find the closing ---
    end = text.find("\n---\n", 4)
    if end == -1:
        return None, text

    yaml_str = text[4:end]
    body = text[end + 5:]  # skip past \n---\n

    try:
        data = yaml.safe_load(yaml_str)
    except yaml.YAMLError:
        return None, text

    if not isinstance(data, dict) or "google_doc_id" not in data:
        return None, text

    metadata = SyncMetadata(
        google_doc_id=data["google_doc_id"],
        google_doc_url=data.get("google_doc_url", ""),
        last_synced=data.get("last_synced", ""),
        remote_version=str(data.get("remote_version", "")),
        remote_modified=data.get("remote_modified", ""),
    )
    return metadata, body


def write_md_file(path: Path, metadata: SyncMetadata, body: str) -> None:
    """Write a Markdown file with YAML frontmatter."""
    data = {
        "google_doc_id": metadata.google_doc_id,
        "google_doc_url": metadata.google_doc_url,
        "last_synced": metadata.last_synced,
        "remote_version": metadata.remote_version,
        "remote_modified": metadata.remote_modified,
    }
    yaml_str = yaml.safe_dump(data, default_flow_style=False, sort_keys=False)
    content = f"---\n{yaml_str}---\n{body}"
    path.write_text(content, encoding="utf-8")
