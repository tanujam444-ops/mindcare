"""Automated unit and integration tests for MindCare."""

from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import create_app, validate_phone_number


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

    def test_sos_floating_button_and_priority_contacts(self):
        for route in ["/", "/helplines", "/mood-space", "/breathe", "/emergency-sos", "/sos"]:
            resp = self.client.get(route)
            self.assertEqual(resp.status_code, 200)
            self.assertIn(b'id="sosFloatingBtn"', resp.data)
            self.assertIn(b'href="tel:112"', resp.data)

        sos_html = self.client.get("/emergency-sos").data.decode("utf-8")
        # Verify exact priority order 112 -> 108 -> 181 -> 1098 -> 14416
        positions = [
            sos_html.index("National Emergency"),
            sos_html.index("Ambulance"),
            sos_html.index("Women Helpline"),
            sos_html.index("Child Helpline"),
            sos_html.index("Tele-MANAS Mental Health Support"),
        ]
        self.assertEqual(positions, sorted(positions))
        for num in ["tel:112", "tel:108", "tel:181", "tel:1098", "tel:14416"]:
            self.assertIn(num, sos_html)

    def test_phone_number_validation(self):
        self.assertEqual(validate_phone_number("+91 98765 43210")[:2], (True, "+919876543210"))
        self.assertEqual(validate_phone_number("080-22334455")[:2], (True, "08022334455"))
        self.assertEqual(validate_phone_number("112", allow_short_code=True)[:2], (True, "112"))

        for bad in ["", "abc1234", "123", "0000000000", "1234567890123456", "98765+43210"]:
            ok, _, _ = validate_phone_number(bad)
            self.assertFalse(ok, f"Expected invalid phone to fail: {bad}")

    def test_custom_emergency_contacts_crud_and_privacy(self):
        # Reject invalid phone number
        bad = self.client.post(
            "/api/sos/contacts",
            json={"name": "Amma", "relationship": "Parent", "phone": "123", "priority": 1},
        )
        self.assertEqual(bad.status_code, 400)

        # Add lower-priority contact first, then higher-priority contact
        add_low = self.client.post(
            "/api/sos/contacts",
            json={
                "name": "Campus Mentor",
                "relationship": "Mentor",
                "phone": "080-22334455",
                "priority": 3,
                "notes": "College counseling desk",
            },
        )
        self.assertEqual(add_low.status_code, 201)

        add_high = self.client.post(
            "/api/sos/contacts",
            json={
                "name": "Amma",
                "relationship": "Parent",
                "phone": "+91 98765 43210",
                "priority": 1,
                "notes": "Call first",
            },
        )
        self.assertEqual(add_high.status_code, 201)
        contacts = add_high.get_json()["custom_contacts"]
        self.assertEqual(len(contacts), 2)
        self.assertEqual([c["name"] for c in contacts], ["Amma", "Campus Mentor"])
        self.assertEqual(contacts[0]["dial_number"], "+919876543210")

        # Edit contact details and priority
        mentor_id = contacts[1]["id"]
        edit_resp = self.client.put(
            f"/api/sos/contacts/{mentor_id}",
            json={
                "name": "Dr. Rao",
                "relationship": "Doctor",
                "phone": "+91 99001 12233",
                "priority": 1,
                "notes": "Family physician",
            },
        )
        self.assertEqual(edit_resp.status_code, 200)
        self.assertEqual(edit_resp.get_json()["contact"]["name"], "Dr. Rao")

        # Another anonymous browser session must not see these private contacts
        other_client = self.app.test_client()
        other_get = other_client.get("/api/sos/contacts")
        self.assertEqual(other_get.status_code, 200)
        self.assertEqual(len(other_get.get_json()["custom_contacts"]), 0)

        # Delete contact
        del_resp = self.client.delete(f"/api/sos/contacts/{mentor_id}")
        self.assertEqual(del_resp.status_code, 200)
        self.assertEqual(len(del_resp.get_json()["custom_contacts"]), 1)

        # HTML form fallback add + delete works cleanly
        html_add = self.client.post(
            "/emergency-sos/contacts/add",
            data={
                "name": "Sister Priya",
                "relationship": "Family",
                "phone": "9845012345",
                "priority": "2",
                "notes": "Backup contact",
            },
            follow_redirects=True,
        )
        self.assertEqual(html_add.status_code, 200)
        self.assertIn(b"Sister Priya", html_add.data)

    def test_pwa_manifest_service_worker_and_offline_page(self):
        home = self.client.get("/")
        self.assertIn(b'rel="manifest"', home.data)
        self.assertIn(b"apple-touch-icon", home.data)

        for manifest_path in ["/manifest.json", "/manifest.webmanifest"]:
            with self.client.get(manifest_path) as m_resp:
                self.assertEqual(m_resp.status_code, 200)
                manifest = m_resp.get_json()
                self.assertEqual(manifest["short_name"], "MindCare")
                self.assertEqual(manifest["display"], "standalone")
                self.assertGreaterEqual(len(manifest["icons"]), 3)

        with self.client.get("/sw.js") as sw_resp:
            self.assertEqual(sw_resp.status_code, 200)
            self.assertEqual(sw_resp.headers.get("Service-Worker-Allowed"), "/")
            self.assertIn(b"mindcare-pwa-v1", sw_resp.data)

        offline_resp = self.client.get("/offline")
        self.assertEqual(offline_resp.status_code, 200)
        self.assertIn(b"tel:112", offline_resp.data)

        for icon_path in [
            "/static/icons/icon-192.png",
            "/static/icons/icon-512.png",
            "/static/icons/icon-maskable-512.png",
            "/static/icons/apple-touch-icon.png",
        ]:
            with self.client.get(icon_path) as icon_resp:
                self.assertEqual(icon_resp.status_code, 200)


if __name__ == "__main__":
    unittest.main()
