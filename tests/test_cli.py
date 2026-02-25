"""Tests for CLI commands using Click's CliRunner."""

from unittest.mock import MagicMock, patch

from click.testing import CliRunner

from googledoc_md.cli import _slugify, main
from googledoc_md.frontmatter import SyncMetadata, read_md_file, write_md_file


class TestSlugify:
    def test_simple_title(self):
        assert _slugify("My Document") == "my-document"

    def test_special_characters(self):
        assert _slugify("Hello, World! (2026)") == "hello-world-2026"

    def test_multiple_spaces_and_underscores(self):
        assert _slugify("some__weird   title") == "some-weird-title"

    def test_leading_trailing_hyphens(self):
        assert _slugify("--trimmed--") == "trimmed"

    def test_empty_string(self):
        assert _slugify("") == ""

    def test_unicode_characters(self):
        assert _slugify("café résumé") == "café-résumé"

    def test_already_slug(self):
        assert _slugify("already-a-slug") == "already-a-slug"


@patch("googledoc_md.cli.get_credentials")
@patch("googledoc_md.cli.build_drive_service")
@patch("googledoc_md.cli.get_doc_metadata")
@patch("googledoc_md.cli.export_as_markdown")
class TestPull:
    def test_pull_creates_file(self, mock_export, mock_meta, mock_build, mock_creds, tmp_path):
        mock_meta.return_value = {
            "id": "abc123",
            "name": "My Test Doc",
            "modifiedTime": "2026-02-24T18:00:00Z",
            "version": "10",
        }
        mock_export.return_value = "# Hello\n\nWorld\n"

        runner = CliRunner()
        out_file = tmp_path / "output.md"
        result = runner.invoke(main, ["pull", "abc123", "-o", str(out_file)])

        assert result.exit_code == 0, result.output
        assert out_file.exists()
        assert "# Hello" in out_file.read_text()
        assert "google_doc_id: abc123" in out_file.read_text()
        assert "My Test Doc" in result.output

    def test_pull_derives_filename_from_title(
        self, mock_export, mock_meta, mock_build, mock_creds, tmp_path, monkeypatch
    ):
        monkeypatch.chdir(tmp_path)
        mock_meta.return_value = {
            "id": "abc123",
            "name": "My Cool Document!",
            "modifiedTime": "2026-02-24T18:00:00Z",
            "version": "10",
        }
        mock_export.return_value = "content"

        runner = CliRunner()
        result = runner.invoke(main, ["pull", "abc123"])

        assert result.exit_code == 0, result.output
        expected = tmp_path / "my-cool-document.md"
        assert expected.exists()

    def test_pull_refuses_overwrite_without_force(
        self, mock_export, mock_meta, mock_build, mock_creds, tmp_path
    ):
        out_file = tmp_path / "output.md"
        # Write a file with frontmatter and an old last_synced
        meta = SyncMetadata(
            google_doc_id="abc123",
            google_doc_url="",
            last_synced="2020-01-01T00:00:00+00:00",
            remote_version="5",
            remote_modified="",
        )
        write_md_file(out_file, meta, "old content")

        mock_meta.return_value = {
            "id": "abc123",
            "name": "Doc",
            "modifiedTime": "2026-02-24T18:00:00Z",
            "version": "10",
        }

        runner = CliRunner()
        result = runner.invoke(main, ["pull", "abc123", "-o", str(out_file)])
        assert result.exit_code != 0
        assert "modified since last sync" in result.output

    def test_pull_force_overwrites(
        self, mock_export, mock_meta, mock_build, mock_creds, tmp_path
    ):
        out_file = tmp_path / "output.md"
        meta = SyncMetadata(
            google_doc_id="abc123",
            google_doc_url="",
            last_synced="2020-01-01T00:00:00+00:00",
            remote_version="5",
            remote_modified="",
        )
        write_md_file(out_file, meta, "old content")

        mock_meta.return_value = {
            "id": "abc123",
            "name": "Doc",
            "modifiedTime": "2026-02-24T18:00:00Z",
            "version": "10",
        }
        mock_export.return_value = "new content"

        runner = CliRunner()
        result = runner.invoke(main, ["pull", "abc123", "-o", str(out_file), "--force"])
        assert result.exit_code == 0, result.output
        assert "new content" in out_file.read_text()

    def test_pull_with_full_url(
        self, mock_export, mock_meta, mock_build, mock_creds, tmp_path
    ):
        mock_meta.return_value = {
            "id": "1aBcDeFgHiJkLmNoPqRsTuVwXyZ",
            "name": "URL Doc",
            "modifiedTime": "2026-02-24T18:00:00Z",
            "version": "3",
        }
        mock_export.return_value = "# From URL\n"

        runner = CliRunner()
        out_file = tmp_path / "url-doc.md"
        url = "https://docs.google.com/document/d/1aBcDeFgHiJkLmNoPqRsTuVwXyZ/edit"
        result = runner.invoke(main, ["pull", url, "-o", str(out_file)])

        assert result.exit_code == 0, result.output
        assert out_file.exists()
        content = out_file.read_text()
        assert "google_doc_id: 1aBcDeFgHiJkLmNoPqRsTuVwXyZ" in content
        assert "# From URL" in content

    def test_pull_writes_correct_frontmatter(
        self, mock_export, mock_meta, mock_build, mock_creds, tmp_path
    ):
        mock_meta.return_value = {
            "id": "doc456",
            "name": "Meta Test",
            "modifiedTime": "2026-02-24T18:00:00Z",
            "version": "7",
        }
        mock_export.return_value = "body content"

        runner = CliRunner()
        out_file = tmp_path / "meta.md"
        result = runner.invoke(main, ["pull", "doc456", "-o", str(out_file)])

        assert result.exit_code == 0, result.output
        metadata, body = read_md_file(out_file)
        assert metadata is not None
        assert metadata.google_doc_id == "doc456"
        assert metadata.google_doc_url == "https://docs.google.com/document/d/doc456/edit"
        assert metadata.remote_version == "7"
        assert metadata.remote_modified == "2026-02-24T18:00:00Z"
        assert metadata.last_synced  # should be non-empty
        assert body == "body content"

    def test_pull_new_file_no_overwrite_check(
        self, mock_export, mock_meta, mock_build, mock_creds, tmp_path
    ):
        """Pulling to a path that doesn't exist should succeed without --force."""
        mock_meta.return_value = {
            "id": "newdoc",
            "name": "New",
            "modifiedTime": "2026-02-24T18:00:00Z",
            "version": "1",
        }
        mock_export.return_value = "new doc"

        runner = CliRunner()
        out_file = tmp_path / "brand-new.md"
        result = runner.invoke(main, ["pull", "newdoc", "-o", str(out_file)])
        assert result.exit_code == 0, result.output
        assert out_file.exists()


