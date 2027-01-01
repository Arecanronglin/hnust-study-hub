"""湖科大学习台 · 本地服务

FastAPI 后端：
- 学习通扫码登录 / 会话持久化
- 课程列表、任务点进度、章节目录
- 湖南科技大学官网公开资讯抓取
- 本地静态页面

默认地址：http://127.0.0.1:8792
"""

from __future__ import annotations

import asyncio
import json
import mimetypes
import os
import secrets
import subprocess
import sys
import time
import uuid
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import quote, urlsplit

import httpx
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles

import chaoxing as cx
import hnust as hn
import hnust_connect as hc
import yuketang as ykt
import zhihuishu as zhs
from dashboard import normalize_dashboard
from resource_catalog import inspect_catalog, resolve_resource
import personal_tasks as pt

# 本地 faster-whisper 模型（放到 D:\HNUSTStudyHub\models 下可跨项目复用；没装则走默认缓存/HTTP ASR）
NOTES_MODELS_DIR = Path(os.environ.get("HNUST_NOTES_MODELS", r"D:\HNUSTStudyHub\models"))
if NOTES_MODELS_DIR.is_dir() and not os.environ.get("NOTES_WHISPER_DIR"):
    os.environ["NOTES_WHISPER_DIR"] = str(NOTES_MODELS_DIR)
import notes  # noqa: E402

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
STATIC = ROOT / "static"
COVERS = STATIC / "covers"
RESOURCES = ROOT / "resources"
DEBUG_DIR = DATA / "debug"
SESSION_FILE = DATA / "session.json"
ZHS_SESSION_FILE = DATA / "zhs_session.json"
YKT_SESSION_FILE = DATA / "ykt_session.json"
AI_CONFIG_FILE = DATA / "ai_config.json"
GITHUB_CACHE_FILE = DATA / "github_cache.json"
DEMO_FILE = DATA / "demo.json"
PERSONAL_TASKS = DATA / "personal_tasks.json"
GITHUB_USER = "Arecanronglin"

for d in (DATA, STATIC, COVERS, DEBUG_DIR):
    d.mkdir(parents=True, exist_ok=True)

PORT = int(os.environ.get("PORT", "8792"))

state: dict[str, Any] = {
    "client": None,
    "logged_in": False,
    "user": None,
    "courses": [],
    "qr": None,
    "qr_lock": None,
    "hnust": None,
    "hnust_at": 0.0,
    "hnust_lock": None,
    "detail_cache": {},
    "session_epoch": 0,
    "dashboard_cache": None,
    "dashboard_lock": None,
    "last_error": "",
    # 知到（智慧树）
    "zhs_client": None,
    "zhs_logged_in": False,
    "zhs_user": None,
    "zhs_courses": [],
    "zhs_last_error": "",
    "zhs_qr": None,
    "zhs_lock": None,
    "zhs_detail_cache": {},
    # 雨课堂（App 扫码登录 + 课程列表）
    "ykt_client": None,
    "ykt_logged_in": False,
    "ykt_user": None,
    "ykt_courses": [],
    "ykt_host": "",
    "ykt_last_error": "",
    "ykt_qr": None,
    "ykt_lock": None,
    # 联系页：GitHub 主页 / 仓库（1 小时缓存）
    "github": None,
    "github_at": 0.0,
    "github_lock": None,
}


# ---------------------------------------------------------------------------
# 工具
# ---------------------------------------------------------------------------

def semester_label() -> str:
    now = datetime.now()
    y, m = now.year, now.month
    if m >= 8:
        return f"{y}-{y + 1} 学年 · 第一学期"
    if m == 1:
        return f"{y - 1}-{y} 学年 · 第一学期"
    return f"{y - 1}-{y} 学年 · 第二学期"


def public_course(c: dict[str, Any]) -> dict[str, Any]:
    """给前端的课程字段（去掉内部字段）。"""
    keys = ("id", "courseId", "clazzId", "cpi", "name", "teacher", "school", "date", "cover", "coverLocal", "href", "progress")
    return {k: c.get(k) for k in keys if k in c}


def courses_for_front() -> list[dict[str, Any]]:
    return [public_course(c) for c in state.get("courses", [])]


def _safe_id(v: str) -> str:
    return "".join(ch for ch in v if ch.isalnum() or ch in "-_")


async def cache_covers(courses: list[dict[str, Any]]) -> None:
    """把课程封面下载到本地，失败也不影响课程列表。"""
    client: httpx.AsyncClient = state["client"]
    sem = asyncio.Semaphore(4)

    async def one(c: dict[str, Any]) -> None:
        if c.get("coverLocal"):
            return
        url = c.get("cover") or ""
        if not url:
            return
        cid = _safe_id(str(c.get("courseId") or ""))
        if not cid:
            return
        existing = list(COVERS.glob(f"{cid}.*"))
        if existing:
            c["coverLocal"] = f"/covers/{existing[0].name}"
            return
        async with sem:
            try:
                r = await client.get(
                    url,
                    headers={"Referer": "https://i.chaoxing.com/", "User-Agent": cx.UA},
                    follow_redirects=True,
                )
                if r.status_code != 200 or not r.content:
                    return
                data = r.content
                if data[:8] == b"\x89PNG\r\n\x1a\n":
                    ext = ".png"
                elif data[:3] == b"\xff\xd8\xff":
                    ext = ".jpg"
                elif data[:4] == b"GIF8":
                    ext = ".gif"
                elif data[:4] == b"RIFF" and b"WEBP" in data[:16]:
                    ext = ".webp"
                else:
                    ext = ".jpg"
                fp = COVERS / f"{cid}{ext}"
                fp.write_bytes(data)
                c["coverLocal"] = f"/covers/{fp.name}"
            except Exception:
                return

    await asyncio.gather(*(one(c) for c in courses), return_exceptions=True)


# ---------------------------------------------------------------------------
# 会话
# ---------------------------------------------------------------------------

async def save_session() -> None:
    client: httpx.AsyncClient = state["client"]
    cookies = []
    for c in client.cookies.jar:
        cookies.append(
            {
                "name": c.name,
                "value": c.value,
                "domain": c.domain,
                "path": c.path or "/",
            }
        )
    payload = {
        "cookies": cookies,
        "savedAt": datetime.now().isoformat(timespec="seconds"),
        "user": state.get("user"),
    }
    tmp = SESSION_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(SESSION_FILE)


def drop_session() -> None:
    client = state.get("client")
    if client is not None:
        client.cookies.clear()
    state["logged_in"] = False
    state["user"] = None
    state["courses"] = []
    state["detail_cache"] = {}
    state["session_epoch"] += 1
    state["dashboard_cache"] = None
    try:
        SESSION_FILE.unlink(missing_ok=True)
    except Exception:
        pass


async def load_session() -> None:
    if not SESSION_FILE.exists():
        return
    try:
        payload = json.loads(SESSION_FILE.read_text(encoding="utf-8"))
        client: httpx.AsyncClient = state["client"]
        for c in payload.get("cookies", []):
            try:
                client.cookies.set(
                    c["name"], c["value"], domain=c.get("domain", ""), path=c.get("path", "/")
                )
            except Exception:
                continue
        ok = await refresh_after_login(save=False)
        if not ok:
            drop_session()
    except Exception:
        drop_session()


async def refresh_after_login(save: bool = True) -> bool:
    client: httpx.AsyncClient = state["client"]
    try:
        prof = await cx.fetch_profile(client)
        if not prof:
            return False
        cs = await cx.fetch_courses(client)
        if cs is None:
            return False
        jobs = await cx.fetch_job_info(client, cs)
        cx.attach_jobs(cs, jobs)
        await cache_covers(cs)
        state["session_epoch"] += 1
        state["detail_cache"] = {}
        state["dashboard_cache"] = None
        state["user"] = prof
        state["courses"] = cs
        state["logged_in"] = True
        state["last_error"] = ""
        if save:
            await save_session()
        return True
    except Exception as e:  # noqa: BLE001
        state["last_error"] = f"{type(e).__name__}: {e}"
        return False


