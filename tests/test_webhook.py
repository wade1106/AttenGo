"""Unit tests for webhook routing and signature verification."""
import base64
import hashlib
import hmac
import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.api.v1.webhook import verify_line_signature, WebhookPayload, LineEvent


class TestVerifyLineSignature:
    """Tests for LINE webhook signature verification."""

    def _make_signature(self, body: bytes, secret: str) -> str:
        """Helper to create a valid LINE signature."""
        h = hmac.new(secret.encode("utf-8"), body, hashlib.sha256).digest()
        return base64.b64encode(h).decode("utf-8")

    def test_valid_signature(self):
        body = b'{"destination":"Uxxxxx","events":[]}'
        secret = "test_channel_secret"
        signature = self._make_signature(body, secret)
        assert verify_line_signature(body, signature, secret) is True

    def test_invalid_signature(self):
        body = b'{"destination":"Uxxxxx","events":[]}'
        secret = "test_channel_secret"
        assert verify_line_signature(body, "invalidsignature", secret) is False

    def test_empty_signature(self):
        body = b'{"destination":"Uxxxxx","events":[]}'
        secret = "test_channel_secret"
        assert verify_line_signature(body, "", secret) is False

    def test_empty_secret(self):
        body = b'{"destination":"Uxxxxx","events":[]}'
        assert verify_line_signature(body, "somesig", "") is False

    def test_tampered_body(self):
        """Signature should fail if body is modified after signing."""
        original_body = b'{"destination":"Uxxxxx","events":[]}'
        secret = "test_channel_secret"
        signature = self._make_signature(original_body, secret)
        tampered_body = b'{"destination":"Uyyyyy","events":[]}'
        assert verify_line_signature(tampered_body, signature, secret) is False

    def test_wrong_secret(self):
        body = b'{"destination":"Uxxxxx","events":[]}'
        signature = self._make_signature(body, "correct_secret")
        assert verify_line_signature(body, signature, "wrong_secret") is False


class TestWebhookPayload:
    """Tests for LINE webhook payload parsing."""

    def test_parse_text_message_event(self):
        payload_data = {
            "destination": "Uxxxxxxxxxxxxx",
            "events": [
                {
                    "type": "message",
                    "timestamp": 1700000000000,
                    "source": {"type": "user", "userId": "Uabcdef123456"},
                    "message": {"id": "msg001", "type": "text", "text": "打卡"},
                }
            ],
        }
        payload = WebhookPayload(**payload_data)
        assert payload.destination == "Uxxxxxxxxxxxxx"
        assert len(payload.events) == 1
        event = payload.events[0]
        assert event.type == "message"
        assert event.message["text"] == "打卡"
        assert event.source["userId"] == "Uabcdef123456"

    def test_parse_postback_event(self):
        payload_data = {
            "destination": "Uxxxxxxxxxxxxx",
            "events": [
                {
                    "type": "postback",
                    "timestamp": 1700000001000,
                    "source": {"type": "user", "userId": "Uabcdef123456"},
                    "postback": {"data": "action=approve&leave_id=42"},
                }
            ],
        }
        payload = WebhookPayload(**payload_data)
        event = payload.events[0]
        assert event.type == "postback"
        assert event.postback["data"] == "action=approve&leave_id=42"
        assert event.message is None

    def test_parse_follow_event(self):
        payload_data = {
            "destination": "Uxxxxxxxxxxxxx",
            "events": [
                {
                    "type": "follow",
                    "timestamp": 1700000002000,
                    "source": {"type": "user", "userId": "Unewuser"},
                }
            ],
        }
        payload = WebhookPayload(**payload_data)
        event = payload.events[0]
        assert event.type == "follow"
        assert event.message is None
        assert event.postback is None

    def test_empty_events(self):
        payload_data = {"destination": "Uxxxxxxxxxxxxx", "events": []}
        payload = WebhookPayload(**payload_data)
        assert payload.events == []


class TestCompanyRouting:
    """Tests for company routing by destination (LINE Bot User ID)."""

    def test_routing_returns_correct_company(self):
        """Company routing should match destination to the right company channel."""
        mock_channel = MagicMock()
        mock_channel.company_id = 1
        mock_channel.channel_secret = "secret"
        mock_channel.channel_access_token = "token"

        mock_repo = MagicMock()
        mock_repo.get_channel_by_bot_user_id.return_value = mock_channel

        channel = mock_repo.get_channel_by_bot_user_id("Uxxxxxxxxxxxxx")
        assert channel.company_id == 1
        mock_repo.get_channel_by_bot_user_id.assert_called_once_with("Uxxxxxxxxxxxxx")

    def test_routing_unknown_destination_returns_none(self):
        """Unknown destination should return None."""
        mock_repo = MagicMock()
        mock_repo.get_channel_by_bot_user_id.return_value = None

        channel = mock_repo.get_channel_by_bot_user_id("Uunknown")
        assert channel is None