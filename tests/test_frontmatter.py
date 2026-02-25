"""Tests for frontmatter parsing, writing, and doc ID extraction."""

import pytest

from googledoc_md.frontmatter import SyncMetadata, parse_doc_id, read_md_file, write_md_file


class TestParseDocId:
    def test_full_url_with_edit(self):
        url = "https://docs.google.com/document/d/1aBcDeFgHiJkLmNoPqRsTuVwXyZ/edit"
        assert parse_doc_id(url) == "1aBcDeFgHiJkLmNoPqRsTuVwXyZ"

    def test_full_url_with_edit_and_fragment(self):
        url = "https://docs.google.com/document/d/1aBcDeFgHiJkLmNoPqRsTuVwXyZ/edit#heading=h.abc"
        assert parse_doc_id(url) == "1aBcDeFgHiJkLmNoPqRsTuVwXyZ"

    def test_full_url_without_edit(self):
        url = "https://docs.google.com/document/d/1aBcDeFgHiJkLmNoPqRsTuVwXyZ"
        assert parse_doc_id(url) == "1aBcDeFgHiJkLmNoPqRsTuVwXyZ"

    def test_bare_id(self):
        assert parse_doc_id("1aBcDeFgHiJkLmNoPqRsTuVwXyZ") == "1aBcDeFgHiJkLmNoPqRsTuVwXyZ"

    def test_id_with_hyphens_and_underscores(self):
        assert parse_doc_id("abc-def_123") == "abc-def_123"

    def test_invalid_input(self):
        with pytest.raises(ValueError, match="Cannot parse Google Doc ID"):
            parse_doc_id("not a url or id!")


class TestReadMdFile:
    def test_with_frontmatter(self, tmp_path):
        md = tmp_path / "test.md"
        md.write_text(
            "---\n"
            "google_doc_id: abc123\n"
            "google_doc_url: https://docs.google.com/document/d/abc123/edit\n"
            "last_synced: '2026-02-24T19:30:00Z'\n"
            "remote_version: '42'\n"
            "remote_modified: '2026-02-24T18:00:00Z'\n"
            "---\n"
            "# Hello\n\nWorld\n"
        )
        metadata, body = read_md_file(md)
        assert metadata is not None
        assert metadata.google_doc_id == "abc123"
        assert metadata.google_doc_url == "https://docs.google.com/document/d/abc123/edit"
        assert metadata.last_synced == "2026-02-24T19:30:00Z"
        assert metadata.remote_version == "42"
        assert metadata.remote_modified == "2026-02-24T18:00:00Z"
        assert body == "# Hello\n\nWorld\n"

    def test_without_frontmatter(self, tmp_path):
        md = tmp_path / "test.md"
        md.write_text("# Just a heading\n\nNo frontmatter here.\n")
        metadata, body = read_md_file(md)
        assert metadata is None
        assert body == "# Just a heading\n\nNo frontmatter here.\n"

    def test_malformed_yaml(self, tmp_path):
        md = tmp_path / "test.md"
        md.write_text("---\n: : : broken\n---\nBody\n")
        metadata, body = read_md_file(md)
        assert metadata is None

    def test_frontmatter_without_doc_id(self, tmp_path):
        md = tmp_path / "test.md"
        md.write_text("---\ntitle: Something\n---\nBody\n")
        metadata, body = read_md_file(md)
        assert metadata is None
        assert body == "---\ntitle: Something\n---\nBody\n"

    def test_no_closing_delimiter(self, tmp_path):
        md = tmp_path / "test.md"
        md.write_text("---\ngoogle_doc_id: abc\nNo closing delimiter\n")
        metadata, body = read_md_file(md)
        assert metadata is None

    def test_empty_body(self, tmp_path):
        md = tmp_path / "test.md"
        md.write_text(
            "---\n"
            "google_doc_id: abc123\n"
            "google_doc_url: ''\n"
            "last_synced: ''\n"
            "remote_version: ''\n"
            "remote_modified: ''\n"
            "---\n"
        )
        metadata, body = read_md_file(md)
        assert metadata is not None
        assert metadata.google_doc_id == "abc123"
        assert body == ""


class TestWriteMdFile:
    def test_write_and_read_roundtrip(self, tmp_path):
        md = tmp_path / "test.md"
        original_metadata = SyncMetadata(
            google_doc_id="abc123",
            google_doc_url="https://docs.google.com/document/d/abc123/edit",
            last_synced="2026-02-24T19:30:00Z",
            remote_version="42",
            remote_modified="2026-02-24T18:00:00Z",
        )
        original_body = "# Hello\n\nThis is some content.\n"

        write_md_file(md, original_metadata, original_body)
        metadata, body = read_md_file(md)

        assert metadata is not None
        assert metadata.google_doc_id == original_metadata.google_doc_id
        assert metadata.google_doc_url == original_metadata.google_doc_url
        assert metadata.last_synced == original_metadata.last_synced
        assert metadata.remote_version == original_metadata.remote_version
        assert metadata.remote_modified == original_metadata.remote_modified
        assert body == original_body

    def test_preserves_body_exactly(self, tmp_path):
        md = tmp_path / "test.md"
        metadata = SyncMetadata(
            google_doc_id="x",
            google_doc_url="",
            last_synced="",
            remote_version="",
            remote_modified="",
        )
        body = "Line 1\n\nLine 3\n\n\nExtra blank lines\n"
        write_md_file(md, metadata, body)
        _, read_body = read_md_file(md)
        assert read_body == body
