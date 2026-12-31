import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient

import server
import personal_tasks as pt


class PersonalTasksTests(unittest.TestCase):
    def test_task_lifecycle_and_validation(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "tasks.json"
            with patch.object(server, "PERSONAL_TASKS", path):
                client = TestClient(server.app, base_url="http://127.0.0.1:8792")
                self.assertEqual(client.get("/api/personal-tasks").json()["items"], [])
                bad = client.post("/api/personal-tasks", json={"title": " ", "due": "invalid"}).json()
                self.assertFalse(bad["ok"])
                self.assertFalse(path.exists())
                task = client.post("/api/personal-tasks", json={"title": " 高数复习 ", "due": "2027-01-03T18:00"}).json()["item"]
                self.assertEqual(task["title"], "高数复习")
                self.assertEqual(pt.read_tasks(path), [task])
                url = "/api/personal-tasks/" + task["id"]
                self.assertFalse(client.post(url + "/status", json={"done": "true"}).json()["ok"])
                self.assertTrue(client.post(url + "/status", json={"done": True}).json()["item"]["done"])
                self.assertTrue(client.delete(url).json()["ok"])
                self.assertEqual(pt.read_tasks(path), [])

    def test_corrupt_file_is_never_overwritten(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "tasks.json"
            path.write_text("corrupted")
            with self.assertRaises(pt.TaskError):
                pt.create_task(path, {"title": "new"})
            self.assertEqual(path.read_text(), "corrupted")
