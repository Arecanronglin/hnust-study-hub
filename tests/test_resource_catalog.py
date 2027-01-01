import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from urllib.parse import quote

from fastapi.testclient import TestClient

from resource_catalog import inspect_catalog, resolve_resource
import server


class ResourceTests(unittest.TestCase):
    def test_catalog_includes_missing_wrong_size(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            base = root / "resources"; pku = base / "pku"; pku.mkdir(parents=True)
            (pku / "有.pdf").write_bytes(b"123")
            (pku / "wrong.pdf").write_bytes(b"12")
            (root / "outside.pdf").write_bytes(b"123")
            urls = ["/resources/pku/" + quote(n) for n in ["有.pdf", "wrong.pdf", "missing.pdf"]]
            manifest = root / "manifest.js"
            manifest.write_text("const PKU_GROUPS = " + json.dumps([{"files": [{"url": u, "size": 3} for u in urls]}]) + ";", encoding="utf-8")
            data = inspect_catalog(manifest, base)
            self.assertEqual(data["files"], dict(zip(urls, ["available","size_mismatch","missing"])))
            self.assertEqual(data["availableBytes"], 3)
            self.assertIsNone(resolve_resource(base, "../outside.pdf"))
            self.assertIsNone(resolve_resource(base, "pku"))

    def test_symlink_escape(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            base = root / "resources"
            base.mkdir()
            target = root / "outside.pdf"
            target.write_bytes(b"123")
            try:
                (base / "escape.pdf").symlink_to(target)
            except OSError as exc:
                if getattr(exc, "winerror", None) == 1314:
                    self.skipTest("Windows does not allow creating symlinks without privileges")
                raise
            self.assertIsNone(resolve_resource(base, "escape.pdf"))

    def test_http_status_and_active_content_not_inline(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            (base / "active.html").write_text("<script>alert(1)</script>")
            (base / "safe.txt").write_text("hello")
            with patch.object(server, "RESOURCES", base):
                c = TestClient(server.app, base_url="http://127.0.0.1:8792")
                self.assertEqual(c.get("/resources/no.pdf").status_code, 404)
                self.assertTrue(c.get("/resources/active.html").headers["content-disposition"].startswith("attachment"))
                self.assertTrue(c.get("/resources/safe.txt").headers["content-disposition"].startswith("inline"))
                self.assertEqual(c.get("/resources/safe.txt").headers["cache-control"], "no-store")
                result = c.get("/api/resources/status").json()
                self.assertTrue(result["ok"])
                self.assertEqual(result["total"], 155)
                self.assertEqual(result["available"], 0)
