"""Security unit tests for mcp_colab_live.py and mcp_kaggle_compute.py (A-04 / A-11)."""

import os
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import mcp_colab_live as colab
import mcp_kaggle_compute as kaggle


class TestSecurityHardening(unittest.TestCase):
    def test_colab_fail_closed_without_token(self):
        with patch.dict(os.environ, {"COLAB_TUNNEL_TOKEN": ""}, clear=False):
            with self.assertRaises(PermissionError):
                colab._require_tunnel_token()

    def test_colab_rejects_remote_insecure_http(self):
        with self.assertRaises(ValueError):
            colab._validate_tunnel_url("http://example.trycloudflare.com")
        self.assertEqual(
            colab._validate_tunnel_url("https://example.trycloudflare.com/"),
            "https://example.trycloudflare.com",
        )
        self.assertEqual(
            colab._validate_tunnel_url("http://127.0.0.1:8000/"),
            "http://127.0.0.1:8000",
        )

    def test_colab_constant_time_token_verify(self):
        secret = "super-secret-tunnel-token-2026"
        self.assertTrue(colab.verify_tunnel_request_token(f"Bearer {secret}", secret))
        self.assertFalse(colab.verify_tunnel_request_token("Bearer wrong", secret))
        self.assertFalse(colab.verify_tunnel_request_token(secret, secret))

    def test_kaggle_slug_sanitization_blocks_traversal(self):
        self.assertEqual(kaggle._sanitize_kaggle_slug("ariel-1973"), "ariel-1973")
        for bad in ["../etc/passwd", "user name", "a;rm -rf /", ""]:
            with self.assertRaises(ValueError):
                kaggle._sanitize_kaggle_slug(bad)


if __name__ == "__main__":
    unittest.main()