# ---------------------------------------------------------------------------
# 知到（智慧树）会话
# ---------------------------------------------------------------------------

def _zhs_cookie_list() -> list[dict[str, str]]:
    client: httpx.AsyncClient = state["zhs_client"]
    return [
        {"name": c.name, "value": c.value, "domain": c.domain, "path": c.path or "/"}
        for c in client.cookies.jar
    ]


async def save_zhs_session() -> None:
    payload = {
        "cookies": _zhs_cookie_list(),
        "savedAt": datetime.now().isoformat(timespec="seconds"),
        "user": state.get("zhs_user"),
    }
    tmp = ZHS_SESSION_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(ZHS_SESSION_FILE)


def _drop_zhs_session(delete_file: bool = True) -> None:
    client = state.get("zhs_client")
    if client is not None:
        client.cookies.clear()
    state["zhs_logged_in"] = False
    state["zhs_user"] = None
    state["zhs_courses"] = []
    state["zhs_detail_cache"] = {}
    state["zhs_qr"] = None
    if delete_file:
        try:
            ZHS_SESSION_FILE.unlink(missing_ok=True)
        except Exception:
            pass


async def refresh_zhs(save: bool = True) -> bool:
    client: httpx.AsyncClient = state["zhs_client"]
    try:
        courses = await zhs.fetch_courses(client)
        state["zhs_courses"] = courses
        state["zhs_logged_in"] = True
        state["zhs_last_error"] = ""
        if not state.get("zhs_user"):
            state["zhs_user"] = zhs.parse_user(client)
        if save:
            await save_zhs_session()
        return True
    except zhs.ZhsAuthError:
        _drop_zhs_session(delete_file=True)
        state["zhs_last_error"] = "知到登录已过期，请重新扫码"
        return False
    except Exception as e:  # noqa: BLE001
        state["zhs_last_error"] = f"读取知到课程失败：{type(e).__name__}: {str(e)[:140]}"
        # 已经拿到身份但课程接口异常时，仍保留已连接状态，页面上展示错误并可重试
        if state.get("zhs_user"):
            state["zhs_logged_in"] = True
        return False


async def load_zhs_session() -> None:
    if not ZHS_SESSION_FILE.exists():
        return
    try:
        payload = json.loads(ZHS_SESSION_FILE.read_text(encoding="utf-8"))
        client: httpx.AsyncClient = state["zhs_client"]
        for c in payload.get("cookies", []):
            try:
                client.cookies.set(c["name"], c["value"], domain=c.get("domain", ""), path=c.get("path", "/"))
            except Exception:
                continue
        state["zhs_user"] = payload.get("user")
        state["zhs_logged_in"] = bool(payload.get("user"))
        await refresh_zhs(save=False)
    except Exception:
        _drop_zhs_session(delete_file=False)


def zhs_public_state() -> dict[str, Any]:
    return {
        "loggedIn": bool(state.get("zhs_logged_in")),
        "user": state.get("zhs_user"),
        "courses": state.get("zhs_courses", []) if state.get("zhs_logged_in") else [],
        "lastError": state.get("zhs_last_error") or "",
    }


# ---------------------------------------------------------------------------
# AI 模型 API 设置（用户自备 key，兼容 OpenAI /chat/completions 的服务）
# ---------------------------------------------------------------------------

AI_DEFAULTS = {
    "provider": "deepseek",
    "baseUrl": "https://api.deepseek.com/v1",
    "model": "deepseek-chat",
}


class AiError(Exception):
    pass


def load_ai_config() -> dict:
    try:
        d = json.loads(AI_CONFIG_FILE.read_text(encoding="utf-8"))
        return d if isinstance(d, dict) else {}
    except Exception:
        return {}


def ai_public_config() -> dict:
    c = load_ai_config()
    key = str(c.get("apiKey") or "")
    hint = (key[:3] + "…" + key[-4:]) if len(key) >= 10 else ("已保存" if key else "")
    return {
        "provider": c.get("provider") or AI_DEFAULTS["provider"],
        "baseUrl": c.get("baseUrl") or AI_DEFAULTS["baseUrl"],
        "model": c.get("model") or AI_DEFAULTS["model"],
        "hasKey": bool(key),
        "keyHint": hint,
        "updatedAt": c.get("updatedAt") or "",
    }


async def ai_chat_call(messages: list[dict[str, str]], temperature: float = 0.5, max_tokens: int = 1200, timeout: int = 90) -> dict:
    cfg = load_ai_config()
    base = str(cfg.get("baseUrl") or "").strip().rstrip("/")
    model = str(cfg.get("model") or "").strip()
    key = str(cfg.get("apiKey") or "").strip()
    if not base or not model:
        raise AiError("还没有设置模型 API：请先填写 Base URL 和模型名")
    if not base.startswith(("http://", "https://")):
        raise AiError("Base URL 需要以 http:// 或 https:// 开头")
    url = base + "/chat/completions"
    headers = {"Content-Type": "application/json", "Accept": "application/json"}
    if key:
        headers["Authorization"] = "Bearer " + key
    payload = {
        "model": model,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
        "stream": False,
    }
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(timeout, connect=15)) as client:
            r = await client.post(url, headers=headers, json=payload)
    except Exception as e:  # noqa: BLE001
        raise AiError(f"请求模型 API 失败：{type(e).__name__} {str(e)[:140]}")
    text = r.text
    try:
        j = r.json()
    except Exception:
        j = None
    if r.status_code >= 400:
        msg = ""
        if isinstance(j, dict):
            e = j.get("error")
            if isinstance(e, dict):
                msg = str(e.get("message") or e.get("code") or "")
            elif e:
                msg = str(e)
            msg = msg or str(j.get("message") or j.get("msg") or "")
        raise AiError(f"模型 API 返回 HTTP {r.status_code}：{(msg or text[:220])[:240]}")
    if not isinstance(j, dict):
        raise AiError(f"模型 API 返回的不是 JSON：{text[:160]}")
    try:
        m = j["choices"][0]["message"]
        content = m.get("content")
        if isinstance(content, list):
            content = "".join((x.get("text") or "") for x in content if isinstance(x, dict))
        return {"content": str(content or "").strip(), "model": j.get("model") or model, "usage": j.get("usage") or {}}
    except Exception:
        raise AiError(f"模型 API 返回格式不识别：{str(j)[:220]}")


# ---------------------------------------------------------------------------
# 联系页 · GitHub 主页（1 小时缓存）
# ---------------------------------------------------------------------------

_GITHUB_FALLBACK = {
    "login": GITHUB_USER,
    "name": "Ronglin_Are",
    "avatar": "https://avatars.githubusercontent.com/u/311273700?v=4",
    "html_url": f"https://github.com/{GITHUB_USER}",
    "public_repos": 4,
    "followers": 0,
    "created_at": "2026-07-31T04:34:11Z",
}


def _norm_github(profile: dict) -> dict:
    return {
        "login": str(profile.get("login") or GITHUB_USER),
        "name": str(profile.get("name") or "Ronglin_Are"),
        "avatar": str(profile.get("avatar_url") or ""),
        "html_url": str(profile.get("html_url") or f"https://github.com/{GITHUB_USER}"),
        "public_repos": int(profile.get("public_repos") or 0),
        "followers": int(profile.get("followers") or 0),
        "created_at": str(profile.get("created_at") or ""),
    }


