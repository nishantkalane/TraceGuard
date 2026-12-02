import tempfile
import unittest
from unittest.mock import MagicMock, patch

from app import app


class TraceGuardRouteTests(unittest.TestCase):
    def setUp(self):
        self.data_directory = tempfile.TemporaryDirectory()
        self.original_data_file = app.config["DATA_FILE"]
        self.original_testing = app.config["TESTING"]
        self.original_instance_label = app.config["INSTANCE_LABEL"]
        self.original_s3_bucket = app.config["S3_BUCKET_NAME"]
        app.config.update(
            TESTING=True,
            STORAGE_BACKEND="local",
            DATA_FILE=self.data_directory.name + "\\traceguard.json",
        )
        self.client = app.test_client()

    def tearDown(self):
        app.config["DATA_FILE"] = self.original_data_file
        app.config["TESTING"] = self.original_testing
        app.config["INSTANCE_LABEL"] = self.original_instance_label
        app.config["S3_BUCKET_NAME"] = self.original_s3_bucket
        self.data_directory.cleanup()

    def test_homepage_and_all_portals_render(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        for role in ("Manufacturer", "Distributor", "Retailer", "Customer"):
            with self.subTest(role=role):
                self.assertIn(role.encode(), response.data)

        for role in ("manufacturer", "distributor", "retailer", "customer"):
            with self.subTest(portal=role):
                portal_response = self.client.get("/portal/" + role)
                self.assertEqual(portal_response.status_code, 200)

    def test_portal_role_is_case_insensitive_and_unknown_is_not_found(self):
        self.assertEqual(
            self.client.get("/portal/MANUFACTURER").status_code,
            200,
        )
        self.assertEqual(self.client.get("/portal/unknown").status_code, 404)

    def test_customer_can_verify_seeded_batch_and_unknown_batch(self):
        recalled = self.client.get("/api/batches/WTR-2026-001")
        self.assertEqual(recalled.status_code, 200)
        self.assertTrue(recalled.json["recalled"])
        self.assertEqual(
            recalled.json["batch"]["manufacturer"],
            "ClearSpring Beverages",
        )

        active = self.client.get("/api/batches/WTR-2026-002")
        self.assertEqual(active.status_code, 200)
        self.assertFalse(active.json["recalled"])

        missing = self.client.get("/api/batches/NOT-A-BATCH")
        self.assertEqual(missing.status_code, 404)
        page = self.client.get("/portal/customer?batch_id=WTR-2026-001")
        self.assertEqual(page.status_code, 200)
        self.assertIn(b"Recall notice for this batch", page.data)

    def test_batch_creation_validation_and_retrieval(self):
        valid_batch = {
            "batch_id": "WTR-2026-003",
            "product_name": "ClearSpring Sparkling Water",
            "manufacturer": "ClearSpring Beverages",
            "quantity": 500,
            "production_date": "2026-04-01",
            "expiry_date": "2027-04-01",
        }
        created = self.client.post("/api/batches", json=valid_batch)
        self.assertEqual(created.status_code, 201)
        self.assertEqual(created.json["batch"]["status"], "active")

        listing = self.client.get("/api/batches")
        self.assertEqual(listing.status_code, 200)
        self.assertEqual(len(listing.json["batches"]), 3)

        duplicate = self.client.post("/api/batches", json=valid_batch)
        self.assertEqual(duplicate.status_code, 409)

        invalid = dict(valid_batch, batch_id="invalid id")
        self.assertEqual(
            self.client.post("/api/batches", json=invalid).status_code,
            400,
        )
        fractional_quantity = dict(
            valid_batch,
            batch_id="WTR-2026-005",
            quantity=1.5,
        )
        self.assertEqual(
            self.client.post(
                "/api/batches",
                json=fractional_quantity,
            ).status_code,
            400,
        )
        compact_date = dict(
            valid_batch,
            batch_id="WTR-2026-006",
            production_date="20260401",
        )
        self.assertEqual(
            self.client.post("/api/batches", json=compact_date).status_code,
            400,
        )
        invalid_dates = dict(
            valid_batch,
            batch_id="WTR-2026-004",
            expiry_date="2026-03-31",
        )
        self.assertEqual(
            self.client.post("/api/batches", json=invalid_dates).status_code,
            400,
        )

    def test_recall_creation_marks_batch_recalled_and_rejects_duplicate(self):
        payload = {
            "batch_id": "WTR-2026-002",
            "reason": "Quality testing flagged this batch.",
            "instructions": "Hold remaining stock.",
        }
        created = self.client.post("/api/recalls", json=payload)
        self.assertEqual(created.status_code, 201)
        self.assertEqual(created.json["recall"]["batch_id"], "WTR-2026-002")
        self.assertTrue(
            self.client.get("/api/batches/WTR-2026-002").json["recalled"]
        )
        self.assertEqual(self.client.post("/api/recalls", json=payload).status_code, 409)
        self.assertEqual(
            self.client.post(
                "/api/recalls",
                json={"batch_id": "MISSING", "reason": "Not found"},
            ).status_code,
            404,
        )

    def test_transfer_updates_inventory_and_blocks_invalid_transfers(self):
        payload = {
            "batch_id": "WTR-2026-002",
            "retailer": "Harbor Market",
            "quantity": 15,
        }
        moved = self.client.post("/api/transfers", json=payload)
        self.assertEqual(moved.status_code, 201)
        self.assertEqual(moved.json["transfer"]["quantity"], 15)

        distributor_stock = self.client.get(
            "/api/inventory?role=distributor"
        ).json["inventory"]
        retailer_stock = self.client.get(
            "/api/inventory?role=retailer"
        ).json["inventory"]
        self.assertEqual(
            next(item for item in distributor_stock if item["batch_id"] == "WTR-2026-002")["quantity"],
            1185,
        )
        self.assertEqual(
            next(item for item in retailer_stock if item["batch_id"] == "WTR-2026-002")["quantity"],
            99,
        )

        recalled_transfer = dict(payload, batch_id="WTR-2026-001")
        self.assertEqual(
            self.client.post("/api/transfers", json=recalled_transfer).status_code,
            409,
        )
        oversell = dict(payload, quantity=5000)
        self.assertEqual(
            self.client.post("/api/transfers", json=oversell).status_code,
            409,
        )

    def test_recall_acknowledgement_is_recorded_and_idempotent(self):
        payload = {"role": "retailer", "stakeholder": "Harbor Market"}
        url = "/api/recalls/RCL-WTR-2026-001/acknowledge"
        response = self.client.post(url, json=payload)
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json["acknowledgement"]["role"], "retailer")
        repeated = self.client.post(url, json=payload)
        self.assertEqual(repeated.status_code, 200)
        forbidden = self.client.post(
            url,
            json={"role": "retailer", "stakeholder": "Unknown Store"},
        )
        self.assertEqual(forbidden.status_code, 403)

    def test_health_and_whoami_diagnostics(self):
        health = self.client.get("/health")
        self.assertEqual(health.status_code, 200)
        self.assertEqual(health.json["status"], "healthy")

        with patch("routes.main._ec2_instance_id", return_value=None):
            whoami = self.client.get("/whoami")
        self.assertEqual(whoami.status_code, 200)
        self.assertEqual(whoami.json["instance_id"], "local")
        self.assertTrue(whoami.json["hostname"])
        self.assertIn("application", whoami.json)

    def test_whoami_requests_instance_id_with_imdsv2_token(self):
        token_response = MagicMock()
        token_response.__enter__.return_value = token_response
        token_response.read.return_value = b"temporary-token"
        metadata_response = MagicMock()
        metadata_response.__enter__.return_value = metadata_response
        metadata_response.read.return_value = b"i-0123456789abcdef0"
        app.config["INSTANCE_LABEL"] = ""

        with patch(
            "routes.main.urlopen",
            side_effect=[token_response, metadata_response],
        ) as open_url:
            response = self.client.get("/whoami")

        self.assertEqual(response.json["instance_id"], "i-0123456789abcdef0")
        token_request = open_url.call_args_list[0].args[0]
        metadata_request = open_url.call_args_list[1].args[0]
        self.assertEqual(token_request.get_method(), "PUT")
        self.assertEqual(
            token_request.headers["X-aws-ec2-metadata-token-ttl-seconds"],
            "60",
        )
        self.assertEqual(
            metadata_request.headers["X-aws-ec2-metadata-token"],
            "temporary-token",
        )

    def test_local_portal_does_not_initialize_s3_client(self):
        with patch("services.s3_service.get_s3_client") as get_client:
            response = self.client.get("/portal/manufacturer")

        self.assertEqual(response.status_code, 200)
        get_client.assert_not_called()

    def test_api_reports_storage_failure_as_json_server_error(self):
        app.config.update(
            STORAGE_BACKEND="s3",
            S3_BUCKET_NAME="private-demo-bucket",
        )
        with patch(
            "services.data_store.read_json",
            side_effect=RuntimeError("storage unavailable"),
        ):
            response = self.client.get("/api/batches")

        self.assertEqual(response.status_code, 500)
        self.assertEqual(
            response.json["error"],
            "An internal error occurred.",
        )

    def test_invalid_inventory_role_returns_bad_request(self):
        response = self.client.get("/api/inventory?role=customer")
        self.assertEqual(response.status_code, 400)
        self.assertIn("Role must be", response.json["error"])


if __name__ == "__main__":
    unittest.main()