@patch("googledoc_md.cli.get_credentials")
@patch("googledoc_md.cli.build_drive_service")
@patch("googledoc_md.cli.get_doc_metadata")
@patch("googledoc_md.cli.check_markdown_import_support")
@patch("googledoc_md.cli.update_doc_content")
class TestPush:
    def _write_linked_file(self, path, body="# Content\n", last_synced="2099-01-01T00:00:00+00:00"):
        meta = SyncMetadata(
            google_doc_id="doc123",
            google_doc_url="https://docs.google.com/document/d/doc123/edit",
            last_synced=last_synced,
            remote_version="10",
            remote_modified="2026-02-24T18:00:00Z",
        )
        write_md_file(path, meta, body)

    def test_push_with_markdown_support(
        self, mock_update, mock_import_check, mock_meta, mock_build, mock_creds, tmp_path
    ):
        md = tmp_path / "test.md"
        self._write_linked_file(md)

        mock_meta.return_value = {
            "version": "10",
            "modifiedTime": "2026-02-24T18:00:00Z",
        }
        mock_import_check.return_value = True
        mock_update.return_value = {
            "id": "doc123",
            "version": "11",
            "modifiedTime": "2026-02-24T20:00:00Z",
        }

        runner = CliRunner()
        result = runner.invoke(main, ["push", str(md)])

        assert result.exit_code == 0, result.output
        mock_update.assert_called_once()
        call_args = mock_update.call_args
        assert call_args.args[2] == "# Content\n"  # content
        assert call_args.args[3] == "text/markdown"  # mime_type

    def test_push_falls_back_to_html(
        self, mock_update, mock_import_check, mock_meta, mock_build, mock_creds, tmp_path
    ):
        md = tmp_path / "test.md"
        self._write_linked_file(md)

        mock_meta.return_value = {
            "version": "10",
            "modifiedTime": "2026-02-24T18:00:00Z",
        }
        mock_import_check.return_value = False
        mock_update.return_value = {
            "id": "doc123",
            "version": "11",
            "modifiedTime": "2026-02-24T20:00:00Z",
        }

        runner = CliRunner()
        result = runner.invoke(main, ["push", str(md)])

        assert result.exit_code == 0, result.output
        call_args = mock_update.call_args
        assert call_args.args[3] == "text/html"

    def test_push_refuses_on_conflict(
        self, mock_update, mock_import_check, mock_meta, mock_build, mock_creds, tmp_path
    ):
        md = tmp_path / "test.md"
        # File with old last_synced so it appears locally modified
        self._write_linked_file(md, last_synced="2020-01-01T00:00:00+00:00")

        mock_meta.return_value = {
            "version": "999",  # different from stored "10"
            "modifiedTime": "2026-12-01T00:00:00Z",
        }

        runner = CliRunner()
        result = runner.invoke(main, ["push", str(md)])
        assert result.exit_code != 0
        assert "Conflict" in result.output

    def test_push_refuses_when_remote_changed(
        self, mock_update, mock_import_check, mock_meta, mock_build, mock_creds, tmp_path
    ):
        md = tmp_path / "test.md"
        # last_synced in the future so local is NOT changed, but remote IS changed
        self._write_linked_file(md, last_synced="2099-01-01T00:00:00+00:00")

        mock_meta.return_value = {
            "version": "999",
            "modifiedTime": "2026-12-01T00:00:00Z",
        }

        runner = CliRunner()
        result = runner.invoke(main, ["push", str(md)])
        assert result.exit_code != 0
        assert "Remote doc has changed" in result.output

    def test_push_no_frontmatter(
        self, mock_update, mock_import_check, mock_meta, mock_build, mock_creds, tmp_path
    ):
        md = tmp_path / "test.md"
        md.write_text("# No frontmatter\n")

        runner = CliRunner()
        result = runner.invoke(main, ["push", str(md)])
        assert result.exit_code != 0
        assert "no googledoc-md frontmatter" in result.output

    def test_push_force_overrides_conflict(
        self, mock_update, mock_import_check, mock_meta, mock_build, mock_creds, tmp_path
    ):
        md = tmp_path / "test.md"
        self._write_linked_file(md, last_synced="2020-01-01T00:00:00+00:00")

        mock_meta.return_value = {
            "version": "999",
            "modifiedTime": "2026-12-01T00:00:00Z",
        }
        mock_import_check.return_value = True
        mock_update.return_value = {
            "id": "doc123",
            "version": "1000",
            "modifiedTime": "2026-12-01T01:00:00Z",
        }

        runner = CliRunner()
        result = runner.invoke(main, ["push", str(md), "--force"])
        assert result.exit_code == 0, result.output

    def test_push_force_overrides_remote_change(
        self, mock_update, mock_import_check, mock_meta, mock_build, mock_creds, tmp_path
    ):
        md = tmp_path / "test.md"
        # last_synced in the future so local is NOT changed, but remote IS changed
        self._write_linked_file(md, last_synced="2099-01-01T00:00:00+00:00")

        mock_meta.return_value = {
            "version": "999",
            "modifiedTime": "2026-12-01T00:00:00Z",
        }
        mock_import_check.return_value = True
        mock_update.return_value = {
            "id": "doc123",
            "version": "1000",
            "modifiedTime": "2026-12-01T01:00:00Z",
        }

        runner = CliRunner()
        result = runner.invoke(main, ["push", str(md), "--force"])
        assert result.exit_code == 0, result.output

    def test_push_updates_frontmatter_after_success(
        self, mock_update, mock_import_check, mock_meta, mock_build, mock_creds, tmp_path
    ):
        md = tmp_path / "test.md"
        self._write_linked_file(md)

        mock_meta.return_value = {
            "version": "10",
            "modifiedTime": "2026-02-24T18:00:00Z",
        }
        mock_import_check.return_value = True
        mock_update.return_value = {
            "id": "doc123",
            "version": "11",
            "modifiedTime": "2026-02-24T20:00:00Z",
        }

        runner = CliRunner()
        result = runner.invoke(main, ["push", str(md)])
        assert result.exit_code == 0, result.output

        # Verify frontmatter was updated with new sync state
        metadata, body = read_md_file(md)
        assert metadata is not None
        assert metadata.remote_version == "11"
        assert metadata.remote_modified == "2026-02-24T20:00:00Z"
        assert metadata.google_doc_id == "doc123"
        assert metadata.last_synced  # should be updated

    def test_push_html_fallback_produces_html(
        self, mock_update, mock_import_check, mock_meta, mock_build, mock_creds, tmp_path
    ):
        """When markdown import is unsupported, push should convert to HTML."""
        md = tmp_path / "test.md"
        self._write_linked_file(md, body="**bold** and *italic*\n")

        mock_meta.return_value = {
            "version": "10",
            "modifiedTime": "2026-02-24T18:00:00Z",
        }
        mock_import_check.return_value = False
        mock_update.return_value = {
            "id": "doc123",
            "version": "11",
            "modifiedTime": "2026-02-24T20:00:00Z",
        }

        runner = CliRunner()
        result = runner.invoke(main, ["push", str(md)])
        assert result.exit_code == 0, result.output

        call_args = mock_update.call_args
        html_content = call_args.args[2]
        assert "<strong>bold</strong>" in html_content
        assert "<em>italic</em>" in html_content
        assert call_args.args[3] == "text/html"