async def fetch_github(force: bool = False) -> dict:
    now = time.time()
    if not force and state.get("github") and now - state.get("github_at", 0.0) < 3600:
        return state["github"]
    async with state["github_lock"]:
        if not force and state.get("github") and time.time() - state.get("github_at", 0.0) < 3600:
            return state["github"]
        try:
            headers = {"User-Agent": "hnust-study-hub", "Accept": "application/vnd.github+json"}
            # 只读公开资料；本机 Python 的 CA 链对 api.github.com 校验不稳定，这里不做证书校验（不发送任何凭据）
            async with httpx.AsyncClient(timeout=httpx.Timeout(20.0, connect=8.0), headers=headers, follow_redirects=True, verify=False) as cli:
                pr = await cli.get(f"https://api.github.com/users/{GITHUB_USER}")
                pr.raise_for_status()
                profile = pr.json()
            data = _norm_github(profile if isinstance(profile, dict) else {})
            state["github"] = data
            state["github_at"] = time.time()
            try:
                GITHUB_CACHE_FILE.write_text(
                    json.dumps({"at": state["github_at"], "data": data}, ensure_ascii=False, indent=1),
                    encoding="utf-8",
                )
            except Exception:
                pass
            return data
        except Exception:
            try:
                c = json.loads(GITHUB_CACHE_FILE.read_text(encoding="utf-8"))
                if isinstance(c.get("data"), dict):
                    state["github"] = c["data"]
                    state["github_at"] = float(c.get("at") or 0)
                    return state["github"]
            except Exception:
                pass
            return dict(_GITHUB_FALLBACK)


# ---------------------------------------------------------------------------
# 雨课堂会话
# ---------------------------------------------------------------------------

def ykt_public_state() -> dict[str, Any]:
    return {
        "loggedIn": bool(state.get("ykt_logged_in")),
        "user": state.get("ykt_user"),
        "courses": state.get("ykt_courses", []) if state.get("ykt_logged_in") else [],
        "host": state.get("ykt_host") or "",
        "lastError": state.get("ykt_last_error") or "",
    }


async def save_ykt_session() -> None:
    client: httpx.AsyncClient = state["ykt_client"]
    payload = {
        "cookies": ykt.cookie_list(client),
        "host": state.get("ykt_host") or ykt.current_host(client),
        "user": state.get("ykt_user"),
        "savedAt": datetime.now().isoformat(timespec="seconds"),
    }
    tmp = YKT_SESSION_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(YKT_SESSION_FILE)


def _drop_ykt_session(delete_file: bool = True) -> None:
    client = state.get("ykt_client")
    if client is not None:
        try:
            client.cookies.clear()
            for attr in ("_ykt_user", "_ykt_host", "_ykt_qr_started", "_ykt_qr_token"):
                try:
                    delattr(client, attr)
                except AttributeError:
                    pass
        except Exception:
            pass
    state["ykt_logged_in"] = False
    state["ykt_user"] = None
    state["ykt_courses"] = []
    state["ykt_host"] = ""
    state["ykt_qr"] = None
    if delete_file:
        try:
            YKT_SESSION_FILE.unlink(missing_ok=True)
        except Exception:
            pass


async def refresh_ykt(save: bool = True) -> bool:
    client: httpx.AsyncClient = state["ykt_client"]
    try:
        courses = await ykt.fetch_courses(client)
        state["ykt_courses"] = courses
        state["ykt_logged_in"] = True
        state["ykt_last_error"] = ""
        state["ykt_host"] = ykt.current_host(client)
        if not state.get("ykt_user"):
            state["ykt_user"] = ykt.parse_user(client)
        if save:
            await save_ykt_session()
        return True
    except ykt.YktAuthError:
        _drop_ykt_session(delete_file=True)
        state["ykt_last_error"] = "雨课堂登录已过期，请重新扫码"
        return False
    except Exception as e:  # noqa: BLE001
        state["ykt_last_error"] = f"读取雨课堂课程失败：{type(e).__name__}: {str(e)[:140]}"
        if state.get("ykt_user"):
            state["ykt_logged_in"] = True
        return False


async def load_ykt_session() -> None:
    if not YKT_SESSION_FILE.exists():
        return
    try:
        payload = json.loads(YKT_SESSION_FILE.read_text(encoding="utf-8"))
        client: httpx.AsyncClient = state["ykt_client"]
        host = str(payload.get("host") or "")
        if host:
            ykt.set_host(client, host)
            state["ykt_host"] = host
        for c in payload.get("cookies", []):
            try:
                client.cookies.set(c["name"], c["value"], domain=c.get("domain", ""), path=c.get("path", "/"))
            except Exception:
                continue
        state["ykt_user"] = payload.get("user")
        state["ykt_logged_in"] = bool(payload.get("user"))
        await refresh_ykt(save=False)
    except Exception:
        _drop_ykt_session(delete_file=False)


# ---------------------------------------------------------------------------
# 湖南科大资讯
# ---------------------------------------------------------------------------

async def ensure_hnust(force: bool = False) -> dict[str, Any]:
    async with state["hnust_lock"]:
        if (
            not force
            and state.get("hnust")
            and time.time() - state.get("hnust_at", 0) < (120 if state["hnust"].get("stale") else 1800)
        ):
            return state["hnust"]
        try:
            data = await hn.fetch_hnust()
        except Exception:
            data = state.get("hnust") or hn.load_cache() or {
                "intro": hn.INTRO,
                "motto": hn.MOTTO,
                "links": hn.LINKS,
                "services": hn.SERVICES_FALLBACK,
                "news": [],
                "notices": [],
                "lectures": [],
                "jwcNotices": [],
                "updatedAt": "",
                "ok": False,
            }
        state["hnust"] = data
        state["hnust_at"] = time.time()
        return data


# ---------------------------------------------------------------------------
# 应用生命周期
# ---------------------------------------------------------------------------

@asynccontextmanager
async def lifespan(app: FastAPI):
    state["client"] = cx.new_client()
    state["qr_lock"] = asyncio.Lock()
    state["dashboard_lock"] = asyncio.Lock()
    state["hnust_lock"] = asyncio.Lock()
    state["zhs_client"] = zhs.new_client()
    state["zhs_lock"] = asyncio.Lock()
    state["ykt_client"] = ykt.new_client()
    state["ykt_lock"] = asyncio.Lock()
    state["github_lock"] = asyncio.Lock()
    cached = hn.load_cache()
    if cached:
        state["hnust"] = cached
        state["hnust_at"] = 0.0
    await load_session()
    await load_zhs_session()
    await load_ykt_session()
    warm = asyncio.create_task(ensure_hnust())
    try:
        yield
    finally:
        warm.cancel()
        try:
            await state["client"].aclose()
        except Exception:
            pass
        try:
            await state["zhs_client"].aclose()
        except Exception:
            pass
        try:
            await state["ykt_client"].aclose()
        except Exception:
            pass


app = FastAPI(title="湖科大学习台", lifespan=lifespan)

# 只允许学习通 / 知到页面上的用户脚本调用本机 AI 提示接口（不开放给任意网站）
HINT_ORIGINS = [
    "https://mooc1.chaoxing.com",
    "https://mooc1-1.chaoxing.com",
    "https://mooc1-2.chaoxing.com",
    "https://mooc2-ans.chaoxing.com",
    "https://studyvideoh5.zhihuishu.com",
    "https://studyh5.zhihuishu.com",
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=HINT_ORIGINS,
    allow_methods=["POST", "OPTIONS"],
    allow_headers=["Content-Type", "Accept"],
    allow_credentials=False,
)


@app.middleware("http")
async def local_origin_guard(request: Request, call_next):
    # This is a single-user local service. Block untrusted Host and cross-origin
    # requests to account data/configuration; keep the existing userscript hint route.
    loopback = {"127.0.0.1", "localhost", "::1"}
    try:
        host = request.url.hostname
        if host not in loopback:
            return JSONResponse({"ok": False, "error": "只允许本机访问"}, status_code=403)
        origin = request.headers.get("origin")
        hint = request.url.path == "/api/ai/hint" and request.method in {"POST", "OPTIONS"}
        same_origin = not origin or (
            urlsplit(origin).scheme == request.url.scheme and
            urlsplit(origin).netloc == request.url.netloc
        )
        if not same_origin:
            if not (hint and (origin in HINT_ORIGINS or (origin or "").startswith(("chrome-extension://", "moz-extension://")))):
                return JSONResponse({"ok": False, "error": "不允许跨站访问本机数据"}, status_code=403)
        if request.url.path.startswith("/api/") and request.headers.get("sec-fetch-site") == "cross-site" and not hint:
            return JSONResponse({"ok": False, "error": "不允许跨站访问本机数据"}, status_code=403)
    except ValueError:
        return JSONResponse({"ok": False, "error": "无效请求来源"}, status_code=403)
    return await call_next(request)


