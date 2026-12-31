"""Offline Chromium regression using synthetic API fixtures (no account/network).
Run: python tests/browser_smoke.py [--screenshots /tmp/hub-preview]
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import os
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
COURSE = {"id": "1", "courseId": "1", "clazzId": "2", "name": "高等数学 B", "teacher": "示例教师",
          "school": "湖南科技大学", "href": "https://i.chaoxing.com/base",
          "progress": {"finish": 3, "count": 10, "rate": 30}}
STATE = {"ok": True, "loggedIn": True, "user": {"name": "测试同学"}, "courses": [COURSE],
         "semester": "2026-2027 学年 · 第一学期", "zhs": {"loggedIn": True, "courses": []},
         "ykt": {"loggedIn": True, "courses": []}}
ITEMS = [
    {"kind": "work", "course": "高等数学 B", "title": "第六章 · 不定积分", "status": "未交", "countdown": "2小时",
     "remainingSeconds": 7200, "url": "https://i.chaoxing.com/base", "source": "学习通"},
    {"kind": "exam", "course": "中国近现代史纲要", "title": "期末考试", "status": "未开始", "endTime": "2027-01-12 14:00",
     "remainingSeconds": 900000, "url": "https://i.chaoxing.com/base", "source": "学习通"},
    {"kind": "notice", "course": "大学英语", "title": "复习安排通知", "status": "未读", "sentAt": "2026-12-31",
     "remainingSeconds": None, "url": "https://i.chaoxing.com/base", "source": "学习通"},
]
manifest = (ROOT / "static/pkudata.js").read_text(encoding="utf-8")
groups, _ = json.JSONDecoder().raw_decode(manifest.split("const PKU_GROUPS = ", 1)[1])
urls = [f["url"] for group in groups for f in group["files"]]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--screenshots", type=Path)
    args = parser.parse_args()
    if args.screenshots:
        args.screenshots.mkdir(parents=True, exist_ok=True)
    errors = []
    requests = []
    fixture = {"works": 0, "resources": 0, "dashboard": 0, "logged": True, "tasks": []}
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=os.environ.get("HNUST_TEST_CHROMIUM") or None, headless=True, args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 1440, "height": 1000})
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.on("dialog", lambda dialog: dialog.accept())

        def handle(route):
            u = urlsplit(route.request.url)
            if u.hostname != "study.test":
                route.abort()
                return
            path = u.path
            requests.append((path, u.query))
            if path == "/":
                return route.fulfill(path=str(ROOT / "static/index.html"), content_type="text/html")
            if path.startswith("/static/"):
                f = ROOT / path.lstrip("/")
                return route.fulfill(path=str(f)) if f.is_file() else route.fulfill(status=404)
            if path == "/api/state":
                data = STATE if fixture["logged"] else {**STATE, "loggedIn": False, "user": None, "courses": []}
            elif path == "/api/dashboard":
                fixture["dashboard"] += 1
                data = {"ok": True, "items": ITEMS, "counts": {"work": 1, "exam": 1, "notice": 1}, "updatedAt": "2027-01-01T02:00:00+08:00", "partial": False}
            elif path == "/api/personal-tasks":
                if route.request.method == "POST":
                    payload = route.request.post_data_json
                    item = {"id": "local-test", "title": payload["title"], "due": payload["due"], "done": False}
                    fixture["tasks"].append(item)
                    data = {"ok": True, "item": item}
                else:
                    data = {"ok": True, "items": fixture["tasks"]}
            elif path == "/api/personal-tasks/local-test/status":
                fixture["tasks"][0]["done"] = route.request.post_data_json["done"]
                data = {"ok": True, "item": fixture["tasks"][0]}
            elif path == "/api/personal-tasks/local-test":
                fixture["tasks"].clear()
                data = {"ok": True}
            elif path == "/api/resources/status":
                fixture["resources"] += 1
                files = {url: "missing" for url in urls}
                if fixture["resources"] >= 2:
                    files[urls[0]] = "available"
                data = {"ok": True, "total": len(urls), "available": sum(v == "available" for v in files.values()),
                        "missing": sum(v == "missing" for v in files.values()), "sizeMismatch": 0, "files": files, "availableBytes": 123}
            elif path == "/api/course/1/2":
                data = {"ok": True, "course": COURSE, "chapters": [{"title":"第一章", "done":True}], "openUrl": COURSE["href"]}
            elif path == "/api/course/1/2/works":
                fixture["works"] += 1
                done = fixture["works"] > 1
                data = {"ok": True, "items": [{"title": "积分习题", "statusCode": "done" if done else "todo",
                    "status": "已完成" if done else "未交", "url": COURSE["href"]}], "total": 1, "done": int(done)}
            elif path == "/api/course/1/2/materials":
                data = {"ok": True, "items": []}
            elif path in ["/api/course/1/2/exams", "/api/course/1/2/notices"]:
                data = {"ok": True, "items": []}
            elif path == "/api/logout":
                fixture["logged"] = False
                data = {"ok": True}
            elif path.endswith("/qr/new"):
                data = {"ok": False, "error": "离线测试"}
            elif path == "/api/notes/status":
                data = {"ok": True}
            elif path == "/api/hnust":
                data = {"ok": True, "news": [], "notices": [], "lectures": [], "jwcNotices": [], "links": [], "services": []}
            else:
                data = {"ok": False, "error": "离线测试"}
            route.fulfill(json=data)

        page.route("**/*", handle)
        page.goto("http://study.test/")
        expect(page.locator(".dashboard-item")).to_have_count(3)
        assert page.locator("#dashboard").evaluate("(e) => e === document.querySelector('#view').firstElementChild")
        if args.screenshots:
            page.screenshot(path=str(args.screenshots / "dashboard-desktop.png"))
        page.locator(".dash-filter[data-filter=work]").click()
        expect(page.locator(".dashboard-item")).to_have_count(1)
        page.locator("[data-action=dash-refresh]").click()
        expect(page.locator(".dashboard-item")).to_have_count(1)
        assert fixture["dashboard"] >= 2
        page.locator(".dash-filter[data-filter=all]").click()
        for width in (1440, 1024, 640, 390, 320):
            page.set_viewport_size({"width": width, "height": 900})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1"), f"home overflow {width}"
            assert page.evaluate("document.querySelector('#quickAccess').getBoundingClientRect().top >= document.querySelector('#dashboard').getBoundingClientRect().bottom"), f"dashboard overlap {width}"
        page.set_viewport_size({"width": 390, "height": 844})
        if args.screenshots:
            page.screenshot(path=str(args.screenshots / "dashboard-mobile.png"))
        # Device-local plan: create, completion, restore and delete.
        page.locator("#personalTitle").fill("复习矩阵")
        page.locator("#personalDue").fill("2027-01-03T18:00")
        page.locator("#personalForm button").click()
        expect(page.get_by_text("复习矩阵", exact=True)).to_be_visible()
        page.locator("[data-action=personal-toggle]").click()
        expect(page.locator("[data-action=personal-show-done]")).to_be_visible()
        page.locator("[data-action=personal-show-done]").click()
        expect(page.locator(".personal-row.completed")).to_have_count(1)
        page.locator("[data-action=personal-toggle]").click()
        expect(page.locator(".personal-row.completed")).to_have_count(0)
        page.locator("[data-action=personal-delete]").click()
        expect(page.locator(".personal-row")).to_have_count(0)
        page.goto("http://study.test/#/course/1/2")
        expect(page.get_by_text("第一章", exact=True)).to_be_visible()
        page.locator("[data-action=detail-tab][data-tab=works]").click()
        expect(page.get_by_text("未交 1", exact=True)).to_be_visible()
        page.locator("[data-action=detail-refresh]").click()
        expect(page.get_by_text("已完成 1", exact=True)).to_be_visible()
        assert ("/api/course/1/2/works", "force=true") in requests
        # A re-focus after the refresh window must actually fetch again.
        page.evaluate("S.extras['1_2'].works.updatedAt = Date.now() - 16000; window.dispatchEvent(new Event('focus'))")
        page.wait_for_function("!S.extras['1_2'].works.loading")
        assert fixture["works"] >= 3
        page.goto("http://study.test/#/exam")
        expect(page.locator("#resourceStatusText")).to_contain_text("0 / 155")
        assert page.locator("a[data-resource-url][href]").count() == 0
        page.locator("[data-action=resource-refresh]").click()
        expect(page.locator("#resourceStatusText")).to_contain_text("1 / 155")
        assert page.locator("a[data-resource-url][href]").count() == 1
        assert not any(path.startswith("/resources/") for path, _ in requests)
        for width in (1440, 1024, 640, 390, 320):
            page.set_viewport_size({"width": width, "height": 900})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1"), f"resource overflow {width}"
        page.set_viewport_size({"width": 390, "height": 844})
        if args.screenshots:
            page.locator("#examPku").scroll_into_view_if_needed()
            page.screenshot(path=str(args.screenshots / "resources-mobile.png"))
        # All original primary routes still render.
        for route in ("/cx", "/zhs", "/study", "/notes", "/ykt", "/hnust", "/contact"):
            page.goto("http://study.test/#" + route)
            page.wait_for_timeout(100)
            assert page.locator("#view").inner_text().strip(), f"empty route {route}"
        page.goto("http://study.test/")
        page.evaluate("S.extras = {'1_2': {secret: 'synthetic'}}; doLogout()")
        page.wait_for_function("!S.loggedIn")
        assert page.evaluate("Object.keys(S.extras).length === 0 && Dashboard.data === null")
        assert not errors, errors
        browser.close()
    print("PASS: dashboard refresh/filter, responsive widths, course cache and focus, resource import status, local plan CRUD, original routes, logout; 0 JS errors.")


if __name__ == "__main__":
    main()
