"""知到（智慧树）学生端只读接口封装。

登录：知到 App 扫码（passport/user 域），无需在网页里输入账号密码。
课程：共享课（onlineservice-api queryShareCourseInfo）+ 新形态/AI 课
      （queryStudentAICourseList）。
目录：studyservice-api videolist + queryStuyInfo（视频完成态）。

接口流程参考 2026-12 仍可用的公开项目 `pjm314159/zhs`（PyPI 0.2.1）与
eplayn/zhihuishu-protocol-research（2026-10）。所有请求由本机后端发出。
"""

from __future__ import annotations

import base64
import json
import re
import time
from typing import Any
from urllib.parse import unquote

import httpx
from Crypto.Cipher import AES

UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36 Edg/131.0.0.0"
)

IV = b"1g3qqdh4jvbskb9x"
HOME_KEY = b"7q9oko0vqb3la20r"
VIDEO_KEY = b"azp53h0kft7qi78q"

PASSPORT = "https://passport.zhihuishu.com"
USER_BASE = "https://user.zhihuishu.com"
ONLINE_BASE = "https://onlineservice-api.zhihuishu.com"
STUDY_BASE = "https://studyservice-api.zhihuishu.com"

QR_IMG_URL = f"{USER_BASE}/zhsuser/qrCodeLogin/getLoginQrImg"
QR_INFO_URL = f"{USER_BASE}/zhsuser/qrCodeLogin/getLoginQrInfo"
GOLOGIN_SERVICE = f"{ONLINE_BASE}/login/gologin"
SSO_SERVICE_FALLBACK = "https://cloudapi.polymas.com/oauth/login/ssoLogin?redirect=https://www.zhihuishu.com"
STUDY_PAGE = "https://studyvideoh5.zhihuishu.com/stuStudy?recruitAndCourseId={}"
STUDY_HOME = "https://onlineweb.zhihuishu.com/onlinestuh5"


class ZhsAuthError(Exception):
    """知到登录态无效 / 过期。"""


class ZhsError(Exception):
    """知到接口或页面异常（非登录问题）。"""


# ---------------------------------------------------------------------------
# 基础工具
# ---------------------------------------------------------------------------

def new_client() -> httpx.AsyncClient:
    return httpx.AsyncClient(
        timeout=httpx.Timeout(30.0, connect=12.0),
        follow_redirects=True,
        headers={
            "User-Agent": UA,
            "Accept": "*/*",
            "Accept-Language": "zh-CN,zh;q=0.9",
            "Origin": "https://studyh5.zhihuishu.com",
            "Referer": "https://studyh5.zhihuishu.com/",
        },
    )