@app.middleware("http")
async def no_cache(request: Request, call_next):
    response = await call_next(request)
    if request.url.path.startswith("/api") or request.url.path == "/":
        response.headers["Cache-Control"] = "no-store"
    return response


# ---------------------------------------------------------------------------
# 页面与静态资源
# ---------------------------------------------------------------------------

@app.get("/")
async def index():
    return FileResponse(STATIC / "index.html", headers={"Cache-Control": "no-store"})


@app.get("/favicon.ico")
async def favicon():
    return FileResponse(STATIC / "img" / "hnust-logo.svg")


@app.get("/static/hnust-study-autoplay.user.js")
async def player_userscript():
    # The namespace is stable across updates. Only the local AI endpoint follows PORT.
    script = (STATIC / "hnust-study-autoplay.user.js").read_text(encoding="utf-8")
    script = script.replace(
        "http://127.0.0.1:8792/api/ai/hint",
        f"http://127.0.0.1:{PORT}/api/ai/hint",
    )
    return Response(script, media_type="application/javascript", headers={"Cache-Control": "no-store"})


app.mount("/static", StaticFiles(directory=str(STATIC)), name="static")


@app.get("/covers/{filename}")
async def cover_file(filename: str):
    name = Path(filename).name
    fp = COVERS / name
    if not fp.exists():
        return JSONResponse({"error": "not found"}, status_code=404)
    return FileResponse(fp, headers={"Cache-Control": "public, max-age=86400"})


@app.get("/resources/{relpath:path}")
async def resource_file(relpath: str):
    """本机学习资料（resources/pku/…，不进 git）：PDF / 图片 / 文本在线预览，其它附件下载。"""
    fp = resolve_resource(RESOURCES, relpath)
    if fp is None:
        return JSONResponse({"error": "not found"}, status_code=404)
    mt = mimetypes.guess_type(fp.name)[0] or "application/octet-stream"
    # Never execute imported HTML/SVG or other active content in the app origin.
    inline = mt in {"application/pdf", "image/png", "image/jpeg", "image/gif",
                    "image/webp", "image/bmp", "text/plain", "text/markdown",
                    "video/mp4", "audio/mpeg", "audio/wav"}
    return FileResponse(
        fp,
        media_type=mt,
        headers={
            "Content-Disposition": f"{'inline' if inline else 'attachment'}; filename*=UTF-8''{quote(fp.name)}",
            "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff",
        },
    )


# ---------------------------------------------------------------------------
# API
# ---------------------------------------------------------------------------


@app.get("/api/resources/status")
async def api_resource_status():
    try:
        return await asyncio.to_thread(inspect_catalog, STATIC / "pkudata.js", RESOURCES)
    except (OSError, ValueError, KeyError, TypeError, IndexError):
        return {"ok": False, "error": "资料清单读取失败，请检查程序文件。"}


@app.get("/api/personal-tasks")
async def api_personal_tasks():
    try:
        return {"ok": True, "items": pt.read_tasks(PERSONAL_TASKS)}
    except pt.TaskError as exc:
        return {"ok": False, "error": str(exc)}


@app.post("/api/personal-tasks")
async def api_add_personal_task(request: Request):
    try:
        payload = await request.json()
        return {"ok": True, "item": pt.create_task(PERSONAL_TASKS, payload)}
    except (pt.TaskError, ValueError) as exc:
        return {"ok": False, "error": str(exc) if isinstance(exc, pt.TaskError) else "请求格式无效"}


@app.post("/api/personal-tasks/{task_id}/status")
async def api_update_personal_task(task_id: str, request: Request):
    try:
        payload = await request.json()
        if not isinstance(payload, dict):
            raise pt.TaskError("请求格式无效")
        return {"ok": True, "item": pt.update_task(PERSONAL_TASKS, task_id, payload.get("done"))}
    except (pt.TaskError, ValueError) as exc:
        return {"ok": False, "error": str(exc) if isinstance(exc, pt.TaskError) else "请求格式无效"}


@app.delete("/api/personal-tasks/{task_id}")
async def api_delete_personal_task(task_id: str):
    try:
        pt.delete_task(PERSONAL_TASKS, task_id)
        return {"ok": True}
    except pt.TaskError as exc:
        return {"ok": False, "error": str(exc)}


@app.get("/api/state")
async def api_state():
    return {
        "ok": True,
        "loggedIn": bool(state.get("logged_in")),
        "user": state.get("user"),
        "courses": courses_for_front() if state.get("logged_in") else [],
        "semester": semester_label(),
        "lastError": state.get("last_error") or "",
        "zhs": zhs_public_state(),
        "ykt": ykt_public_state(),
        "serverTime": datetime.now().strftime("%Y-%m-%d %H:%M"),
    }


@app.get("/api/hnust")
async def api_hnust(force: int = 0):
    data = await ensure_hnust(force=bool(force))
    return {"ok": True, **data}


# ---------------------------------------------------------------------------
# 湖科大校内系统 · 统一认证会话（独立 Edge 登录一次 → 本机会话）
# ---------------------------------------------------------------------------

@app.get("/api/hnust/connect/status")
async def api_hnust_connect_status():
    return {"ok": True, **hc.public_status()}


@app.post("/api/hnust/connect")
async def api_hnust_connect():
    st = hc.public_status()
    if st.get("state") == "running":
        return {"ok": True, **st}
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0
    hc._write_status("running", "正在打开独立 Edge 登录窗口…")
    try:
        subprocess.Popen(
            [sys.executable, str(ROOT / "hnust_connect.py"), "connect", "--timeout", "300"],
            cwd=str(ROOT),
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=flags,
        )
    except Exception as e:  # noqa: BLE001
        hc._write_status("error", f"启动登录窗口失败：{type(e).__name__}: {str(e)[:120]}")
        return {"ok": False, "state": "error", "message": f"启动登录窗口失败：{e}"}
    await asyncio.sleep(0.3)
    return {"ok": True, **hc.public_status()}


@app.post("/api/hnust/disconnect")
async def api_hnust_disconnect():
    hc.clear_session()
    return {"ok": True, **hc.public_status()}


@app.get("/api/hnust/portal")
async def api_hnust_portal():
    try:
        return await hc.fetch_portal()
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "error": f"读取门户数据失败：{type(e).__name__}: {str(e)[:120]}"}


@app.post("/api/qr/new")
async def api_qr_new(force: bool = False):
    async with state["qr_lock"]:
        qr_old = state.get("qr")
        now = time.time()
        # 多个标签页打开同一页面时复用同一张二维码，避免互相把对方的码顶失效
        if (
            not force
            and qr_old
            and qr_old.get("image")
            and not qr_old.get("done")
            and not qr_old.get("invalid")
            and now - qr_old.get("created", 0) < 120
        ):
            return {
                "ok": True,
                "id": qr_old["id"],
                "image": qr_old["image"],
                "ttl": 200,
                "reused": True,
            }
        client: httpx.AsyncClient = state["client"]
        try:
            qr = await cx.start_qr(client)
        except Exception as e:  # noqa: BLE001
            return JSONResponse(
                {"ok": False, "error": f"获取二维码失败：{type(e).__name__} {str(e)[:100]}"},
                status_code=502,
            )
        # 拿到二维码意味着旧会话已清空
        state["logged_in"] = False
        state["user"] = None
        state["courses"] = []
        state["detail_cache"] = {}
        token = secrets.token_hex(8)
        state["qr"] = {
            "id": token,
            "uuid": qr["uuid"],
            "enc": qr["enc"],
            "image": qr["image"],
            "created": time.time(),
            "done": False,
            "result": None,
        }
        return {"ok": True, "id": token, "image": qr["image"], "ttl": 200}


