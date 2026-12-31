import unittest
from unittest.mock import AsyncMock, patch
import hnust

class CampusCacheTests(unittest.IsolatedAsyncioTestCase):
    async def test_one_source_failure_keeps_its_old_data(self):
        cached = {"updatedAt": "2026-12-25 10:00", "news": [{"title":"旧要闻"}], "notices": [{"title":"旧通知"}],
                  "lectures": [], "jwcNotices": [{"title":"旧教务"}]}
        async def fetch(client, url):
            if url == hnust.WWW:
                raise RuntimeError("offline")
            return "fake page"
        with patch.object(hnust, "load_cache", return_value=cached), patch.object(hnust, "_fetch", side_effect=fetch),              patch.object(hnust, "parse_jwc", return_value={"jwcNotices":[{"title":"新教务"}],"services":[]}), patch.object(hnust, "save_cache") as save:
            result = await hnust.fetch_hnust()
            self.assertTrue(result["ok"])
            self.assertEqual(result["news"], cached["news"])
            self.assertEqual(result["jwcNotices"], [{"title":"新教务"}])
            self.assertEqual(result["staleSources"], ["www"])
            self.assertEqual(result["sourceUpdatedAt"]["www"], cached["updatedAt"])
            save.assert_called_once()

    async def test_offline_without_cache_does_not_cache_empty_news(self):
        with patch.object(hnust, "load_cache", return_value=None), patch.object(hnust, "_fetch", AsyncMock(side_effect=RuntimeError("offline"))), patch.object(hnust, "save_cache") as save:
            result = await hnust.fetch_hnust()
            self.assertTrue(result["ok"])
            self.assertTrue(result["stale"])
            self.assertEqual(result["updatedAt"], "")
            self.assertTrue(result["links"])
            save.assert_not_called()
