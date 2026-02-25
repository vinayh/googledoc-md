"""Change detection and conflict logic for two-way sync."""

from datetime import datetime, timezone
from pathlib import Path

from googledoc_md.frontmatter import SyncMetadata


def check_remote_changed(metadata: SyncMetadata, drive_metadata: dict) -> bool:
    """True if the remote doc has changed since last sync."""
    remote_version = str(drive_metadata.get("version", ""))
    remote_modified = drive_metadata.get("modifiedTime", "")

    if metadata.remote_version and remote_version:
        return remote_version != metadata.remote_version
    if metadata.remote_modified and remote_modified:
        return remote_modified != metadata.remote_modified
    # If we have no baseline, assume changed
    return True


def check_local_changed(path: Path, metadata: SyncMetadata) -> bool:
    """True if the local file has been modified since last sync."""
    if not metadata.last_synced:
        return True
    try:
        last_synced = datetime.fromisoformat(metadata.last_synced)
    except ValueError:
        return True
    file_mtime = datetime.fromtimestamp(path.stat().st_mtime, tz=timezone.utc)
    # Add a small buffer (1 second) to avoid false positives from write timing
    return file_mtime > last_synced


def detect_conflict(path: Path, metadata: SyncMetadata, drive_metadata: dict) -> bool:
    """True if both local and remote have changed since last sync."""
    return check_local_changed(path, metadata) and check_remote_changed(metadata, drive_metadata)
