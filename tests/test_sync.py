"""Tests for change detection and conflict logic."""

import time

from googledoc_md.frontmatter import SyncMetadata, write_md_file
from googledoc_md.sync import check_local_changed, check_remote_changed, detect_conflict


def _make_metadata(**overrides) -> SyncMetadata:
    defaults = {
        "google_doc_id": "doc123",
        "google_doc_url": "https://docs.google.com/document/d/doc123/edit",
        "last_synced": "2026-02-24T19:00:00+00:00",
        "remote_version": "10",
        "remote_modified": "2026-02-24T18:00:00Z",
    }
    defaults.update(overrides)
    return SyncMetadata(**defaults)


class TestCheckRemoteChanged:
    def test_no_change(self):
        metadata = _make_metadata()
        drive_meta = {"version": "10", "modifiedTime": "2026-02-24T18:00:00Z"}
        assert check_remote_changed(metadata, drive_meta) is False

    def test_version_changed(self):
        metadata = _make_metadata()
        drive_meta = {"version": "11", "modifiedTime": "2026-02-24T19:00:00Z"}
        assert check_remote_changed(metadata, drive_meta) is True

    def test_falls_back_to_modified_time(self):
        metadata = _make_metadata(remote_version="")
        drive_meta = {"version": "", "modifiedTime": "2026-02-24T20:00:00Z"}
        assert check_remote_changed(metadata, drive_meta) is True

    def test_no_baseline_assumes_changed(self):
        metadata = _make_metadata(remote_version="", remote_modified="")
        drive_meta = {"version": "5", "modifiedTime": "2026-02-24T18:00:00Z"}
        assert check_remote_changed(metadata, drive_meta) is True


class TestCheckRemoteChangedEdgeCases:
    def test_modified_time_match_means_no_change(self):
        metadata = _make_metadata(remote_version="")
        drive_meta = {"version": "", "modifiedTime": "2026-02-24T18:00:00Z"}
        assert check_remote_changed(metadata, drive_meta) is False

    def test_both_version_and_time_empty_assumes_changed(self):
        metadata = _make_metadata(remote_version="", remote_modified="")
        drive_meta = {"version": "", "modifiedTime": ""}
        assert check_remote_changed(metadata, drive_meta) is True

    def test_missing_keys_in_drive_meta(self):
        metadata = _make_metadata(remote_version="", remote_modified="")
        drive_meta = {}
        assert check_remote_changed(metadata, drive_meta) is True


class TestCheckLocalChanged:
    def test_file_modified_after_sync(self, tmp_path):
        metadata = _make_metadata(last_synced="2020-01-01T00:00:00+00:00")
        md = tmp_path / "test.md"
        write_md_file(md, metadata, "content")
        assert check_local_changed(md, metadata) is True

    def test_file_not_modified_since_sync(self, tmp_path):
        md = tmp_path / "test.md"
        metadata = _make_metadata()
        write_md_file(md, metadata, "content")
        # Set last_synced to the future so file mtime is before it
        future_metadata = _make_metadata(last_synced="2099-01-01T00:00:00+00:00")
        assert check_local_changed(md, future_metadata) is False

    def test_no_last_synced_assumes_changed(self, tmp_path):
        md = tmp_path / "test.md"
        metadata = _make_metadata(last_synced="")
        write_md_file(md, metadata, "content")
        assert check_local_changed(md, metadata) is True

    def test_invalid_last_synced_assumes_changed(self, tmp_path):
        md = tmp_path / "test.md"
        metadata = _make_metadata(last_synced="not-a-date")
        write_md_file(md, metadata, "content")
        assert check_local_changed(md, metadata) is True


class TestDetectConflict:
    def test_conflict_when_both_changed(self, tmp_path):
        md = tmp_path / "test.md"
        metadata = _make_metadata(last_synced="2020-01-01T00:00:00+00:00")
        write_md_file(md, metadata, "content")
        drive_meta = {"version": "999", "modifiedTime": "2026-12-01T00:00:00Z"}
        assert detect_conflict(md, metadata, drive_meta) is True

    def test_no_conflict_when_only_remote_changed(self, tmp_path):
        md = tmp_path / "test.md"
        metadata = _make_metadata(last_synced="2099-01-01T00:00:00+00:00")
        write_md_file(md, metadata, "content")
        drive_meta = {"version": "999", "modifiedTime": "2026-12-01T00:00:00Z"}
        assert detect_conflict(md, metadata, drive_meta) is False

    def test_no_conflict_when_only_local_changed(self, tmp_path):
        md = tmp_path / "test.md"
        metadata = _make_metadata(last_synced="2020-01-01T00:00:00+00:00")
        write_md_file(md, metadata, "content")
        drive_meta = {"version": "10", "modifiedTime": "2026-02-24T18:00:00Z"}
        assert detect_conflict(md, metadata, drive_meta) is False

    def test_no_conflict_when_neither_changed(self, tmp_path):
        md = tmp_path / "test.md"
        metadata = _make_metadata(last_synced="2099-01-01T00:00:00+00:00")
        write_md_file(md, metadata, "content")
        drive_meta = {"version": "10", "modifiedTime": "2026-02-24T18:00:00Z"}
        assert detect_conflict(md, metadata, drive_meta) is False
