"""Tests for authentication module."""

import json

from app import auth
from app import config


class TestLoadTokens:
    def test_loads_tokens_from_config_file(self, tmp_path, monkeypatch):
        config_file = tmp_path / "config.json"
        config_file.write_text(json.dumps({
            "gallery_title": "Test",
            "tokens": {"test-token": {"name": "Tester"}}
        }))
        monkeypatch.setattr(config, "CONFIG_FILE", str(config_file))
        monkeypatch.setattr(config, "TOKENS_FILE", str(tmp_path / "nonexistent.json"))

        tokens = auth._load_tokens()
        assert "test-token" in tokens
        assert tokens["test-token"]["name"] == "Tester"

    def test_loads_tokens_from_tokens_file(self, tmp_path, monkeypatch):
        tokens_file = tmp_path / "tokens.json"
        tokens_file.write_text(json.dumps({
            "tokens": {"token-from-file": {"name": "File Token"}}
        }))
        monkeypatch.setattr(config, "CONFIG_FILE", str(tmp_path / "nonexistent.json"))
        monkeypatch.setattr(config, "TOKENS_FILE", str(tokens_file))

        tokens = auth._load_tokens()
        assert "token-from-file" in tokens

    def test_tokens_file_takes_precedence(self, tmp_path, monkeypatch):
        config_file = tmp_path / "config.json"
        config_file.write_text(json.dumps({
            "tokens": {"shared-key": {"name": "From Config"}}
        }))
        tokens_file = tmp_path / "tokens.json"
        tokens_file.write_text(json.dumps({
            "tokens": {"shared-key": {"name": "From Tokens"}}
        }))
        monkeypatch.setattr(config, "CONFIG_FILE", str(config_file))
        monkeypatch.setattr(config, "TOKENS_FILE", str(tokens_file))

        tokens = auth._load_tokens()
        assert tokens["shared-key"]["name"] == "From Tokens"


class TestValidateToken:
    def test_valid_token_returns_user_info(self):
        # Uses the actual loaded tokens from dev/tokens.json
        user = auth.validate_token("dev-token-12345")
        assert user is not None
        assert user["name"] == "Developer"

    def test_invalid_token_returns_none(self):
        user = auth.validate_token("invalid-token")
        assert user is None

    def test_empty_token_returns_none(self):
        user = auth.validate_token("")
        assert user is None

    def test_none_token_returns_none(self):
        user = auth.validate_token(None)
        assert user is None


class TestSignedCookies:
    def test_create_and_read_signed_cookie(self):
        token = "test-token-value"
        signed = auth.create_signed_cookie(token)

        # Should be different from original
        assert signed != token

        # Should be readable
        result = auth.read_signed_cookie(signed)
        assert result == token

    def test_invalid_cookie_returns_none(self):
        result = auth.read_signed_cookie("garbage-value")
        assert result is None

    def test_tampered_cookie_returns_none(self):
        signed = auth.create_signed_cookie("test-token")
        tampered = signed[:-5] + "xxxxx"
        result = auth.read_signed_cookie(tampered)
        assert result is None
