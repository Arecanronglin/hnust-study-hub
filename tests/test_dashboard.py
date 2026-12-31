from datetime import datetime
import asyncio
import unittest
from unittest.mock import AsyncMock, patch
import httpx

from dashboard import normalize_dashboard, CHINA
import server
import chaoxing


class DashboardTests(unittest.TestCase):
    def test_pending_normalization_and_partial(self):
        course = {"courseId": "1", "clazzId": "2", "name": "高数", "href": "https://i.chaoxing.com/base"}
        results = [
            (course, "work", {"ok": True, "total": 4, "items": [
                {"workId": "1", "title": "紧急", "statusCode": "todo", "countdown": "2小时", "url": "https://mooc1.chaoxing.com/work"},
                {"workId": "2", "title": "已交", "statusCode": "done"},
                {"workId": "3", "title": "未知", "statusCode": "待批阅"},
            ]}),
            (course, "exam", {"ok": True, "items": [
                {"examId": "4", "title": "考试", "statusCode": "not_started", "endTime": "2027-01-02 18:00:00", "url": "javascript:alert(1)"},
            ]}),
        ]
        notices = {"ok": True, "hasMore": True, "items": [
            {"idCode": "x", "title": "未读", "isRead": False}, {"idCode": "x", "title": "重复", "isRead": False},
            {"idCode": "y", "title": "已读", "isRead": True},
        ]}
        data = normalize_dashboard(results, notices, datetime(2027, 1, 1, 12, tzinfo=CHINA))
        self.assertEqual(data["counts"], {"work": 1, "exam": 1, "notice": 1})
        self.assertEqual([r["title"] for r in data["items"]], ["紧急", "考试", "未读"])
        self.assertEqual(data["items"][0]["remainingSeconds"], 7200)
        self.assertEqual(data["items"][1]["url"], course["href"])
        self.assertTrue(data["partial"])
        self.assertTrue(data["noticeHasMore"])
        self.assertEqual(data["unknownStatusCount"], 1)

    def test_auth_failure_is_not_empty_success(self):
        data = normalize_dashboard([({"name": "课"}, "work", {"ok": False, "needLogin": True})], {"ok": False})
        self.assertTrue(data["partial"])
        self.assertTrue(data["needLogin"])
        self.assertEqual(len(data["errors"]), 2)


class DashboardApiTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.patch = patch.dict(server.state, {"logged_in": True,
            "courses": [{"courseId": "1", "clazzId": "2", "name": "课"}],
            "dashboard_cache": None, "dashboard_lock": asyncio.Lock(), "session_epoch": 4})
        self.patch.start()
        self.addCleanup(self.patch.stop)

    async def test_cache_force_and_session_change(self):
        works = AsyncMock(return_value={"ok": True, "items": []})
        exams = AsyncMock(return_value={"ok": True, "items": []})
        notices = AsyncMock(return_value={"ok": True, "items": []})
        with patch.object(server, "api_course_works", works), patch.object(server, "api_course_exams", exams), patch.object(server.cx, "fetch_notices", notices):
            first = await server.api_dashboard()
            self.assertTrue(first["ok"])
            self.assertEqual(first, await server.api_dashboard())
            self.assertEqual(works.await_count, 1)
            self.assertEqual(notices.await_count, 1)
            await server.api_dashboard(force=True)
            self.assertEqual(works.await_count, 2)
            works.assert_awaited_with("1", "2", force=True)
            async def change(*a, **kw):
                server.state["session_epoch"] += 1
                return {"ok": True, "items": [{"workId": "old", "statusCode": "todo"}]}
            works.side_effect = change
            data = await server.api_dashboard(force=True)
            self.assertFalse(data["ok"])
            self.assertTrue(data["needLogin"])

    async def test_logout_clears_cached_data(self):
        with patch.object(server, "SESSION_FILE") as session:
            server.state["dashboard_cache"] = {"private": "fixture"}
            previous = server.state["session_epoch"]
            server.drop_session()
            self.assertIsNone(server.state["dashboard_cache"])
            self.assertGreater(server.state["session_epoch"], previous)
            self.assertFalse((await server.api_dashboard())["ok"])
            session.unlink.assert_called_once()


class ParserTests(unittest.IsolatedAsyncioTestCase):
    async def test_wrong_html_does_not_become_empty_work_or_exam(self):
        client = httpx.AsyncClient(transport=httpx.MockTransport(
            lambda _: httpx.Response(200, text="<html><body>网络异常</body></html>")))
        async with client:
            course = {"courseId": "1", "clazzId": "2", "cpi": "3", "workEnc": "test"}
            self.assertFalse((await chaoxing.fetch_works(client, course))["ok"])
            self.assertFalse((await chaoxing.fetch_exams(client, course))["ok"])

    async def test_work_list_fixture(self):
        page = """<html><body><span>1/2</span><div class="bottomList"><ul>
        <li data="https://mooc1.chaoxing.com/work?workId=1"><p class="overHidden2">未交题</p><p class="status">未交</p><div class="time">剩余2小时</div></li>
        <li data="https://mooc1.chaoxing.com/work?workId=2"><p class="overHidden2">已交题</p><p class="status">已完成</p></li>
        </ul></div></body></html>"""
        async with httpx.AsyncClient(transport=httpx.MockTransport(
                lambda _: httpx.Response(200, text=page))) as client:
            data = await chaoxing.fetch_works(client, {"courseId": "1", "clazzId": "2", "cpi": "3", "workEnc": "test"})
            self.assertTrue(data["ok"])
            self.assertEqual([x["statusCode"] for x in data["items"]], ["todo", "done"])
            self.assertEqual(data["pending"], 1)
