import unittest
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient

from app.config import Settings, get_settings
from app.main import create_app


def _make_test_client(settings: Settings | None = None) -> TestClient:
    app = create_app()
    if settings is not None:
        app.dependency_overrides[get_settings] = lambda: settings
    return TestClient(app)


class TestContactAPI(unittest.TestCase):
    def test_health_endpoint_and_security_headers(self):
        client = _make_test_client()
        response = client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "UP"})
        self.assertEqual(response.headers.get("X-Content-Type-Options"), "nosniff")
        self.assertEqual(response.headers.get("X-Frame-Options"), "DENY")
        self.assertEqual(
            response.headers.get("Referrer-Policy"),
            "strict-origin-when-cross-origin",
        )
        self.assertEqual(response.headers.get("Cache-Control"), "no-store")

    def test_root_endpoint(self):
        client = _make_test_client()
        response = client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["runtime"], "python-fastapi")

    def test_contact_validation_rejects_invalid_email(self):
        client = _make_test_client()
        response = client.post(
            "/api/contact",
            json={"name": "Kani", "email": "not-an-email", "message": "Hello!"},
        )
        self.assertEqual(response.status_code, 422)

    def test_contact_validation_rejects_header_injection(self):
        client = _make_test_client()
        response = client.post(
            "/api/contact",
            json={
                "name": "Kani\r\nBcc: evil@example.com",
                "email": "kani@example.com",
                "message": "Hello!",
            },
        )
        self.assertEqual(response.status_code, 422)

    def test_contact_validation_rejects_blank_message(self):
        client = _make_test_client()
        response = client.post(
            "/api/contact",
            json={"name": "Kani", "email": "kani@example.com", "message": "   "},
        )
        self.assertEqual(response.status_code, 422)

    def test_contact_rejects_oversized_payload(self):
        client = _make_test_client()
        response = client.post(
            "/api/contact",
            content="a" * 20000,
            headers={"Content-Type": "application/json"},
        )
        self.assertEqual(response.status_code, 413)

    @patch("app.main.send_contact_email", new_callable=AsyncMock)
    def test_honeypot_silently_skips_email(self, mock_send):
        cfg = Settings(
            smtp_user="user@gmail.com",
            smtp_password="app_password",
            email_to="to@example.com",
        )
        client = _make_test_client(cfg)
        response = client.post(
            "/api/contact",
            json={
                "name": "Bot",
                "email": "bot@example.com",
                "message": "Buy spam!",
                "website": "https://spam.example",
            },
        )
        self.assertEqual(response.status_code, 200)
        mock_send.assert_not_awaited()

    @patch("app.main.send_contact_email", new_callable=AsyncMock)
    def test_rate_limit_blocks_after_threshold(self, mock_send):
        mock_send.return_value = {"status": "sent"}
        cfg = Settings(
            smtp_user="user@gmail.com",
            smtp_password="app_password",
            email_to="to@example.com",
        )
        client = _make_test_client(cfg)
        payload = {"name": "Alice", "email": "alice@example.com", "message": "Hi"}
        for _ in range(5):
            r = client.post("/api/contact", json=payload)
            self.assertEqual(r.status_code, 200)
        blocked = client.post("/api/contact", json=payload)
        self.assertEqual(blocked.status_code, 429)
        self.assertIn("Retry-After", blocked.headers)

    def test_contact_returns_503_when_email_unconfigured(self):
        client = _make_test_client(
            Settings(smtp_user="", smtp_password="", email_to="", email_from="")
        )
        response = client.post(
            "/api/contact",
            json={"name": "Alice", "email": "alice@example.com", "message": "Hi"},
        )
        self.assertEqual(response.status_code, 503)

    @patch("app.main.send_contact_email", new_callable=AsyncMock)
    def test_contact_success_sends_email(self, mock_send):
        mock_send.return_value = {"status": "sent"}
        cfg = Settings(
            smtp_user="user@gmail.com",
            smtp_password="app_password",
            email_to="to@example.com",
        )
        client = _make_test_client(cfg)
        response = client.post(
            "/api/contact",
            json={
                "name": " Alice ",
                "email": "alice@example.com",
                "message": "Hello world!",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(), {"status": "ok", "message": "Message Sent!"}
        )
        mock_send.assert_awaited_once_with(
            cfg, "Alice", "alice@example.com", "Hello world!"
        )


if __name__ == "__main__":
    unittest.main()