def _encrypt(obj: Any, key: bytes) -> str:
    raw = json.dumps(obj, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    pad = 16 - len(raw) % 16
    raw += bytes([pad]) * pad
    return base64.b64encode(AES.new(key, AES.MODE_CBC, IV).encrypt(raw)).decode()


def _ts_ms() -> int:
    return int(time.time() * 1000)


def _is_auth_code(code: Any) -> bool:
    return str(code) == "401"


def _raise_for_auth(resp: httpx.Response, data: Any) -> None:
    if resp.status_code == 401:
        raise ZhsAuthError("知到登录已失效（HTTP 401）")
    if isinstance(data, dict) and _is_auth_code(data.get("code")):
        raise ZhsAuthError("知到登录已失效（401）")
    text = resp.text[:3000]
    low = text.lower()
    if "passport.zhihuishu.com/login" in low or "请先登录" in text or "用户登录" in text and "<html" in low:
        raise ZhsAuthError("知到登录已失效（被跳转到登录页）")


def _json(resp: httpx.Response, what: str) -> Any:
    try:
        return resp.json()
    except Exception:
        if "passport.zhihuishu.com/login" in resp.text[:3000] or "用户登录" in resp.text[:3000]:
            raise ZhsAuthError(f"{what}：知到登录已失效")
        raise ZhsError(f"{what} 返回的不是 JSON（HTTP {resp.status_code}，{resp.text[:80]!r}）")


# ---------------------------------------------------------------------------
# 扫码登录
# ---------------------------------------------------------------------------

async def start_qr(client: httpx.AsyncClient) -> dict[str, Any]:
    client.cookies.clear()
    try:
        await client.get(
            f"{PASSPORT}/login",
            params={"service": GOLOGIN_SERVICE},
            headers={"User-Agent": UA, "Referer": "https://www.zhihuishu.com/"},
        )
    except Exception:
        pass
    r = await client.get(
        QR_IMG_URL,
        headers={
            "User-Agent": UA,
            "Accept": "*/*",
            "Referer": f"{PASSPORT}/login",
            "Origin": "https://passport.zhihuishu.com",
        },
    )
    j = _json(r, "获取知到二维码")
    token = j.get("qrToken") or ""
    img = j.get("img") or ""
    if not token or not img:
        raise ZhsError("知到没有返回登录二维码（接口结构可能改版）")
    if img.startswith("data:"):
        image = img
    else:
        try:
            raw = base64.b64decode(img)
        except Exception:
            raise ZhsError("知到二维码不是合法 base64")
        mime = "image/png" if raw[:8] == b"\x89PNG\r\n\x1a\n" else "image/jpeg"
        image = f"data:{mime};base64,{img}"
    return {"token": token, "image": image}


async def poll_qr(client: httpx.AsyncClient, token: str) -> dict[str, Any]:
    r = await client.get(
        QR_INFO_URL,
        params={"qrToken": token},
        headers={
            "User-Agent": UA,
            "Accept": "*/*",
            "Referer": f"{PASSPORT}/login",
            "Origin": "https://passport.zhihuishu.com",
        },
    )
    j = _json(r, "查询知到扫码状态")
    return j if isinstance(j, dict) else {}


def parse_user(client: httpx.AsyncClient) -> dict[str, Any] | None:
    raw = None
    for c in client.cookies.jar:
        if c.name == "CASLOGC" and c.value:
            raw = c.value
            break
    if not raw:
        return None
    data = None
    for candidate in (raw, unquote(raw), unquote(unquote(raw))):
        try:
            v = json.loads(candidate)
            if isinstance(v, dict):
                data = v
                break
        except Exception:
            continue
    if not data:
        return None
    name = str(data.get("realName") or data.get("userName") or data.get("username") or "同学")
    avatar = str(data.get("headPic") or "")
    uid = str(data.get("uuid") or "")
    userId = str(data.get("userId") or "")
    return {"name": name, "avatar": avatar, "uuid": uid, "uid": userId}


def _ensure_exit_record(client: httpx.AsyncClient) -> None:
    try:
        prof = parse_user(client)
        uuid = (prof or {}).get("uuid") or ""
        if uuid:
            client.cookies.set(f"exitRecod_{uuid}", "2", domain="zhihuishu.com")
    except Exception:
        pass


async def exchange_login(client: httpx.AsyncClient, once_password: str) -> dict[str, Any]:
    """用一次密码走 CAS，拿到知到业务 Cookie；返回用户信息。"""
    if not once_password:
        raise ZhsError("知到没有下发一次性登录密码")
    r = await client.get(
        f"{PASSPORT}/login",
        params={"pwd": once_password, "service": GOLOGIN_SERVICE},
        headers={"User-Agent": UA, "Referer": "https://www.zhihuishu.com/"},
    )
    prof = parse_user(client)
    if not prof:
        # 兜底：eplayn 文档的 ssoLogin service 方式
        try:
            await client.get(
                f"{PASSPORT}/login",
                params={"pwd": once_password, "service": SSO_SERVICE_FALLBACK},
                headers={"User-Agent": UA, "Referer": "https://www.zhihuishu.com/"},
            )
        except Exception:
            pass
        prof = parse_user(client)
    if not prof:
        raise ZhsError("知到登录后没有拿到 CASLOGC（登录链路可能改版）")
    _ensure_exit_record(client)
    return prof


# ---------------------------------------------------------------------------
# 加密请求
# ---------------------------------------------------------------------------

ONLINE_HEADERS = {
    "Origin": "https://onlineweb.zhihuishu.com",
    "Referer": "https://onlineweb.zhihuishu.com/",
}
STUDY_HEADERS = {
    "Origin": "https://studyvideoh5.zhihuishu.com",
    "Referer": "https://studyvideoh5.zhihuishu.com/",
}


async def _online_post(
    client: httpx.AsyncClient, path: str, payload: dict[str, Any]
) -> dict[str, Any]:
    """onlineservice-api 加密查询：先试 dateFormate，再试 date 形式。"""
    url = f"{ONLINE_BASE}/gateway/t/v1{path}"
    headers = {**ONLINE_HEADERS, "Accept": "*/*", "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8"}
    t = _ts_ms()
    p1 = dict(payload)
    p1["dateFormate"] = t
    form1 = {"secretStr": _encrypt(p1, HOME_KEY), "dateFormate": str(t)}
    r1 = await client.post(url, data=form1, headers=headers)
    try:
        j1 = r1.json()
    except Exception:
        j1 = None
    if isinstance(j1, dict) and not _is_auth_code(j1.get("code")):
        if j1.get("code") in (0, 200, "0", "200") or "result" in j1 or "rt" in j1:
            return j1
    _raise_for_auth(r1, j1)

    # 备选：eplayn / HUST 的写法 —— payload 不含 dateFormate，外层字段叫 date
    form2 = {"secretStr": _encrypt(payload, HOME_KEY), "date": str(_ts_ms())}
    r2 = await client.post(url, data=form2, headers=headers)
    try:
        j2 = r2.json()
    except Exception:
        j2 = None
    _raise_for_auth(r2, j2)
    if isinstance(j2, dict) and (j2.get("code") in (0, 200, "0", "200") or "result" in j2 or "rt" in j2):
        return j2
    raise ZhsError(f"知到 {path} 返回异常：{str(j2 or j1)[:160]}")


async def _study_post(
    client: httpx.AsyncClient, path: str, payload: dict[str, Any]
) -> dict[str, Any]:
    url = f"{STUDY_BASE}/gateway/t/v1{path}"
    headers = {**STUDY_HEADERS, "Accept": "*/*", "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8"}
    t = _ts_ms()
    p = dict(payload)
    p["dateFormate"] = t
    form = {"secretStr": _encrypt(p, VIDEO_KEY), "dateFormate": str(t)}
    r = await client.post(url, data=form, headers=headers)
    j = _json(r, path)
    _raise_for_auth(r, j)
    if not isinstance(j, dict):
        raise ZhsError(f"知到 {path} 返回异常")
    if str(j.get("code")) == "-12":
        raise ZhsError("知到要求滑块验证码（-12），请在知到网页里操作一下再试")
    if str(j.get("code")) != "0":
        raise ZhsError(f"知到 {path} 失败：{j.get('message') or j.get('msg') or j.get('code')}")
    return j


# ---------------------------------------------------------------------------
# 课程列表
# ---------------------------------------------------------------------------

def _first(item: dict[str, Any], keys: tuple[str, ...], default: Any = "") -> Any:
    for k in keys:
        v = item.get(k)
        if v not in (None, "", 0, "0"):
            return v
    return default


def _sources(item: dict[str, Any]) -> list[dict[str, Any]]:
    out = [item]
    for k in ("courseInfo", "course", "recruitCourseDto"):
        v = item.get(k)
        if isinstance(v, dict):
            out.append(v)
    return out


def _pick(item: dict[str, Any], keys: tuple[str, ...], default: Any = "") -> Any:
    for src in _sources(item):
        v = _first(src, keys, default)
        if v not in (None, "", 0, "0"):
            return v
    return default


def _percent(v: Any) -> float | None:
    if v is None:
        return None
    if isinstance(v, (int, float)):
        return float(v)
    m = re.search(r"([\d.]+)", str(v))
    if m:
        try:
            return float(m.group(1))
        except ValueError:
            return None
    return None


def _ms_date(v: Any) -> str:
    try:
        n = int(v)
    except Exception:
        return ""
    if n > 10**12:
        n //= 1000
    try:
        return time.strftime("%Y-%m-%d", time.localtime(n))
    except Exception:
        return ""


def _norm_shared(it: dict[str, Any]) -> dict[str, Any] | None:
    if not isinstance(it, dict):
        return None
    name = str(_pick(it, ("courseName", "name", "title"), ""))
    if not name:
        return None
    secret = str(_pick(it, ("recruitAndCourseId", "secret"), ""))
    course_id = str(_pick(it, ("courseId", "course_id"), ""))
    recruit_id = str(_pick(it, ("recruitId", "recruit_id"), ""))
    progress = _percent(_pick(it, ("progress", "studyProgress"), None))
    start = _ms_date(_pick(it, ("courseStartTime", "startTime"), 0))
    end = _ms_date(_pick(it, ("courseEndTime", "endTime"), 0))
    date = f"{start} – {end}" if start and end else ""
    cover = str(_pick(it, ("coverUrl", "cover", "courseCover", "courseCoverUrl", "logo", "image"), ""))
    teacher = str(_pick(it, ("teacherName", "teacher", "speakerUserName"), ""))
    school = str(_pick(it, ("schoolName", "school", "school_name"), ""))
    cid = secret or f"share-{course_id}-{recruit_id}"
    return {
        "platform": "zhs",
        "kind": "share",
        "id": cid,
        "courseId": course_id,
        "recruitId": recruit_id,
        "secret": secret,
        "name": name,
        "teacher": teacher,
        "school": school,
        "progress": ({"rate": progress} if progress is not None else None),
        "date": date,
        "cover": cover,
        "href": (STUDY_PAGE.format(secret) if secret else STUDY_HOME),
        "lessonName": str(it.get("lessonName") or ""),
    }


def _norm_ai(it: dict[str, Any]) -> dict[str, Any] | None:
    if not isinstance(it, dict):
        return None
    name = str(_pick(it, ("courseName", "name", "title"), ""))
    if not name:
        return None
    course_id = str(_pick(it, ("courseId", "course_id", "id"), ""))
    class_id = str(_pick(it, ("classId", "class_id"), ""))
    teacher = str(_pick(it, ("teacherUserName", "teacherName", "teacher"), ""))
    school = str(_pick(it, ("schoolName", "schoolNameZh"), "")) or "知到 · 智慧课程"
    rate = _percent(_pick(it, ("schedule", "progress", "studyProgress"), None))
    mastery = _percent(_pick(it, ("mastery", "masteryScore"), None))
    link = str(_pick(it, ("linkUrl", "link", "url"), ""))
    if link.startswith("//"):
        link = "https:" + link
    cid = f"ai-{course_id}-{class_id}" if class_id else f"ai-{course_id}"
    return {
        "platform": "zhs",
        "kind": "ai",
        "id": cid,
        "courseId": course_id,
        "classId": class_id,
        "className": str(it.get("className") or ""),
        "name": name,
        "teacher": teacher,
        "school": school,
        "progress": ({"rate": rate} if rate is not None else None),
        "mastery": mastery,
        "date": "",
        "cover": "",
        "href": link or STUDY_HOME,
    }


async def fetch_share_courses(client: httpx.AsyncClient) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    page = 1
    while page <= 10:
        j = await _online_post(
            client,
            "/student/course/share/queryShareCourseInfo",
            {"status": 0, "pageNo": page, "pageSize": 50},
        )
        res = j.get("result") if isinstance(j.get("result"), dict) else (j.get("data") if isinstance(j.get("data"), dict) else {})
        arr = res.get("courseOpenDtos") or j.get("rt") or res.get("list") or []
        if not isinstance(arr, list):
            arr = []
        for it in arr:
            c = _norm_shared(it)
            if c:
                out.append(c)
        total = int(res.get("totalCount") or j.get("totalCount") or 0)
        if not arr or (total and len(out) >= total) or len(arr) < 50:
            break
        page += 1
    return out


async def fetch_ai_courses(client: httpx.AsyncClient) -> list[dict[str, Any]]:
    j = await _online_post(client, "/student/queryStudentAICourseList", {"status": 3})
    arr = j.get("rt") if isinstance(j.get("rt"), list) else []
    if not arr:
        for key in ("result", "data"):
            v = j.get(key)
            if isinstance(v, list):
                arr = v
                break
            if isinstance(v, dict):
                for kk in ("list", "courseOpenDtos", "courseList", "rows"):
                    if isinstance(v.get(kk), list):
                        arr = v[kk]
                        break
                if arr:
                    break
    out = []
    for it in arr:
        c = _norm_ai(it)
        if c:
            out.append(c)
    return out


async def fetch_courses(client: httpx.AsyncClient) -> list[dict[str, Any]]:
    """共享课 + AI 课程；任一来源失败不拖垮整体；401 统一抛 ZhsAuthError。"""
    errors: list[str] = []
    courses: list[dict[str, Any]] = []
    try:
        courses += await fetch_share_courses(client)
    except ZhsAuthError:
        raise
    except Exception as e:  # noqa: BLE001
        errors.append(f"共享课列表：{e}")
    try:
        courses += await fetch_ai_courses(client)
    except ZhsAuthError:
        raise
    except Exception as e:  # noqa: BLE001
        errors.append(f"AI 课程列表：{e}")
    if not courses and errors:
        raise ZhsError("；".join(errors)[:260])
    return courses


# ---------------------------------------------------------------------------
# 知到课程详情：章节 / 视频树
# ---------------------------------------------------------------------------

async def _gologin(client: httpx.AsyncClient, rac: str) -> None:
    try:
        await client.get(
            f"{STUDY_BASE}/login/gologin",
            params={"fromurl": f"https://studyh5.zhihuishu.com/videoStudy.html#/studyVideo?recruitAndCourseId={rac}"},
            headers={**STUDY_HEADERS, "User-Agent": UA, "Accept": "text/html,application/xhtml+xml,*/*;q=0.8"},
        )
    except Exception:
        pass


async def fetch_course_detail(
    client: httpx.AsyncClient,
    course: dict[str, Any],
    debug_dir: str | None = None,
) -> dict[str, Any]:
    result: dict[str, Any] = {
        "ok": False,
        "course": course,
        "chapters": [],
        "openUrl": course.get("href") or STUDY_HOME,
        "error": "",
        "note": "",
    }
    kind = course.get("kind") or "share"
    if kind != "share":
        result["ok"] = True
        result["note"] = "这是知到的 AI 智慧课程，章节结构在知到 AI 页面里；点「在知到打开」查看。"
        result["openUrl"] = course.get("href") or STUDY_HOME
        return result

    rac = str(course.get("secret") or "")
    if not rac:
        result["error"] = "这门知到课程缺少 recruitAndCourseId，暂时读不到目录"
        return result

    try:
        await _gologin(client, rac)
        qc = await _study_post(client, "/learning/queryCourse", {"recruitAndCourseId": rac})
        qdata = qc.get("data") or {}
        recruit_id = qdata.get("recruitId") or int(course.get("recruitId") or 0) or 0
        course_info = qdata.get("courseInfo") or {}
        if course_info.get("name") and not course.get("name"):
            result["course"] = dict(course, name=course_info.get("name"))

        vl = await _study_post(client, "/learning/videolist", {"recruitAndCourseId": rac})
        vdata = vl.get("data") or {}
        raw_chapters = vdata.get("videoChapterDtos") or []
        if not raw_chapters:
            result["error"] = "没有读到知到章节（可能老师还没有发布内容，或不在这类共享课里）"
            return result

        tree: list[dict[str, Any]] = []
        all_lessons: list[Any] = []
        videos: list[dict[str, Any]] = []
        for ch in raw_chapters:
            chapter = {"name": str(ch.get("name") or "章节"), "videos": []}
            for lesson in ch.get("videoLessons") or []:
                lid = lesson.get("id")
                if lid not in (None, ""):
                    all_lessons.append(lid)
                smalls = lesson.get("videoSmallLessons") or []
                if not smalls and lesson.get("videoId"):
                    smalls = [
                        {
                            "id": 0,
                            "videoId": lesson.get("videoId"),
                            "name": lesson.get("name"),
                            "videoSec": lesson.get("videoSec"),
                        }
                    ]
                for v in smalls:
                    info = {
                        "id": v.get("id") or 0,
                        "videoId": v.get("videoId") or 0,
                        "name": str(v.get("name") or lesson.get("name") or "视频"),
                        "lessonId": v.get("lessonId") or lid or 0,
                        "videoSec": int(v.get("videoSec") or 0),
                        "watchState": 0,
                        "studyTotalTime": 0,
                    }
                    chapter["videos"].append(info)
                    videos.append(info)
            tree.append(chapter)

        # 学习状态（learned / partial）：watchState 1=完成 2=部分 0=未看
        if videos and all_lessons:
            try:
                video_ids = [v["id"] for v in videos if v["id"]]
                st = await _study_post(
                    client,
                    "/learning/queryStuyInfo",
                    {"lessonIds": all_lessons, "lessonVideoIds": video_ids, "recruitId": recruit_id},
                )
                sdata = st.get("data") or {}
                lv = sdata.get("lv") or {}
                ls = sdata.get("lesson") or {}
                for v in videos:
                    state = lv.get(str(v["id"])) or ls.get(str(v["lessonId"])) or {}
                    if state:
                        try:
                            v["watchState"] = int(state.get("watchState") or 0)
                        except Exception:
                            v["watchState"] = 0
                        try:
                            v["studyTotalTime"] = int(state.get("studyTotalTime") or 0)
                        except Exception:
                            v["studyTotalTime"] = 0
            except ZhsAuthError:
                raise
            except Exception:
                pass

        rows: list[dict[str, Any]] = []
        done = 0
        for chapter in tree:
            rows.append({"group": True, "title": chapter["name"]})
            for v in chapter["videos"]:
                ws = v["watchState"]
                if ws == 1:
                    done += 1
                rows.append(
                    {
                        "group": False,
                        "id": str(v["videoId"] or ""),
                        "title": v["name"],
                        "done": ws == 1,
                        "partial": ws == 2,
                        "duration": v["videoSec"],
                        "studyTime": v["studyTotalTime"],
                        "url": "",
                    }
                )

        result["ok"] = True
        result["chapters"] = rows
        result["chapterCount"] = sum(1 for r in rows if not r.get("group"))
        result["doneCount"] = done
        result["openUrl"] = course.get("href") or STUDY_PAGE.format(rac)
        result["recruitId"] = recruit_id
        return result
    except ZhsAuthError:
        raise
    except ZhsError as e:
        result["error"] = str(e)[:200]
        return result
    except httpx.HTTPError as e:
        result["error"] = f"访问知到失败：{type(e).__name__} {str(e)[:80]}"
        return result
    except Exception as e:  # noqa: BLE001
        result["error"] = f"读取知到章节目录失败：{type(e).__name__} {str(e)[:80]}"
        return result
