"""Tests for OAuth authentication module."""

import json

import pytest

from googledoc_md.auth import get_credentials, SCOPES


class TestGetCredentials:
    def test_loads_existing_valid_token(self, tmp_path, mocker):
        token_path = tmp_path / "token.json"
        creds_path = tmp_path / "credentials.json"

        mock_creds = mocker.MagicMock()
        mock_creds.valid = True
        mock_creds.expired = False

        mocker.patch(
            "googledoc_md.auth.Credentials.from_authorized_user_file",
            return_value=mock_creds,
        )
        token_path.write_text("{}")

        result = get_credentials(credentials_path=creds_path, token_path=token_path)
        assert result is mock_creds

    def test_refreshes_expired_token(self, tmp_path, mocker):
        token_path = tmp_path / "token.json"
        creds_path = tmp_path / "credentials.json"

        mock_creds = mocker.MagicMock()
        mock_creds.valid = False
        mock_creds.expired = True
        mock_creds.refresh_token = "refresh_token_value"
        mock_creds.to_json.return_value = '{"token": "refreshed"}'

        mocker.patch(
            "googledoc_md.auth.Credentials.from_authorized_user_file",
            return_value=mock_creds,
        )
        mocker.patch("googledoc_md.auth.Request")
        token_path.write_text("{}")

        result = get_credentials(credentials_path=creds_path, token_path=token_path)
        mock_creds.refresh.assert_called_once()
        assert result is mock_creds
        assert json.loads(token_path.read_text()) == {"token": "refreshed"}

    def test_runs_flow_when_no_token(self, tmp_path, mocker):
        token_path = tmp_path / "token.json"
        creds_path = tmp_path / "credentials.json"
        creds_path.write_text('{"installed": {}}')

        mock_creds = mocker.MagicMock()
        mock_creds.to_json.return_value = '{"token": "new"}'

        mock_flow = mocker.MagicMock()
        mock_flow.run_local_server.return_value = mock_creds
        mocker.patch(
            "googledoc_md.auth.InstalledAppFlow.from_client_secrets_file",
            return_value=mock_flow,
        )

        result = get_credentials(credentials_path=creds_path, token_path=token_path)
        assert result is mock_creds
        mock_flow.run_local_server.assert_called_once_with(port=0)
        assert token_path.exists()

    def test_raises_when_no_credentials_file(self, tmp_path):
        token_path = tmp_path / "token.json"
        creds_path = tmp_path / "credentials.json"

        with pytest.raises(FileNotFoundError, match="OAuth credentials file not found"):
            get_credentials(credentials_path=creds_path, token_path=token_path)
