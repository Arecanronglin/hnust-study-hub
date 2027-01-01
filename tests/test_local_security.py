import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
from server import app

class LocalSecurityTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app, base_url="http://127.0.0.1:8792")

    def test_loopback_only(self):
        self.assertEqual(self.client.get("/api/state").status_code, 200)
        self.assertEqual(self.client.get("/api/state", headers={"Host": "untrusted.example"}).status_code, 403)

    def test_cross_origin_protects_account_and_config(self):
        for origin in ("https://other.example", "https://mooc1.chaoxing.com"):
            self.assertEqual(self.client.get("/api/state", headers={"Origin": origin}).status_code, 403)
            self.assertEqual(self.client.post("/api/ai/config", headers={"Origin": origin}, json={}).status_code, 403)
        self.assertEqual(self.client.get("/api/state", headers={"Sec-Fetch-Site": "cross-site"}).status_code, 403)

    def test_same_origin_and_userscript_preflight(self):
        self.assertEqual(self.client.get("/api/state", headers={"Origin": "http://127.0.0.1:8792"}).status_code, 200)
        resp = self.client.options("/api/ai/hint", headers={
            "Origin": "https://mooc1.chaoxing.com", "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type"})
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.headers["Access-Control-Allow-Origin"], "https://mooc1.chaoxing.com")

    def test_userscript_tracks_local_port_without_namespace_change(self):
        with patch("server.PORT", 8793):
            resp = self.client.get("/static/hnust-study-autoplay.user.js")
            self.assertEqual(resp.status_code, 200)
            self.assertIn("http://127.0.0.1:8793/api/ai/hint", resp.text)
            self.assertIn("// @namespace    http://127.0.0.1:8792/", resp.text)
            self.assertEqual(resp.headers["Cache-Control"], "no-store")
