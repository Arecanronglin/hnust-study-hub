"""湖科大统一身份认证 · 独立 Edge 登录 → 本机会话 → 融合门户只读数据。

用法（由 server.py 的 /api/hnust/connect 在后台启动）：
    python hnust_connect.py connect --timeout 300

设计：
- 使用应用专用持久化 Edge profile：%LOCALAPPDATA%/HNUSTStudyHub/edge-profile；
  不碰用户默认 Edge 配置，不读取浏览器 Cookie 库。
- 打开 https://i.hnust.edu.cn/（未登录会自动跳转 cas-i.hnust.edu.cn）。
- 用户本人完成登录（账号密码 / 手机动态码 / 企业微信 / 扫码均由用户自己在窗口里操作，
  本模块不读取、不保存、不记录密码）。
- 登录成功条件：i.hnust.edu.cn 页面 localStorage.token 非空 且 cookie 含 isLogin。
- 成功后将 Playwright storage_state 保存到项目 data/hnust_session.json（敏感，data/ 已 gitignore）。
- 之后用 X-Id-Token 请求融合门户只读接口；响应原样保存到 data/hnust_portal_sample.json 供适配。
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
import time
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

import httpx

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
DATA.mkdir(parents=True, exist_ok=True)
STATE_FILE = DATA / "hnust_session.json"
STATUS_FILE = DATA / "hnust_connect_status.json"
PORTAL_SAMPLE_FILE = DATA / "hnust_portal_sample.json"

LOCALAPPDATA = Path(os.environ.get("LOCALAPPDATA", str(Path.home() / "AppData" / "Local")))
PROFILE_DIR = LOCALAPPDATA / "HNUSTStudyHub" / "edge-profile"

UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36 Edg/131.0.0.0"
)

LOGIN_JS = r"""() => location.host === 'i.hnust.edu.cn'
    && !!localStorage.getItem('token')
    && /(?:^|;\s*)isLogin=/.test(document.cookie)"""

PORTAL_API = "https://i.hnust.edu.cn/portal-api"
USER_API = "https://authx-service-i.hnust.edu.cn/personal/api/v1/personal/user/info"
MESSAGE_API = "https://message-service-i.hnust.edu.cn/center/api/v1/messageCenter/listMessageRecordIsReadCount"
TTC_TODO_API = "https://transaction-i.hnust.edu.cn/ttc/v1/transaction/myTodo"


# ---------------------------------------------------------------------------
# 状态文件
# ---------------------------------------------------------------------------

def _write_status(state: str, message: str = "", extra: dict[str, Any] | None = None) -> None:
    payload = {
        "state": state,
        "message": message,
        "updatedAt": datetime.now().isoformat(timespec="seconds"),
    }
    if extra:
        payload.update(extra)
    try:
        tmp = STATUS_FILE.with_suffix(".tmp")
        tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
        tmp.replace(STATUS_FILE)
    except Exception:
        pass


def read_status() -> dict[str, Any]:
    try:
        d = json.loads(STATUS_FILE.read_text(encoding="utf-8"))
        if isinstance(d, dict):
            return d
    except Exception:
        pass
    return {"state": "idle", "message": ""}


def load_token() -> str | None:
    try:
        state = json.loads(STATE_FILE.read_text(encoding="utf-8"))
        for origin in state.get("origins", []):
            if origin.get("origin") == "https://i.hnust.edu.cn":
                for x in origin.get("localStorage", []):
                    if x.get("name") == "token" and x.get("value"):
                        return str(x["value"])
        # 兜底：任意 origin 下有 token
        for origin in state.get("origins", []):
            for x in origin.get("localStorage", []):
                if x.get("name") == "token" and x.get("value"):
                    return str(x["value"])
    except Exception:
        return None
    return None


def has_session() -> bool:
    return bool(load_token())


def clear_session() -> None:
    try:
        STATE_FILE.unlink(missing_ok=True)
    except Exception:
        pass
    try:
        PORTAL_SAMPLE_FILE.unlink(missing_ok=True)
    except Exception:
        pass
    _write_status("idle", "")


def public_status() -> dict[str, Any]:
    st = read_status()
    state = str(st.get("state") or "idle")
    connected = has_session()
    if connected and state in ("idle", "success"):
        state = "connected"
    if not connected and state == "connected":
        state = "idle"
    return {
        "state": state,
        "message": str(st.get("message") or ""),
        "updatedAt": str(st.get("updatedAt") or ""),
        "connected": connected,
    }


# ---------------------------------------------------------------------------
# 打开独立 Edge，等用户本人登录
# ---------------------------------------------------------------------------

async def connect(timeout_seconds: int = 300) -> str:
    """打开独立 Edge（访问 i.hnust.edu.cn → CAS），等用户本人登录成功后保存会话。"""
    from playwright.async_api import async_playwright

    PROFILE_DIR.mkdir(parents=True, exist_ok=True)
    _write_status("running", "登录窗口已打开，请在弹出的 Edge 窗口中完成登录…")
    try:
        async with async_playwright() as p:
            ctx = await p.chromium.launch_persistent_context(
                str(PROFILE_DIR),
                channel="msedge",
                headless=False,
                viewport={"width": 1280, "height": 900},
                locale="zh-CN",
                args=["--no-first-run", "--no-default-browser-check", "--start-maximized"],
            )
            try:
                page = ctx.pages[0] if ctx.pages else await ctx.new_page()
                try:
                    await page.goto("https://i.hnust.edu.cn/", wait_until="domcontentloaded", timeout=45000)
                    await page.bring_to_front()
                except Exception:
                    pass
                deadline = time.time() + max(30, int(timeout_seconds))
                token = ""
                while time.time() < deadline:
                    for pg in list(ctx.pages):
                        try:
                            ok = await pg.evaluate(LOGIN_JS)
                            if ok:
                                t = await pg.evaluate("localStorage.getItem('token')")
                                if isinstance(t, str) and t:
                                    token = t
                                    break
                        except Exception:
                            continue
                    if token:
                        break
                    await asyncio.sleep(0.7)
                if not token:
                    raise TimeoutError(
                        "等待登录超时：窗口已关闭。下次点「连接校内」会沿用同一独立 profile，"
                        "可能不需要重新输入。"
                    )
                # 多等 1 秒，等前端把 token/isLogin 稳定写入
                await asyncio.sleep(1.0)
                try:
                    origin = next((o for o in (await ctx.storage_state())["origins"] if o.get("origin") == "https://i.hnust.edu.cn"), None)
                    stale = origin and not any(x.get("name") == "token" and x.get("value") for x in origin.get("localStorage", []))
                    if stale:
                        token = ""
                except Exception:
                    pass
                if not token:
                    raise RuntimeError("登录条件成立但未读到 token，请重试")
                await ctx.storage_state(path=str(STATE_FILE))
                _write_status("success", "已连接湖科大统一身份认证（校内会话已保存到本机）")
                return token
            finally:
                try:
                    await ctx.close()
                except Exception:
                    pass
    except TimeoutError as e:
        _write_status("error", str(e))
        raise
    except Exception as e:  # noqa: BLE001
        _write_status("error", f"连接失败：{type(e).__name__}: {str(e)[:160]}")
        raise


# ---------------------------------------------------------------------------
# 融合门户只读数据
# ---------------------------------------------------------------------------

PORTAL_HEADERS = {
    "User-Agent": UA,
    "Accept": "application/json, text/plain, */*",
    "Referer": "https://i.hnust.edu.cn/main.html",
    "Origin": "https://i.hnust.edu.cn",
    "X-Device-Info": "PC",
    "X-Terminal-Info": "PC",
}


def _auth_headers(token: str) -> dict[str, str]:
    return {**PORTAL_HEADERS, "X-Id-Token": token}


async def _get_json(client: httpx.AsyncClient, url: str, token: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
    try:
        r = await client.get(url, headers=_auth_headers(token), params=params)
        try:
            j = r.json()
        except Exception:
            j = {"_text": r.text[:500]}
        return {"status": r.status_code, "json": j}
    except Exception as e:  # noqa: BLE001
        return {"status": 0, "json": None, "error": f"{type(e).__name__}: {str(e)[:100]}"}


def _is_bad(resp: dict[str, Any]) -> bool:
    st = resp.get("status") or 0
    if st in (401, 403):
        return True
    j = resp.get("json")
    if isinstance(j, dict):
        code = j.get("code")
        if str(code) in ("401", "-1"):
            return True
        msg = str(j.get("message") or "")
        if "token" in msg.lower() and ("失效" in msg or "不存在" in msg or "过期" in msg):
            return True
    return False


def _walk_strings(obj: Any, key_ok, limit: int = 400):
    out: list[tuple[str, str]] = []
    def walk(o: Any) -> None:
        if len(out) >= limit:
            return
        if isinstance(o, dict):
            for k, v in o.items():
                kl = str(k).lower()
                if isinstance(v, str) and key_ok(kl, v):
                    out.append((kl, v.strip()))
                if isinstance(v, (dict, list)):
                    walk(v)
        elif isinstance(o, list):
            for v in o[:80]:
                if isinstance(v, (dict, list)):
                    walk(v)
    walk(obj)
    return out


def _guess_name(raw: Any) -> str:
    def ok(k: str, v: str) -> bool:
        if not (1 < len(v) <= 24):
            return False
        if k in ("realname", "real_name", "username", "user_name", "name", "displayname", "display_name", "xm", "cn"):
            return True
        if k.endswith("name") and not any(x in k for x in ("dept", "depart", "college", "org", "role", "class", "school", "post", "file", "host", "domain", "interface", "menu", "app")):
            return True
        return False
    vals = _walk_strings(raw, ok)
    order = {"realname": 0, "real_name": 0, "username": 1, "user_name": 1, "name": 2, "xm": 2, "cn": 2, "displayname": 3, "display_name": 3}
    vals.sort(key=lambda kv: (order.get(kv[0], 9), 0 if any("\u4e00" <= ch <= "\u9fff" for ch in kv[1]) else 1, len(kv[1])))
    return vals[0][1] if vals else ""


def _guess_schedule(raw: Any) -> list[dict[str, str]]:
    """从日程接口里找像日程的条目，容错提取标题/时间/地点。"""
    out: list[dict[str, str]] = []
    seen: set[str] = set()

    def pick(d: dict[str, Any], keys: tuple[str, ...]) -> str:
        for k in keys:
            v = d.get(k)
            if isinstance(v, (str, int, float)) and str(v).strip():
                return str(v).strip()
        return ""

    def walk(o: Any) -> None:
        if len(out) >= 8:
            return
        if isinstance(o, dict):
            title = pick(o, ("title", "name", "courseName", "course_name", "scheduleName", "schedule_name", "eventName", "event_name", "summary", "activityName", "activity_name"))
            start = pick(o, ("startTime", "start_time", "startDate", "start_date", "beginTime", "begin_time", "start", "startStr"))
            if title and start and len(title) <= 120 and title not in seen:
                seen.add(title)
                end = pick(o, ("endTime", "end_time", "endDate", "end_date", "end", "endStr"))
                place = pick(o, ("location", "place", "address", "room", "roomName", "venue"))
                out.append({"title": title, "start": start, "end": end, "place": place})
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)

    walk(raw)
    return out


def _guess_count(raw: Any) -> int | None:
    if isinstance(raw, dict):
        for k in ("count", "total", "unreadCount", "unReadCount", "noReadCount", "data"):
            v = raw.get(k)
            if isinstance(v, (int, float)) and k != "data":
                return int(v)
        for k, v in raw.items():
            if isinstance(v, (dict, list)):
                got = _guess_count(v)
                if got is not None:
                    return got
    elif isinstance(raw, list):
        if all(isinstance(x, (int, float, str)) for x in raw):
            return len(raw)
        for v in raw:
            got = _guess_count(v)
            if got is not None:
                return got
    return None


async def fetch_portal(token: str | None = None) -> dict[str, Any]:
    """用保存的 token 拉取融合门户只读数据；原始响应存 data/hnust_portal_sample.json 供本地适配。"""
    token = token or load_token()
    if not token:
        return {"ok": False, "needConnect": True, "error": "还没有连接校内，请先点「连接校内」"}
    today = date.today().isoformat()
    end = (date.today() + timedelta(days=7)).isoformat()
    async with httpx.AsyncClient(timeout=httpx.Timeout(25.0, connect=10.0), follow_redirects=True) as client:
        user = await _get_json(client, USER_API, token)
        if _is_bad(user):
            return {"ok": False, "expired": True, "error": "校内会话已过期，请重新点「连接校内」登录一次"}
        today_resp = await _get_json(client, f"{PORTAL_API}/v1/calendar/share/schedule/getTodaySchedule", token)
        week_resp = await _get_json(client, f"{PORTAL_API}/v1/calendar/share/schedule/getWeekOfTeaching", token, {"today": today})
        events_resp = await _get_json(client, f"{PORTAL_API}/v1/calendar/share/schedule/getEvents", token, {"startDate": today, "endDate": end, "reqType": "MonthView", "calendarId": ""})
        msg_resp = await _get_json(client, MESSAGE_API, token)
        todo_resp = await _get_json(client, TTC_TODO_API, token, {"pageNum": 1, "pageSize": 10})
    raw = {
        "fetchedAt": datetime.now().isoformat(timespec="seconds"),
        "user": user,
        "today": today_resp,
        "week": week_resp,
        "events": events_resp,
        "messages": msg_resp,
        "todo": todo_resp,
    }
    try:
        PORTAL_SAMPLE_FILE.write_text(json.dumps(raw, ensure_ascii=False, indent=1), encoding="utf-8")
    except Exception:
        pass
    name = _guess_name(user.get("json"))
    today_items = _guess_schedule(today_resp.get("json"))
    if not today_items:
        today_items = _guess_schedule(events_resp.get("json"))[:6]
    todo_items = _guess_schedule(todo_resp.get("json"))[:6]
    unread = _guess_count(msg_resp.get("json"))
    return {
        "ok": True,
        "name": name,
        "today": today_items,
        "todo": todo_items,
        "unread": unread,
        "todayOk": bool(today_resp.get("status") == 200 and isinstance(today_resp.get("json"), dict) and today_resp.get("json", {}).get("code") in (0, "0", None)),
        "messageOk": bool(msg_resp.get("status") == 200),
        "todoOk": bool(todo_resp.get("status") == 200),
        "updatedAt": datetime.now().isoformat(timespec="seconds"),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("action", choices=["connect", "status", "disconnect", "whoami"])
    ap.add_argument("--timeout", type=int, default=300)
    args = ap.parse_args()
    if args.action == "connect":
        try:
            asyncio.run(connect(args.timeout))
            return 0
        except Exception as e:  # noqa: BLE001
            print(f"连接失败：{e}", file=sys.stderr)
            return 1
    if args.action == "disconnect":
        clear_session()
        print("已断开并删除本机会话")
        return 0
    if args.action == "whoami":
        tok = load_token()
        if not tok:
            print("未连接")
            return 2
        out = asyncio.run(fetch_portal(tok))
        print(json.dumps({k: v for k, v in out.items() if k not in ("raw",)}, ensure_ascii=False, indent=2)[:3000])
        return 0
    print(json.dumps(public_status(), ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