@app.get("/api/qr/status")
async def api_qr_status(id: str = ""):
    qr = state.get("qr")
    if not qr or not id or qr.get("id") != id:
        return {"ok": False, "status": "expired", "message": "二维码已失效，请刷新"}
    if qr.get("done") and qr.get("result"):
        return {"ok": True, "status": "success", **qr["result"]}
    if time.time() - qr.get("created", 0) > 240:
        return {"ok": True, "status": "expired", "message": "二维码已过期，请刷新"}

    async with state["qr_lock"]:
        qr = state.get("qr")
        if not qr or qr.get("id") != id:
            return {"ok": False, "status": "expired", "message": "二维码已失效，请刷新"}
        if qr.get("done") and qr.get("result"):
            return {"ok": True, "status": "success", **qr["result"]}
        try:
            data = await cx.poll_qr(state["client"], qr["uuid"], qr["enc"])
        except Exception as e:  # noqa: BLE001
            return {"ok": True, "status": "waiting", "mes": "等待扫码", "detail": str(e)[:80]}

        mes = str(data.get("mes") or "")
        if data.get("status") is True:
            # 扫码确认后，跟浏览器一样走一遍跳转页，让服务端补齐 vc3/_uid/fid Cookie
            try:
                await cx.complete_login(state["client"])
            except Exception:
                pass
            ok = await refresh_after_login(save=True)
            if ok:
                qr["done"] = True
                qr["result"] = {
                    "loggedIn": True,
                    "user": state.get("user"),
                    "courses": courses_for_front(),
                }
                return {"ok": True, "status": "success", **qr["result"]}
            return {
                "ok": False,
                "status": "error",
                "message": "扫码成功，但读取学习通个人信息/课程失败，请刷新二维码重试",
                "detail": state.get("last_error", ""),
            }
        if any(k in mes for k in ("失效", "过期", "取消")):
            qr["invalid"] = True
            return {"ok": True, "status": "expired", "mes": mes, "message": "二维码已失效，请刷新"}
        if any(k in mes for k in ("已扫", "确认", "手机")):
            return {"ok": True, "status": "waiting", "mes": mes, "scanned": True}
        return {"ok": True, "status": "waiting", "mes": mes or "等待扫码", "type": data.get("type")}


@app.post("/api/logout")
async def api_logout():
    async with state["qr_lock"]:
        drop_session()
        state["qr"] = None
    return {"ok": True}


@app.get("/api/course/{course_id}/{clazz_id}")
async def api_course(course_id: str, clazz_id: str, force: bool = False):
    if not state.get("logged_in"):
        return {"ok": False, "needLogin": True, "error": "还没有登录学习通，请先扫码登录"}
    key = f"{course_id}_{clazz_id}"
    course = next(
        (
            c
            for c in state.get("courses", [])
            if str(c.get("courseId")) == course_id and str(c.get("clazzId")) == clazz_id
        ),
        None,
    )
    if not course:
        return {"ok": False, "error": "课程不存在，可能已退课或列表已更新"}
    cached = state["detail_cache"].get(key)
    if not force and cached and time.time() - cached["at"] < 300:
        return {"ok": True, **cached["data"]}

    epoch = state["session_epoch"]
    data = await cx.fetch_course_detail(
        state["client"], course, debug_dir=str(DEBUG_DIR)
    )
    if epoch != state["session_epoch"]:
        return {"ok": False, "needLogin": True, "error": "会话已改变，请重新读取课程。"}
    # 章节的默认链接：带上课程当前 enc；若没有 enc，就退回课程页
    if data.get("ok"):
        if not data.get("openUrl"):
            data["openUrl"] = course.get("href") or ""
        state["detail_cache"][key] = {"at": time.time(), "data": data}
    return {"ok": bool(data.get("ok")), **data}


# ---------------------------------------------------------------------------
# 知到（智慧树）API
# ---------------------------------------------------------------------------

@app.post("/api/zhs/qr/new")
async def api_zhs_qr_new(force: bool = False):
    async with state["zhs_lock"]:
        qr_old = state.get("zhs_qr")
        now = time.time()
        if (
            not force
            and qr_old
            and qr_old.get("image")
            and not qr_old.get("done")
            and not qr_old.get("invalid")
            and now - qr_old.get("created", 0) < 120
        ):
            return {"ok": True, "id": qr_old["id"], "image": qr_old["image"], "ttl": 240, "reused": True}
        try:
            qr = await zhs.start_qr(state["zhs_client"])
        except Exception as e:  # noqa: BLE001
            return JSONResponse(
                {"ok": False, "error": f"获取知到二维码失败：{type(e).__name__} {str(e)[:100]}"},
                status_code=502,
            )
        # 新二维码 = 重新登录知到；清掉旧状态（但不要清掉刚建立二维码会话的 cookies）
        try:
            ZHS_SESSION_FILE.unlink(missing_ok=True)
        except Exception:
            pass
        state["zhs_logged_in"] = False
        state["zhs_user"] = None
        state["zhs_courses"] = []
        state["zhs_detail_cache"] = {}
        token = secrets.token_hex(8)
        state["zhs_qr"] = {
            "id": token,
            "qr_token": qr["token"],
            "image": qr["image"],
            "created": time.time(),
            "done": False,
            "result": None,
        }
        return {"ok": True, "id": token, "image": qr["image"], "ttl": 240}


@app.get("/api/zhs/qr/status")
async def api_zhs_qr_status(id: str = ""):
    qr = state.get("zhs_qr")
    if not qr or not id or qr.get("id") != id:
        return {"ok": False, "status": "expired", "message": "二维码已失效，请刷新"}
    if qr.get("done") and qr.get("result"):
        return {"ok": True, "status": "success", **qr["result"]}
    if time.time() - qr.get("created", 0) > 300:
        qr["invalid"] = True
        return {"ok": True, "status": "expired", "message": "二维码已过期，请刷新"}

    async with state["zhs_lock"]:
        qr = state.get("zhs_qr")
        if not qr or qr.get("id") != id:
            return {"ok": False, "status": "expired", "message": "二维码已失效，请刷新"}
        if qr.get("done") and qr.get("result"):
            return {"ok": True, "status": "success", **qr["result"]}
        try:
            data = await zhs.poll_qr(state["zhs_client"], qr["qr_token"])
        except Exception as e:  # noqa: BLE001
            return {"ok": True, "status": "waiting", "message": "等待扫码", "detail": str(e)[:80]}
        try:
            st = int(data.get("status"))
        except Exception:
            st = -1
        if st == 1:
            once = str(data.get("oncePassword") or "")
            try:
                prof = await zhs.exchange_login(state["zhs_client"], once)
            except Exception as e:  # noqa: BLE001
                qr["invalid"] = True
                return {
                    "ok": False,
                    "status": "error",
                    "message": f"知到扫码已确认，但换取登录态失败：{type(e).__name__} {str(e)[:100]}",
                }
            state["zhs_user"] = prof
            state["zhs_logged_in"] = True
            state["zhs_last_error"] = ""
            await save_zhs_session()
            ok = await refresh_zhs(save=True)
            if not ok and not state.get("zhs_logged_in"):
                qr["invalid"] = True
                return {
                    "ok": False,
                    "status": "error",
                    "message": "知到确认成功，但读取个人信息/课程失败，请刷新重试",
                    "detail": state.get("zhs_last_error") or "",
                }
            result = {
                "loggedIn": True,
                "user": state.get("zhs_user"),
                "courses": zhs_public_state()["courses"],
                "lastError": state.get("zhs_last_error") or "",
            }
            qr["done"] = True
            qr["result"] = result
            return {"ok": True, "status": "success", **result}
        if st == 0:
            return {"ok": True, "status": "scanned", "message": "已扫码，请在知到 App 上确认登录"}
        if st in (2, 3):
            qr["invalid"] = True
            return {"ok": True, "status": "expired", "message": "二维码已失效，请刷新", "mes": str(data.get("msg") or "")}
        return {"ok": True, "status": "waiting", "message": "请用知到 App 扫一扫"}


