"""Tests for Drive API interactions."""

from unittest.mock import MagicMock

from googledoc_md.drive import (
    check_markdown_import_support,
    export_as_markdown,
    get_doc_metadata,
    update_doc_content,
)


class TestExportAsMarkdown:
    def test_returns_decoded_bytes(self):
        service = MagicMock()
        service.files().export().execute.return_value = b"# Hello\n\nWorld\n"
        result = export_as_markdown(service, "doc123")
        service.files().export.assert_called_with(fileId="doc123", mimeType="text/markdown")
        assert result == "# Hello\n\nWorld\n"

    def test_returns_string_directly(self):
        service = MagicMock()
        service.files().export().execute.return_value = "# Hello\n"
        result = export_as_markdown(service, "doc123")
        assert result == "# Hello\n"


class TestGetDocMetadata:
    def test_calls_with_correct_fields(self):
        service = MagicMock()
        expected = {"id": "doc123", "name": "My Doc", "modifiedTime": "2026-01-01T00:00:00Z", "version": "5"}
        service.files().get().execute.return_value = expected
        result = get_doc_metadata(service, "doc123")
        service.files().get.assert_called_with(
            fileId="doc123", fields="id,name,modifiedTime,version"
        )
        assert result == expected


class TestCheckMarkdownImportSupport:
    def test_returns_true_when_supported(self):
        service = MagicMock()
        service.about().get().execute.return_value = {
            "importFormats": {
                "text/markdown": ["application/vnd.google-apps.document"],
                "text/html": ["application/vnd.google-apps.document"],
            }
        }
        assert check_markdown_import_support(service) is True

    def test_returns_false_when_not_supported(self):
        service = MagicMock()
        service.about().get().execute.return_value = {
            "importFormats": {
                "text/html": ["application/vnd.google-apps.document"],
            }
        }
        assert check_markdown_import_support(service) is False

    def test_returns_false_when_empty(self):
        service = MagicMock()
        service.about().get().execute.return_value = {"importFormats": {}}
        assert check_markdown_import_support(service) is False


class TestUpdateDocContent:
    def test_calls_update_with_media(self):
        service = MagicMock()
        service.files().update().execute.return_value = {
            "id": "doc123",
            "modifiedTime": "2026-01-01T00:00:00Z",
            "version": "6",
        }
        result = update_doc_content(service, "doc123", "# Updated", "text/markdown")
        assert result["version"] == "6"
        # Verify update was called (media_body is a MediaInMemoryUpload, check fileId and fields)
        call_kwargs = service.files().update.call_args
        assert call_kwargs.kwargs["fileId"] == "doc123"
        assert call_kwargs.kwargs["fields"] == "id,modifiedTime,version"
