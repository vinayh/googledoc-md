"""Tests for Google Docs API interactions."""

from unittest.mock import MagicMock

from googledoc_md.docs import get_document


class TestGetDocument:
    def test_calls_with_correct_params(self):
        service = MagicMock()
        expected = {"documentId": "doc123", "title": "My Doc", "tabs": []}
        service.documents().get().execute.return_value = expected

        result = get_document(service, "doc123")

        service.documents().get.assert_called_with(
            documentId="doc123", includeTabsContent=True
        )
        assert result == expected

    def test_returns_document_with_tabs(self):
        service = MagicMock()
        doc_with_tabs = {
            "documentId": "doc123",
            "title": "My Doc",
            "tabs": [
                {"tabProperties": {"tabId": "t.0", "title": "Tab 1"}},
                {"tabProperties": {"tabId": "t.1", "title": "Tab 2"}},
            ],
        }
        service.documents().get().execute.return_value = doc_with_tabs

        result = get_document(service, "doc123")

        assert len(result["tabs"]) == 2
        assert result["tabs"][0]["tabProperties"]["title"] == "Tab 1"