@app.post("/api/zhs/logout")
async def api_zhs_logout():
    async with state["zhs_lock"]:
        _drop_zhs_session(delete_file=True)
        state["zhs_last_error"] = ""
    return {"ok": True}


@app.post("/api/zhs/refresh")
async def api_zhs_refresh():
    if not state.get("zhs_logged_in"):
        return {"ok": False, "needLogin": True, "error": "还没有连接知到"}
    ok = await refresh_zhs(save=True)
    return {"ok": ok, **zhs_public_state()}


@app.get("/api/zhs/course/{course_id}")
async def api_zhs_course(course_id: str):
    if not state.get("zhs_logged_in"):
        return {"ok": False, "needLogin": True, "error": "还没有连接知到，请先扫码登录知到"}
    course = next((c for c in state.get("zhs_courses", []) if str(c.get("id")) == course_id), None)
    if not course:
        return {"ok": False, "error": "知到课程不存在，可能已退课或列表已更新"}
    cached = state["zhs_detail_cache"].get(course_id)
    if cached and time.time() - cached["at"] < 300:
        return {"ok": True, **cached["data"]}
    try:
        data = await zhs.fetch_course_detail(state["zhs_client"], course, debug_dir=str(DEBUG_DIR))
    except zhs.ZhsAuthError:
        _drop_zhs_session(delete_file=True)
        return {"ok": False, "needLogin": True, "error": "知到登录已过期，请重新扫码登录"}
    if data.get("ok"):
        state["zhs_detail_cache"][course_id] = {"at": time.time(), "data": data}
    return {"ok": bool(data.get("ok")), **data}


# ---------------------------------------------------------------------------
# 雨课堂（智慧教学工具）API：App 扫码登录 + 课程列表（只读）
# ---------------------------------------------------------------------------

@app.post("/api/ykt/qr/new")
async def api_ykt_qr_new(force: bool = False):
    async with state["ykt_lock"]:
        qr_old = state.get("ykt_qr")
        now = time.time()
        if (
            not force
            and qr_old
            and qr_old.get("image")
            and not qr_old.get("done")
            and not qr_old.get("invalid")
            and now - qr_old.get("created", 0) < 200
        ):
            return {"ok": True, "id": qr_old["id"], "image": qr_old["image"], "expiresIn": qr_old.get("expiresIn", 280), "reused": True}
        try:
            qr = await ykt.start_qr(state["ykt_client"])
        except Exception as e:  # noqa: BLE001
            return JSONResponse(
                {"ok": False, "error": f"获取雨课堂二维码失败：{type(e).__name__} {str(e)[:120]}"},
                status_code=502,
            )
        try:
            YKT_SESSION_FILE.unlink(missing_ok=True)
        except Exception:
            pass
        state["ykt_logged_in"] = False
        state["ykt_user"] = None
        state["ykt_courses"] = []
        state["ykt_last_error"] = ""
        token = secrets.token_hex(8)
        img = qr.get("image") or qr.get("qrImage") or ""
        state["ykt_qr"] = {
            "id": token,
            "qr_token": qr["token"],
            "host": qr.get("host") or "hnust.yuketang.cn",
            "image": img,
            "created": time.time(),
            "expiresIn": int(qr.get("expiresIn") or 280),
            "done": False,
            "result": None,
        }
        return {"ok": True, "id": token, "image": img, "expiresIn": int(qr.get("expiresIn") or 280), "host": qr.get("host") or ""}


@app.get("/api/ykt/qr/status")
async def api_ykt_qr_status(id: str = ""):
    qr = state.get("ykt_qr")
    if not qr or not id or qr.get("id") != id:
        return {"ok": False, "status": "expired", "message": "二维码已失效，请刷新"}
    if qr.get("done") and qr.get("result"):
        return {"ok": True, "status": "success", **qr["result"]}
    if time.time() - qr.get("created", 0) > int(qr.get("expiresIn") or 280) + 5:
        qr["invalid"] = True
        return {"ok": True, "status": "expired", "message": "二维码已过期，请刷新"}
    async with state["ykt_lock"]:
        qr = state.get("ykt_qr")
        if not qr or qr.get("id") != id:
            return {"ok": False, "status": "expired", "message": "二维码已失效，请刷新"}
        if qr.get("done") and qr.get("result"):
            return {"ok": True, "status": "success", **qr["result"]}
        try:
            res = await ykt.poll_qr(state["ykt_client"], qr["qr_token"], timeout=7.0, host=qr.get("host"))
        except Exception as e:  # noqa: BLE001
            return {"ok": True, "status": "waiting", "message": "等待使用雨课堂 App 扫码", "detail": str(e)[:80]}
        st = str(res.get("status") or "")
        if st == "success":
            state["ykt_user"] = res.get("user") or ykt.parse_user(state["ykt_client"])
            state["ykt_host"] = ykt.current_host(state["ykt_client"])
            state["ykt_logged_in"] = True
            state["ykt_last_error"] = ""
            await save_ykt_session()
            ok = await refresh_ykt(save=True)
            if not ok and not state.get("ykt_logged_in"):
                qr["invalid"] = True
                return {"ok": False, "status": "error", "message": "雨课堂登录确认成功，但读取课程失败，请刷新重试", "detail": state.get("ykt_last_error") or ""}
            result = {
                "loggedIn": True,
                "user": state.get("ykt_user"),
                "courses": ykt_public_state()["courses"],
                "host": state.get("ykt_host") or "",
                "lastError": state.get("ykt_last_error") or "",
            }
            qr["done"] = True
            qr["result"] = result
            return {"ok": True, "status": "success", **result}
        if st == "totp-required":
            qr["invalid"] = True
            return {"ok": False, "status": "totp", "message": res.get("message") or "雨课堂要求动态码验证，请到官方网页完成", "flow": res.get("flow") or ""}
        if st == "expired":
            qr["invalid"] = True
            return {"ok": True, "status": "expired", "message": res.get("message") or "二维码已过期，请刷新"}
        if st == "scanned":
            return {"ok": True, "status": "scanned", "message": res.get("message") or "已扫码确认，正在建立雨课堂登录态…"}
        if st == "waiting":
            return {"ok": True, "status": "waiting", "message": res.get("message") or "等待使用雨课堂 App 扫码"}
        return {"ok": True, "status": "waiting", "message": res.get("message") or "等待扫码", "detail": str(res.get("code") or "")}


@app.post("/api/ykt/logout")
async def api_ykt_logout():
    async with state["ykt_lock"]:
        _drop_ykt_session(delete_file=True)
        state["ykt_last_error"] = ""
    return {"ok": True}


@app.post("/api/ykt/refresh")
async def api_ykt_refresh():
    if not state.get("ykt_logged_in"):
        return {"ok": False, "needLogin": True, "error": "还没有连接雨课堂"}
    ok = await refresh_ykt(save=True)
    return {"ok": ok, **ykt_public_state()}


# ---------------------------------------------------------------------------
# 学习通课程扩展：资料 / 作业 / 考试 / 通知（只读）
# ---------------------------------------------------------------------------

def _find_course(course_id: str, clazz_id: str) -> dict | None:
    return next(
        (
            c
            for c in state.get("courses", [])
            if str(c.get("courseId")) == course_id and str(c.get("clazzId")) == clazz_id
        ),
        None,
    )


async def _course_with_detail(course_id: str, clazz_id: str, force: bool = False) -> tuple[dict | None, dict]:
    course = _find_course(course_id, clazz_id)
    if not course:
        return None, {}
    detail = await api_course(course_id, clazz_id, force=force)
    return course, detail


