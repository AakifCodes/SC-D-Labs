"""FastAPI REST API integration tests using isolated temp SQLite database."""
from __future__ import annotations

import unittest

from fastapi.testclient import TestClient

from app.database.session import get_db
from app.main import create_app
from app.services.auth_service import provision_demo_accounts
from tests.test_base import IsolatedDBTestCase


class TestAPIEndpoints(IsolatedDBTestCase):
    def setUp(self) -> None:
        super().setUp()
        provision_demo_accounts(self.db)
        self.app = create_app()

        def override_get_db():
            yield self.db

        self.app.dependency_overrides[get_db] = override_get_db
        self.client = TestClient(self.app)
        login = self.client.post(
            "/api/auth/login",
            json={"email": "admin@smarttimetable.local", "password": "AdminDemo2026!"},
        )
        self.assertEqual(login.status_code, 200, login.text)
        self.client.headers["Authorization"] = f"Bearer {login.json()['access_token']}"

    def test_health_and_dashboard(self) -> None:
        r = self.client.get("/api/health")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["status"], "ok")

        d = self.client.get("/api/dashboard")
        self.assertEqual(d.status_code, 200)
        self.assertGreaterEqual(d.json()["totals"]["courses"], 5)
        self.assertGreaterEqual(d.json()["totals"]["instructors"], 3)
        self.assertGreaterEqual(d.json()["totals"]["classrooms"], 3)
        self.assertGreaterEqual(d.json()["totals"]["sections"], 2)

    def test_generate_approve_and_export_via_api(self) -> None:
        gen = self.client.post("/api/timetable/generate", json={"name": "API Run", "strategy": "balanced"})
        self.assertEqual(gen.status_code, 201)
        vid = gen.json()["id"]
        self.assertEqual(gen.json()["conflict_count"], 0)

        app_res = self.client.post(f"/api/timetable/versions/{vid}/approve")
        self.assertEqual(app_res.status_code, 200)
        self.assertTrue(app_res.json()["is_approved"])

        csv_res = self.client.get(f"/api/timetable/versions/{vid}/export/csv")
        self.assertEqual(csv_res.status_code, 200)
        self.assertIn("text/csv", csv_res.headers["content-type"])

        pdf_res = self.client.get(f"/api/timetable/versions/{vid}/export/pdf")
        self.assertEqual(pdf_res.status_code, 200)
        self.assertTrue(pdf_res.content.startswith(b"%PDF"))

    def test_crud_classroom_and_ai_status(self) -> None:
        create = self.client.post(
            "/api/classrooms",
            json={"room_number": "R-999", "building": "Test", "capacity": 40, "room_type": "Lecture Room"},
        )
        self.assertEqual(create.status_code, 201)
        rid = create.json()["id"]

        upd = self.client.put(f"/api/classrooms/{rid}", json={"capacity": 55})
        self.assertEqual(upd.status_code, 200)
        self.assertEqual(upd.json()["capacity"], 55)

        dele = self.client.delete(f"/api/classrooms/{rid}")
        self.assertEqual(dele.status_code, 204)

        ai = self.client.get("/api/ai/status")
        self.assertEqual(ai.status_code, 200)
        self.assertTrue(ai.json()["is_fallback"])


if __name__ == "__main__":
    unittest.main()
