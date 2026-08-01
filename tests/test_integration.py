import unittest

from fastapi.testclient import TestClient

from research_agent.api import create_app


class ApiIntegrationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.client = TestClient(create_app())

    def test_health_endpoint(self) -> None:
        response = self.client.get("/api/health")
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertIn(payload["status"], {"ok", "healthy", "online"})

    def test_research_endpoint_accepts_form_payload(self) -> None:
        response = self.client.post(
            "/api/research",
            json={
                "name": "Jane Smith",
                "email": "jane@example.com",
                "query": "What are the latest trends in AI research?",
            },
        )
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertIn("status", payload)
        self.assertIn(payload["status"], {"accepted", "completed", "processing"})
        self.assertIn("query", payload)

    def test_contact_endpoint_accepts_form_payload(self) -> None:
        response = self.client.post(
            "/api/contact",
            json={
                "name": "Jane Smith",
                "email": "jane@example.com",
                "query": "Looking for a demo.",
            },
        )
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["status"], "received")


if __name__ == "__main__":
    unittest.main()