@app.get("/api/course/{course_id}/{clazz_id}/materials")
async def api_course_materials(course_id: str, clazz_id: str, folder: str = ""):
    if not state.get("logged_in"):
        return {"ok": False, "items": [], "needLogin": True, "error": "还没有登录学习通，请先扫码登录"}
    course = _find_course(course_id, clazz_id)
    if not course:
        return {"ok": False, "items": [], "error": "课程不存在，可能已退课或列表已更新"}
    data = await cx.fetch_course_data(state["client"], course, folder_id=folder or None)
    return data


@app.get("/api/course/{course_id}/{clazz_id}/works")
async def api_course_works(course_id: str, clazz_id: str, force: bool = False):
    if not state.get("logged_in"):
        return {"ok": False, "items": [], "needLogin": True, "error": "还没有登录学习通，请先扫码登录"}
    course, detail = await _course_with_detail(course_id, clazz_id, force=force)
    if not course:
        return {"ok": False, "items": [], "error": "课程不存在，可能已退课或列表已更新"}
    ctx = dict(course)
    if detail.get("workEnc"):
        ctx["workEnc"] = detail["workEnc"]
    data = await cx.fetch_works(state["client"], ctx)
    if not data.get("ok") and detail.get("needPromise"):
        data["error"] = "这门课还停在《在线学习诚信承诺书》页面，签完承诺书后才能读取作业列表。"
        data["needPromise"] = True
    return data


@app.get("/api/course/{course_id}/{clazz_id}/exams")
async def api_course_exams(course_id: str, clazz_id: str):
    if not state.get("logged_in"):
        return {"ok": False, "items": [], "needLogin": True, "error": "还没有登录学习通，请先扫码登录"}
    course = _find_course(course_id, clazz_id)
    if not course:
        return {"ok": False, "items": [], "error": "课程不存在，可能已退课或列表已更新"}
    return await cx.fetch_exams(state["client"], course)


@app.get("/api/dashboard")
async def api_dashboard(force: bool = False):
    if not state.get("logged_in"):
        return {"ok": False, "needLogin": True, "error": "请先连接学习通"}
    lock = state["dashboard_lock"]
    async with lock:
        if not state.get("logged_in"):
            return {"ok": False, "needLogin": True, "error": "请先连接学习通"}
        cached = state["dashboard_cache"]
        if cached and not force and time.monotonic() - cached["at"] < 90:
            return cached["data"]
        epoch = state["session_epoch"]
        courses = list(state["courses"])
        sem = asyncio.Semaphore(3)

        async def read(course, kind):
            cid, clz = str(course.get("courseId") or ""), str(course.get("clazzId") or "")
            if not cid or not clz:
                return course, kind, {"ok": False, "error": "课程标识缺失"}
            async with sem:
                if epoch != state["session_epoch"]:
                    return course, kind, {"ok": False, "needLogin": True}
                try:
                    if kind == "work":
                        result = await api_course_works(cid, clz, force=force)
                    else:
                        result = await api_course_exams(cid, clz)
                except Exception as exc:
                    result = {"ok": False, "error": f"读取失败：{type(exc).__name__}"}
                return course, kind, result

        async def read_notices():
            async with sem:
                try:
                    return await cx.fetch_notices(state["client"], max_pages=2)
                except Exception as exc:
                    return {"ok": False, "error": f"读取失败：{type(exc).__name__}"}

        results = await asyncio.gather(read_notices(), *(read(c, k) for c in courses for k in ("work", "exam")))
        if epoch != state["session_epoch"] or not state.get("logged_in"):
            return {"ok": False, "needLogin": True, "error": "会话已改变，请重新读取待办。"}
        data = normalize_dashboard(results[1:], results[0])
        state["dashboard_cache"] = {"at": time.monotonic(), "data": data}
        return data


@app.get("/api/course/{course_id}/{clazz_id}/notices")
async def api_course_notices(course_id: str, clazz_id: str):
    if not state.get("logged_in"):
        return {"ok": False, "items": [], "needLogin": True, "error": "还没有登录学习通，请先扫码登录"}
    course = _find_course(course_id, clazz_id)
    if not course:
        return {"ok": False, "items": [], "error": "课程不存在，可能已退课或列表已更新"}
    course_notice = await cx.fetch_course_notice(state["client"], course)
    res = await cx.fetch_notices(state["client"], max_pages=2)
    cname = str(course.get("name") or "")
    cid = str(course.get("courseId") or "")
    matched: list[dict] = []
    if res.get("ok"):
        for it in res.get("items", []):
            n = str(it.get("courseName") or "")
            hit = bool(n and cname and (n in cname or cname in n))
            if not hit:
                for a in it.get("attachments", []):
                    if str(a.get("courseId") or "") == cid:
                        hit = True
                        break
            if hit:
                matched.append(it)
    out = {
        "ok": bool(res.get("ok") or course_notice.get("ok")),
        "courseId": cid,
        "items": matched,
        "courseNotice": course_notice,
        "globalCount": len(res.get("items", [])) if res.get("ok") else 0,
        "noticeCenterUrl": "https://notice.chaoxing.com/pc/notice/myNotice",
        "error": "" if res.get("ok") else (res.get("error") or "通知中心读取失败"),
    }
    return out


# ---------------------------------------------------------------------------
# AI 笔记：录播/录屏 → 本地语音转写 → 结构化笔记 / 思维导图
# ---------------------------------------------------------------------------

@app.get("/api/notes/status")
async def api_notes_status():
    st = notes.asr_status()
    ai = ai_public_config()
    models_dir = Path(str(st.get("local_model_dir") or "")) if st.get("local_model_dir") else NOTES_MODELS_DIR
    small_dir = models_dir / "small"
    return {
        "ok": True,
        **st,
        "aiConfigured": bool(ai.get("hasKey")),
        "aiModel": ai.get("model") or "",
        "aiProvider": ai.get("provider") or "",
        "smallAvailable": small_dir.is_dir(),
        "recommendedModel": "small" if small_dir.is_dir() else "base",
    }


@app.post("/api/notes/transcribe")
async def api_notes_transcribe(request: Request):
    """raw body 上传音频/视频（?filename=xxx&title=xx&course=xx），本地 faster-whisper 转写。"""
    filename = str(request.query_params.get("filename") or "audio.bin")[:180]
    title = str(request.query_params.get("title") or "")[:120]
    course = str(request.query_params.get("course") or "")[:120]
    ext = Path(filename).suffix.lower()
    allowed = {".wav", ".mp3", ".m4a", ".mp4", ".webm", ".ogg", ".flac", ".aac", ".mov", ".mkv"}
    if ext not in allowed:
        return {"ok": False, "error": "不支持的文件类型；支持 wav / mp3 / m4a / mp4 / webm / ogg / flac / mov / mkv"}
    tmp_dir = DATA / "notes_tmp"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    tmp_path = tmp_dir / (secrets.token_hex(8) + ext)
    size = 0
    too_big = False
    try:
        with open(tmp_path, "wb") as fh:
            async for chunk in request.stream():
                if not chunk:
                    continue
                size += len(chunk)
                if size > 320 * 1024 * 1024:
                    too_big = True
                    break
                fh.write(chunk)
        if too_big:
            return {"ok": False, "error": "文件超过 320MB 上限；可以切成小段或压缩后再试"}
        if size <= 0:
            return {"ok": False, "error": "没有收到文件内容"}
        st = notes.asr_status()
        models_dir = NOTES_MODELS_DIR if NOTES_MODELS_DIR.is_dir() else Path(str(st.get("local_model_dir") or ""))
        model_size = "small" if (models_dir / "small").is_dir() else "base"
        tr = await notes.transcribe(
            str(tmp_path),
            backend="auto",
            model_size=model_size,
            local_model_dir=str(models_dir) if models_dir.is_dir() else None,
            language="zh",
            initial_prompt=notes.build_initial_prompt(title, course),
            timeout=900.0,
        )
        if not isinstance(tr, dict):
            return {"ok": False, "error": "转写模块返回格式异常"}
        return {**tr, "ok": True, "filename": filename, "size": size, "title": title, "course": course}
    except notes.NotesError as e:
        return {"ok": False, "error": str(e)}
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "error": f"转写失败：{type(e).__name__}: {str(e)[:160]}"}
    finally:
        try:
            tmp_path.unlink(missing_ok=True)
        except Exception:
            pass


