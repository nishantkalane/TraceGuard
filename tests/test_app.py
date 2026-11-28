import unittest

from app import app


class RouteTests(unittest.TestCase):
    def setUp(self):
        app.config["TESTING"] = True
        self.client = app.test_client()

    def test_homepage_renders_portal_choices(self):
        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        for role in ("Manufacturer", "Distributor", "Retailer", "Customer"):
            with self.subTest(role=role):
                self.assertIn(role.encode(), response.data)

    def test_each_portal_renders(self):
        for role in ("manufacturer", "distributor", "retailer", "customer"):
            with self.subTest(role=role):
                response = self.client.get(f"/portal/{role}")
                self.assertEqual(response.status_code, 200)

    def test_portal_role_is_case_insensitive(self):
        response = self.client.get("/portal/MANUFACTURER")

        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Manufacturer Portal", response.data)

    def test_unknown_portal_returns_not_found(self):
        response = self.client.get("/portal/unknown")

        self.assertEqual(response.status_code, 404)

    def test_customer_verification_remains_visual_only(self):
        response = self.client.get("/portal/customer")

        self.assertEqual(response.status_code, 200)
        self.assertIn(b'type="button"', response.data)
        self.assertIn(b"visual preview", response.data)


if __name__ == "__main__":
    unittest.main()
