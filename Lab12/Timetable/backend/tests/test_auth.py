"""Sign-up, sign-in, session revocation, and server-enforced RBAC tests."""
from __future__ import annotations

from fastapi.testclient import TestClient

from app.database.session import get_db
from app.main import create_app
from app.models.user import User
from app.services.auth_service import provision_demo_accounts
from tests.test_base import IsolatedDBTestCase


class TestAuthentication(IsolatedDBTestCase):
    def setUp(self) -> None:
        super().setUp()
        provision_demo_accounts(self.db)
        self.app = create_app()

        def override_get_db():
            yield self.db

        self.app.dependency_overrides[get_db] = override_get_db
        self.client = TestClient(self.app)
        self.admin = self._sign_in("admin@smarttimetable.local", "AdminDemo2026!")
        self.viewer = self._sign_in("viewer@smarttimetable.local", "StudentViewer2026!")

    def _sign_in(self, email: str, password: str) -> dict:
        response = self.client.post("/api/auth/login", json={"email": email, "password": password})
        self.assertEqual(response.status_code, 200, response.text)
        return response.json()

    def test_api_requires_login_and_viewer_cannot_change_academic_data(self) -> None:
        self.assertEqual(self.client.get("/api/courses").status_code, 401)

        viewer_headers = {"Authorization": f"Bearer {self.viewer['access_token']}"}
        self.assertEqual(self.client.get("/api/dashboard", headers=viewer_headers).status_code, 200)
        self.assertEqual(self.client.get("/api/time-slots", headers=viewer_headers).status_code, 200)
        self.assertEqual(self.client.get("/api/timetable/versions", headers=viewer_headers).status_code, 200)
        self.assertEqual(self.client.get("/api/courses", headers=viewer_headers).status_code, 403)
        self.assertEqual(self.client.get("/api/settings", headers=viewer_headers).status_code, 403)
        response = self.client.post(
            "/api/classrooms",
            headers=viewer_headers,
            json={"room_number": "R-999", "building": "Test", "capacity": 40, "room_type": "Lecture Room"},
        )
        self.assertEqual(response.status_code, 403)

        admin_headers = {"Authorization": f"Bearer {self.admin['access_token']}"}
        response = self.client.post(
            "/api/classrooms",
            headers=admin_headers,
            json={"room_number": "R-999", "building": "Test", "capacity": 40, "room_type": "Lecture Room"},
        )
        self.assertEqual(response.status_code, 201)

    def test_signup_always_creates_viewer_and_duplicate_email_is_rejected(self) -> None:
        payload = {
            "name": "New Teacher",
            "email": " New.Teacher@example.com ",
            "password": "SecureViewerPass123!",
            "role": "admin",
        }
        response = self.client.post("/api/auth/signup", json=payload)
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["user"]["email"], "new.teacher@example.com")
        self.assertEqual(response.json()["user"]["role"], "viewer")

        duplicate = self.client.post(
            "/api/auth/signup",
            json={**payload, "email": "NEW.TEACHER@example.com"},
        )
        self.assertEqual(duplicate.status_code, 409)

    def test_invalid_password_and_logout_revoke_the_session(self) -> None:
        invalid = self.client.post(
            "/api/auth/login",
            json={"email": "admin@smarttimetable.local", "password": "wrong-password"},
        )
        self.assertEqual(invalid.status_code, 401)

        headers = {"Authorization": f"Bearer {self.admin['access_token']}"}
        self.assertEqual(self.client.get("/api/auth/me", headers=headers).status_code, 200)
        logout = self.client.post("/api/auth/logout", headers=headers)
        self.assertEqual(logout.status_code, 204)
        self.assertEqual(self.client.get("/api/auth/me", headers=headers).status_code, 401)

    def test_passwords_are_hashed_and_demo_users_are_provisioned_once(self) -> None:
        admin = self.db.query(User).filter_by(email="admin@smarttimetable.local").one()
        viewer = self.db.query(User).filter_by(email="viewer@smarttimetable.local").one()
        self.assertNotEqual(admin.password_hash, "AdminDemo2026!")
        self.assertNotEqual(viewer.password_hash, "StudentViewer2026!")
        self.assertEqual(self.db.query(User).count(), 2)