@app.post("/api/notes/generate")
async def api_notes_generate(request: Request):
    try:
        body = await request.json()
    except Exception:
        return {"ok": False, "error": "请求体不是 JSON"}
    if not isinstance(body, dict):
        return {"ok": False, "error": "请求体格式不正确"}
    transcript = str(body.get("transcript") or "").strip()
    if len(transcript) < 10:
        return {"ok": False, "error": "转写文稿太短了：先上传录播转写，或粘贴一段课程文稿"}
    title = str(body.get("title") or "").strip()[:120]
    course = str(body.get("course") or "").strip()[:120]
    try:
        out = await notes.generate_notes(transcript, title=title, course=course)
        return out if isinstance(out, dict) else {"ok": False, "error": "笔记模块返回格式异常"}
    except notes.NotesError as e:
        return {"ok": False, "error": str(e)}
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "error": f"生成笔记失败：{type(e).__name__}: {str(e)[:160]}"}


# ---------------------------------------------------------------------------
# AI 配置 / 对话
# ---------------------------------------------------------------------------

@app.get("/api/ai/config")
async def api_ai_config_get():
    return {"ok": True, **ai_public_config()}


@app.post("/api/ai/config")
async def api_ai_config_set(request: Request):
    try:
        body = await request.json()
    except Exception:
        return {"ok": False, "error": "请求体不是 JSON"}
    if not isinstance(body, dict):
        return {"ok": False, "error": "请求体格式不正确"}
    old = load_ai_config()
    provider = str(body.get("provider") or "custom").strip()[:40] or "custom"
    base_url = str(body.get("baseUrl") or "").strip().rstrip("/")
    model = str(body.get("model") or "").strip()
    key = body.get("apiKey")
    key = "" if key is None else str(key).strip()
    if not base_url or not model:
        return {"ok": False, "error": "Base URL 和模型名不能为空"}
    if not base_url.startswith(("http://", "https://")):
        return {"ok": False, "error": "Base URL 需要以 http:// 或 https:// 开头"}
    # 没填 key 时：同一 Base URL 下保留旧 key；切到别的服务则视为无 key
    if not key and old.get("apiKey") and str(old.get("baseUrl") or "").rstrip("/") == base_url:
        key = str(old.get("apiKey"))
    cfg = {
        "provider": provider,
        "baseUrl": base_url,
        "model": model,
        "apiKey": key,
        "updatedAt": datetime.now().isoformat(timespec="seconds"),
    }
    try:
        AI_CONFIG_FILE.write_text(json.dumps(cfg, ensure_ascii=False, indent=1), encoding="utf-8")
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "error": f"保存配置失败：{type(e).__name__}"}
    return {"ok": True, **ai_public_config()}


@app.post("/api/ai/test")
async def api_ai_test():
    t0 = time.time()
    try:
        r = await ai_chat_call(
            [{"role": "user", "content": "请只回复四个字：连接成功"}],
            temperature=0,
            max_tokens=48,
            timeout=60,
        )
    except AiError as e:
        return {"ok": False, "error": str(e), "ms": int((time.time() - t0) * 1000)}
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "error": f"{type(e).__name__}: {str(e)[:120]}", "ms": int((time.time() - t0) * 1000)}
    return {
        "ok": True,
        "reply": (r.get("content") or "")[:200],
        "model": r.get("model") or "",
        "ms": int((time.time() - t0) * 1000),
    }


@app.post("/api/ai/chat")
async def api_ai_chat(request: Request):
    try:
        body = await request.json()
    except Exception:
        return {"ok": False, "error": "请求体不是 JSON"}
    msgs_in = body.get("messages") if isinstance(body, dict) else None
    if not isinstance(msgs_in, list) or not msgs_in:
        return {"ok": False, "error": "messages 不能为空"}
    messages: list[dict[str, str]] = []
    for m in msgs_in[-16:]:
        if not isinstance(m, dict):
            continue
        role = str(m.get("role") or "user")
        if role not in ("system", "user", "assistant"):
            continue
        content = str(m.get("content") or "")[:12000]
        if content.strip():
            messages.append({"role": role, "content": content})
    if not messages:
        return {"ok": False, "error": "没有有效的消息"}
    try:
        r = await ai_chat_call(messages, temperature=0.5, max_tokens=1400, timeout=120)
    except AiError as e:
        return {"ok": False, "error": str(e)}
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "error": f"{type(e).__name__}: {str(e)[:120]}"}
    return {"ok": True, "content": r.get("content") or "", "model": r.get("model") or "", "usage": r.get("usage") or {}}


@app.post("/api/ai/hint")
async def api_ai_hint(request: Request):
    """学习通弹题 AI 提示：只给建议答案 + 解析，不自动提交。"""
    try:
        body = await request.json()
    except Exception:
        return {"ok": False, "error": "请求体不是 JSON"}
    q = str((body or {}).get("question") or "").strip()[:6000] if isinstance(body, dict) else ""
    if not q:
        return {"ok": False, "error": "题目内容为空"}
    messages = [
        {
            "role": "system",
            "content": (
                "你是湖南科技大学学生的网课弹题提示助手。下面是一道网课弹题/测验题（可能带选项）。"
                "请只输出两行：\n【建议答案】选项字母或答案（多选题列全）\n【解析】2-4 句理由。\n"
                "如果题目信息不完整或无法确定，请明确写「信息不足」，不要编造。"
                "答案仅供学生本人参考，不能代替学生提交。"
            ),
        },
        {"role": "user", "content": "题目内容：\n" + q},
    ]
    try:
        r = await ai_chat_call(messages, temperature=0.2, max_tokens=600, timeout=90)
    except AiError as e:
        return {"ok": False, "error": str(e)}
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "error": f"{type(e).__name__}: {str(e)[:120]}"}
    return {"ok": True, "content": r.get("content") or "", "model": r.get("model") or ""}


@app.get("/api/github")
async def api_github(force: int = 0):
    data = await fetch_github(force=bool(force))
    return {"ok": True, **data}


@app.get("/api/demo")
async def api_demo():
    """仅用于本地界面预览（?demo=1）；文件由开发时生成，不参与正式流程。"""
    if not DEMO_FILE.exists():
        return {"ok": False, "error": "no demo data"}
    return json.loads(DEMO_FILE.read_text(encoding="utf-8"))


@app.get("/api/health")
async def api_health():
    return {
        "ok": True,
        "loggedIn": bool(state.get("logged_in")),
        "user": (state.get("user") or {}).get("name"),
        "courses": len(state.get("courses", [])),
        "zhsLoggedIn": bool(state.get("zhs_logged_in")),
        "zhsCourses": len(state.get("zhs_courses", [])),
        "yktLoggedIn": bool(state.get("ykt_logged_in")),
        "yktCourses": len(state.get("ykt_courses", [])),
        "time": datetime.now().isoformat(timespec="seconds"),
    }


if __name__ == "__main__":
    import threading
    import webbrowser

    import uvicorn

    if not os.environ.get("HNUST_NO_BROWSER"):
        def _open_browser() -> None:
            time.sleep(1.8)
            try:
                webbrowser.open(f"http://127.0.0.1:{PORT}/")
            except Exception:
                pass

        threading.Thread(target=_open_browser, daemon=True).start()

    uvicorn.run("server:app", host="127.0.0.1", port=PORT, log_level="info")
