"""Automated unit and integration tests for MindCare."""

from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import create_app


class MindCareAppTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "test_mindcare.db"
        self.app = create_app(
            {
                "TESTING": True,
                "DATABASE_PATH": self.db_path,
                "ADMIN_USERNAME": "admin",
                "ADMIN_PASSWORD": "test-password",
            }
        )
        self.client = self.app.test_client()

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_public_pages_render(self):
        for route in [
            "/",
            "/helplines",
            "/awareness",
            "/self-care",
            "/mood-space",
            "/breathe",
            "/quiet-corner",
            "/stigma",
            "/myth-buster",
            "/student-corner",
            "/student-sanctuary",
            "/feedback",
            "/admin/login",
        ]:
            resp = self.client.get(route)
            self.assertEqual(resp.status_code, 200, f"Route failed: {route}")

        self.assertIn(b"Your mind deserves a little kindness.", self.client.get("/").data)
        self.assertIn(b"How Are You Arriving Today?", self.client.get("/mood-space").data)
        self.assertIn(b"Breathe With Me", self.client.get("/breathe").data)
        self.assertIn(b"Guided Reflection Journal", self.client.get("/quiet-corner").data)
        self.assertIn(b"Student Sanctuary", self.client.get("/student-sanctuary").data)
        self.assertIn(b"Myth Buster", self.client.get("/myth-buster").data)
        self.assertIn(b"Awareness Library", self.client.get("/awareness").data)

    def test_helplines_seeded_and_searchable(self):
        resp = self.client.get("/helplines?q=Tele-MANAS")
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b"14416", resp.data)
        self.assertIn(b"Verified Date:", resp.data)

        api_resp = self.client.get("/api/helplines?category=Student%20%26%20Youth")
        self.assertEqual(api_resp.status_code, 200)
        payload = api_resp.get_json()
        self.assertGreaterEqual(len(payload["helplines"]), 1)

    def test_feedback_submission_saves_and_validates(self):
        bad_resp = self.client.post(
            "/feedback",
            data={"name": "Tester", "message": "hi", "rating": "5"},
        )
        self.assertEqual(bad_resp.status_code, 400)

        ok_resp = self.client.post(
            "/feedback",
            data={
                "name": "",
                "email": "",
                "category": "General Feedback",
                "rating": "5",
                "message": "Very helpful helpline list for students!",
            },
            follow_redirects=True,
        )
        self.assertEqual(ok_resp.status_code, 200)
        self.assertIn(b"Thank you!", ok_resp.data)

    def test_admin_auth_and_crud(self):
        # Unauthenticated access redirects to login
        unauth = self.client.get("/admin", follow_redirects=False)
        self.assertEqual(unauth.status_code, 302)

        # Wrong password rejected
        bad_login = self.client.post(
            "/admin/login",
            data={"username": "admin", "password": "wrong"},
        )
        self.assertEqual(bad_login.status_code, 401)

        # Valid login opens dashboard
        login = self.client.post(
            "/admin/login",
            data={"username": "admin", "password": "test-password"},
            follow_redirects=True,
        )
        self.assertEqual(login.status_code, 200)
        self.assertIn(b"MindCare Admin Dashboard", login.data)

        # Add helpline via admin
        add_h = self.client.post(
            "/admin/helplines/add",
            data={
                "name": "Test State Helpline",
                "category": "Psychosocial Counseling",
                "phone": "1800-000-000",
                "hours": "24/7",
                "languages": "English, Kannada",
                "description": "Test verified directory entry.",
                "source_name": "Official Health Dept",
                "source_url": "https://example.gov.in",
                "verified_date": "2026-12-05",
            },
            follow_redirects=True,
        )
        self.assertEqual(add_h.status_code, 200)
        self.assertIn(b"Test State Helpline", add_h.data)

        # Add resource via admin
        add_r = self.client.post(
            "/admin/resources/add",
            data={
                "title": "Sleep Hygiene Guide",
                "module": "Awareness",
                "category": "Well-Being",
                "summary": "Why consistent sleep helps focus.",
                "content": "Aim for 7-8 hours of regular rest.",
                "tips": "Dim screens 30 mins early|Keep a steady wake time",
                "source_note": "Educational guide",
            },
            follow_redirects=True,
        )
        self.assertEqual(add_r.status_code, 200)
        self.assertIn(b"Sleep Hygiene Guide", add_r.data)

        awareness = self.client.get("/awareness")
        self.assertIn(b"Sleep Hygiene Guide", awareness.data)


if __name__ == "__main__":
    unittest.main()
