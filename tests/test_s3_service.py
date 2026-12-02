import io
import json
import unittest
from unittest.mock import Mock, patch

from botocore.exceptions import ClientError

from services import s3_service


class S3ServiceTests(unittest.TestCase):
    def test_upload_json_writes_private_json_object(self):
        client = Mock()
        with patch("services.s3_service.get_s3_client", return_value=client):
            result = s3_service.upload_json(
                {"batches": []},
                "traceguard/data.json",
                bucket_name="private-demo-bucket",
            )

        self.assertTrue(result)
        kwargs = client.put_object.call_args.kwargs
        self.assertEqual(kwargs["Bucket"], "private-demo-bucket")
        self.assertEqual(kwargs["Key"], "traceguard/data.json")
        self.assertEqual(json.loads(kwargs["Body"]), {"batches": []})
        self.assertNotIn("ACL", kwargs)

    def test_read_json_closes_body_and_decodes_object(self):
        client = Mock()
        body = io.BytesIO(b'{"batches": []}')
        client.get_object.return_value = {"Body": body}
        with patch("services.s3_service.get_s3_client", return_value=client):
            result = s3_service.read_json(
                "traceguard/data.json",
                bucket_name="private-demo-bucket",
            )

        self.assertEqual(result, {"batches": []})
        self.assertTrue(body.closed)

    def test_read_json_returns_none_only_for_missing_object(self):
        client = Mock()
        client.get_object.side_effect = ClientError(
            {"Error": {"Code": "NoSuchKey", "Message": "Missing"}},
            "GetObject",
        )
        with patch("services.s3_service.get_s3_client", return_value=client):
            result = s3_service.read_json(
                "traceguard/data.json",
                bucket_name="private-demo-bucket",
            )
        self.assertIsNone(result)

    def test_read_json_propagates_other_s3_errors(self):
        client = Mock()
        client.get_object.side_effect = ClientError(
            {"Error": {"Code": "AccessDenied", "Message": "Denied"}},
            "GetObject",
        )
        with patch("services.s3_service.get_s3_client", return_value=client):
            with self.assertRaises(ClientError):
                s3_service.read_json(
                    "traceguard/data.json",
                    bucket_name="private-demo-bucket",
                )

    def test_missing_bucket_is_reported(self):
        with patch("services.s3_service.BUCKET_NAME", ""):
            with patch("services.s3_service.get_s3_client") as get_client:
                with self.assertRaisesRegex(RuntimeError, "S3_BUCKET_NAME"):
                    s3_service.upload_json({}, "traceguard/data.json")
                get_client.assert_not_called()


if __name__ == "__main__":
    unittest.main()
