"""雨课堂（yuketang.cn）接入：App 扫码登录 + 课程列表（只读）。

协议依据（2026-12-24 实测 + 近期开源项目）：
  取码：GET  /api/v3/user/login/app-web-pre-info   -> {qrContent, qrImage, token}
  确认：POST /api/v3/user/login/app-web-login      -> 长轮询；成功时 Set-Cookie: sessionid
  兜底：POST /pc/web_login                          -> 用 UserID/Auth 换 sessionid
  用户：GET  /api/v3/user/basic-info
  课程：GET  /v2/api/web/courses/list?identity=2

依赖：httpx、qrcode[pil]（Pillow）。不自动签到、不答题、不提交，只做只读读取。
"""

from __future__ import annotations

import base64
import io
import json
import re
import time
from typing import Any

import httpx


UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)

PRIMARY_HOST = "hnust.yuketang.cn"
FALLBACK_HOST = "www.yuketang.cn"
LOGIN_HOSTS = (PRIMARY_HOST, FALLBACK_HOST)

PRE_INFO_PATH = "/api/v3/user/login/app-web-pre-info"
CONFIRM_PATH = "/api/v3/user/login/app-web-login"
WEB_LOGIN_PATH = "/pc/web_login"
USER_INFO_PATH = "/api/v3/user/basic-info"
COURSE_LIST_PATH = "/v2/api/web/courses/list"

QR_TTL = 280            # 上游 JWT 300s；本地留 20s 余量
POLL_READ_TIMEOUT = 35.0  # 一次长轮询的挂起上限（超时后由调用方用同一 token 续上）

COMMON_HEADERS = {
    "User-Agent": UA,
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "zh-CN,zh;q=0.9",
    "xtbz": "ykt",
    "Xt-Agent": "web",
    "X-Client": "web",
    "uv-id": "0",
    "university-id": "0",
}


class YktError(Exception):
    """雨课堂接口/协议异常（非登录态问题）。"""


class YktAuthError(YktError):
    """雨课堂登录态无效/过期（需要重新扫码或重新提供 sessionid）。"""


# ---------------------------------------------------------------------------
# 基础工具
# ---------------------------------------------------------------------------

def _headers(host: str, referer_path: str = "/web") -> dict[str, str]:
    """带齐网页端常用头；Referer/Origin 跟随当前 host。"""
    return {
        **COMMON_HEADERS,
        "Referer": f"https://{host}{referer_path}",
        "Origin": f"https://{host}",
    }


def new_client() -> httpx.AsyncClient:
    """创建一个雨课堂专用 client（cookie 会自动保存在 client.cookies 里）。"""
    return httpx.AsyncClient(
        headers=dict(COMMON_HEADERS),
        timeout=httpx.Timeout(45.0, connect=12.0),
        follow_redirects=True,
    )


def _host(client: httpx.AsyncClient, host: str | None = None) -> str:
    value = str(host or getattr(client, "_ykt_host", "") or PRIMARY_HOST).strip()
    value = re.sub(r"^https?://", "", value).strip("/")
    return value or PRIMARY_HOST


def current_host(client: httpx.AsyncClient) -> str:
    """返回当前 client 对应的雨课堂 host（便于随 session 一起保存）。"""
    return _host(client)


def set_host(client: httpx.AsyncClient, host: str) -> str:
    """恢复已保存 session 时设置 host（如 "hnust.yuketang.cn" / "www.yuketang.cn"）。"""
    value = _host(client, host)
    client._ykt_host = value
    return value


def _text(value: Any) -> str:
    return "" if value is None else str(value).strip()


def _pick(obj: Any, keys: tuple[str, ...]) -> Any:
    if not isinstance(obj, dict):
        return None
    for key in keys:
        value = obj.get(key)
        if value is not None and value != "" and value != [] and value != {}:
            return value
    return None


def _looks_auth_payload(payload: Any) -> bool:
    """无 session 时服务端常用的几种未登录表现。"""
    if not isinstance(payload, dict):
        return False
    code = payload.get("code")
    errcode = payload.get("errcode")
    return str(code) == "50000" or str(errcode) == "401002"


def _parse_json(resp: httpx.Response, what: str) -> Any:
    try:
        return resp.json()
    except Exception:
        text = resp.text[:300] if resp.text else ""
        if resp.status_code in (401, 403):
            raise YktAuthError(f"{what}：雨课堂登录已失效（HTTP {resp.status_code}）")
        raise YktError(f"{what} 返回的不是 JSON（HTTP {resp.status_code}）：{text[:100]!r}")


def _sessionid(client: httpx.AsyncClient) -> str:
    try:
        for cookie in client.cookies.jar:
            if cookie.name == "sessionid" and cookie.value:
                return str(cookie.value)
    except Exception:
        pass
    return ""


def _session_from_response(resp: httpx.Response) -> str:
    """从响应头/响应 cookie 里找 sessionid（某些情况下 cookie jar 没接住）。"""
    try:
        for cookie in resp.cookies.jar:
            if cookie.name == "sessionid" and cookie.value:
                return str(cookie.value)
    except Exception:
        pass
    try:
        raw = "\n".join(resp.headers.get_list("set-cookie"))
    except Exception:
        raw = resp.headers.get("set-cookie", "")
    match = re.search(r"(?:^|[;,]\s*)sessionid=([^;,\s]+)", raw or "")
    return match.group(1).strip() if match else ""


def _jwt_exp(token: str) -> float | None:
    """不验签，只读 JWT payload 的 exp，用来提前判断二维码过期。"""
    try:
        parts = str(token).split(".")
        if len(parts) < 2:
            return None
        segment = parts[1]
        payload = json.loads(base64.urlsafe_b64decode(segment + "=" * (-len(segment) % 4)))
        exp = payload.get("exp") if isinstance(payload, dict) else None
        return float(exp) if exp else None
    except Exception:
        return None


def _qr_deadline(client: httpx.AsyncClient, token: str) -> float | None:
    deadline: float | None = None
    started = getattr(client, "_ykt_qr_started", None)
    if getattr(client, "_ykt_qr_token", "") == token and isinstance(started, (int, float)):
        deadline = float(started) + QR_TTL
    exp = _jwt_exp(token)
    if exp:
        deadline = min(deadline, exp) if deadline else exp
    return deadline


def _qr_expired(client: httpx.AsyncClient, token: str) -> bool:
    deadline = _qr_deadline(client, token)
    return bool(deadline) and time.time() >= deadline


def _remember_user(client: httpx.AsyncClient, user: Any) -> None:
    if not isinstance(user, dict):
        return
    current = getattr(client, "_ykt_user", None)
    merged: dict[str, Any] = dict(current) if isinstance(current, dict) else {}
    for key, value in user.items():
        if value not in (None, ""):
            merged[key] = value
    client._ykt_user = merged


# ---------------------------------------------------------------------------
# 二维码图片（qrcode + Pillow → PNG data URI）
# ---------------------------------------------------------------------------

def _qr_png_data_uri(qr_content: str) -> str:
    try:
        import qrcode
    except Exception as exc:  # pragma: no cover - 依赖缺失时的清晰报错
        raise YktError("缺少 qrcode 依赖：请在项目 .venv 里执行 pip install 'qrcode[pil]'") from exc

    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=10,
        border=4,
    )
    qr.add_data(qr_content)
    qr.make(fit=True)
    try:
        img = qr.make_image(fill_color="black", back_color="white")
        buf = io.BytesIO()
        img.save(buf, format="PNG")
    except Exception as exc:  # Pillow 缺失/保存失败
        raise YktError("生成二维码 PNG 失败：请安装 Pillow（pip install 'qrcode[pil]'）") from exc
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def _qr_image(qr_content: str, qr_image: str = "") -> str:
    """上游 qrImage 为空时自己渲染；兼容上游偶尔直接给 data URI/URL/base64 的情况。"""
    raw = _text(qr_image)
    if raw.startswith("data:image/"):
        return raw
    if raw.startswith(("http://", "https://")):
        return raw
    if raw:
        try:
            blob = base64.b64decode(raw)
            if blob.startswith(b"\x89PNG\r\n\x1a\n"):
                return "data:image/png;base64," + base64.b64encode(blob).decode("ascii")
            if blob.startswith(b"\xff\xd8\xff"):
                return "data:image/jpeg;base64," + base64.b64encode(blob).decode("ascii")
        except Exception:
            pass
    return _qr_png_data_uri(qr_content)


# ---------------------------------------------------------------------------
# 扫码登录
# ---------------------------------------------------------------------------

async def start_qr(client: httpx.AsyncClient, *, host: str | None = None) -> dict[str, Any]:
    """获取登录二维码。

    默认先请求 hnust.yuketang.cn（湖科大专业版），失败（非 200/非 JSON/code!=0/
    缺少字段）再自动兜底 www.yuketang.cn。成功返回：
        {"token": str, "qrContent": str, "qrImage": "data:image/png;base64,...",
         "host": str, "expiresIn": 280}
    `token` 只应留在后端用于 poll_qr，不要下发到浏览器。
    """
    client.cookies.clear()
    for attr in ("_ykt_user", "_ykt_host", "_ykt_qr_started", "_ykt_qr_token"):
        try:
            delattr(client, attr)
        except AttributeError:
            pass

    hosts = [host] if host else list(LOGIN_HOSTS)
    errors: list[str] = []
    for current in hosts:
        try:
            resp = await client.get(
                f"https://{current}{PRE_INFO_PATH}",
                headers=_headers(current, "/web"),
            )
        except httpx.HTTPError as exc:
            errors.append(f"{current}: {type(exc).__name__}")
            continue
        if resp.status_code != 200:
            errors.append(f"{current}: HTTP {resp.status_code}")
            continue
        try:
            payload = resp.json()
        except Exception:
            errors.append(f"{current}: 非 JSON 响应")
            continue
        if not isinstance(payload, dict) or payload.get("code") != 0:
            msg = payload.get("msg") if isinstance(payload, dict) else payload
            errors.append(f"{current}: {str(msg)[:80]}")
            continue
        data = payload.get("data")
        if not isinstance(data, dict):
            errors.append(f"{current}: data 结构异常")
            continue
        token = _text(data.get("token"))
        qr_content = _text(data.get("qrContent"))
        if not token or not qr_content:
            errors.append(f"{current}: 缺少 token/qrContent（接口可能改版）")
            continue
        try:
            image = _qr_image(qr_content, _text(data.get("qrImage")))
        except YktError as exc:
            errors.append(f"{current}: {exc}")
            continue
        client._ykt_host = current
        client._ykt_qr_started = time.time()
        client._ykt_qr_token = token
        return {
            "token": token,
            "qrContent": qr_content,
            "qrImage": image,
            "host": current,
            "expiresIn": QR_TTL,
        }
    raise YktError("获取雨课堂二维码失败：" + "；".join(errors)[:300])


async def _exchange_session(
    client: httpx.AsyncClient, host: str, user_id: str, auth: str
) -> str:
    """兜底：用扫码返回的 UserID + Auth（UUID，不是 cookie）换 sessionid。"""
    if not user_id or not auth:
        return ""
    try:
        resp = await client.post(
            f"https://{host}{WEB_LOGIN_PATH}",
            data={"UserID": str(user_id), "Auth": str(auth)},
            headers=_headers(host, "/web"),
        )
    except httpx.HTTPError:
        return ""
    sid = _sessionid(client) or _session_from_response(resp)
    if sid and not _sessionid(client):
        try:
            client.cookies.set("sessionid", sid, domain=host, path="/")
        except Exception:
            pass
    return sid


async def poll_qr(
    client: httpx.AsyncClient,
    token: str,
    *,
    timeout: float = POLL_READ_TIMEOUT,
    host: str | None = None,
) -> dict[str, Any]:
    """做一次上游长轮询，返回统一状态（不抛网络异常，便于前端轮询）。

    返回的 status：
      waiting        未扫码（本次长轮询读超时 / 上游空 pending）
      success        登录成功，sessionid 已写入 client.cookies；user 为昵称等
      scanned        已确认扫码但 sessionid 未建立/校验失败（需要重试或走官方页）
      expired        二维码过期/票据失效，需要重新 start_qr
      totp-required  上游要求动态码验证(50201)或绑定(50202)，请去官方网页完成
      error          其他错误（网络、协议、未知 code）
    """
    token = _text(token)
    if not token:
        return {"status": "error", "message": "缺少二维码 token，请重新获取二维码"}
    current = _host(client, host)
    if _qr_expired(client, token):
        return {"status": "expired", "message": "二维码已过期，请刷新"}

    read_timeout = max(5.0, float(timeout))
    try:
        resp = await client.post(
            f"https://{current}{CONFIRM_PATH}",
            json={"token": token},
            headers=_headers(current, "/web"),
            # 读超时就是本次长轮询的挂起上限；连接超时单独设短一些。
            timeout=httpx.Timeout(read_timeout, connect=min(10.0, read_timeout)),
        )
    except httpx.ReadTimeout:
        if _qr_expired(client, token):
            return {"status": "expired", "message": "二维码已过期，请刷新"}
        return {"status": "waiting", "message": "等待使用雨课堂 App 扫码"}
    except httpx.TimeoutException as exc:
        return {"status": "error", "message": f"雨课堂请求超时（{type(exc).__name__}），请稍后重试"}
    except httpx.HTTPError as exc:
        return {"status": "error", "message": f"雨课堂网络错误：{type(exc).__name__}"}

    try:
        payload = resp.json()
    except Exception:
        if _qr_expired(client, token):
            return {"status": "expired", "message": "二维码已过期，请刷新"}
        if resp.status_code in (401, 403):
            return {"status": "expired", "message": "登录票据已失效，请刷新二维码"}
        return {
            "status": "error",
            "message": f"雨课堂确认接口返回异常（HTTP {resp.status_code}），请稍后重试",
        }
    if not isinstance(payload, dict):
        return {"status": "error", "message": "雨课堂确认接口响应结构异常"}

    code = payload.get("code")
    data = payload.get("data")
    msg = _text(payload.get("msg"))

    if str(code) == "0":
        if not isinstance(data, dict) or not data:
            # 少数网关会用空 data 表示还没扫到；继续等即可。
            return {"status": "waiting", "message": "等待扫码确认", "code": 0}
        user_id = _text(
            _pick(data, ("UserID", "user_id", "userId", "uid", "id"))
        )
        auth = _text(_pick(data, ("Auth", "auth")))
        name = _text(_pick(data, ("Name", "name", "Nickname", "nickname")))
        avatar = _text(_pick(data, ("Avatar", "avatar")))
        if not user_id and not auth:
            return {"status": "waiting", "message": "等待扫码确认", "code": 0}

        _remember_user(client, {"id": user_id, "name": name, "avatar": avatar})
        sid = _sessionid(client)
        if not sid and user_id and auth:
            sid = await _exchange_session(client, current, user_id, auth)
            sid = sid or _sessionid(client)
        if not sid:
            return {
                "status": "scanned",
                "message": "已扫码确认，但雨课堂还没有下发登录态（sessionid）；请重试或改用官方网页登录。",
                "user": parse_user(client),
            }

        # 用 basic-info 校验 sessionid 并补全校/学号/昵称；失败时再尝试 /pc/web_login。
        try:
            user = await fetch_user(client, host=current)
        except YktAuthError:
            if user_id and auth:
                sid2 = await _exchange_session(client, current, user_id, auth)
                if sid2:
                    try:
                        user = await fetch_user(client, host=current)
                    except YktAuthError:
                        user = None
                else:
                    user = None
            else:
                user = None
            if not user:
                return {
                    "status": "scanned",
                    "message": "已扫码确认，但登录态校验失败；请重试或改用官方网页登录。",
                    "user": parse_user(client),
                }
        except YktError:
            # 校验接口临时抖动不否定已经拿到的 sessionid；保留登录响应里的昵称。
            user = parse_user(client)

        return {
            "status": "success",
            "user": user or parse_user(client),
            "hasSession": True,
            "code": 0,
        }

    if _qr_expired(client, token):
        return {"status": "expired", "message": "二维码已过期，请刷新"}

    if str(code) in ("50201", "50202"):
        flow = "verify" if code == 50201 else "bind"
        return {
            "status": "totp-required",
            "flow": flow,
            "code": code,
            "message": "雨课堂要求动态码安全验证（TOTP）。请到官方网页完成验证后再登录。",
            "officialUrl": f"https://{current}/web",
        }

    if str(code) == "50400" or resp.status_code == 400:
        if _qr_expired(client, token):
            return {"status": "expired", "message": "二维码已过期，请刷新"}
        return {
            "status": "error",
            "code": code,
            "message": "二维码无效或登录票据已失效，请刷新二维码重试",
        }

    if str(code) in ("50000", "401002") or resp.status_code in (401, 403):
        return {"status": "expired", "message": "登录票据已失效，请刷新二维码"}

    if any(word in msg.lower() for word in ("expire", "过期", "失效")):
        return {"status": "expired", "message": msg or "二维码已过期，请刷新"}

    return {
        "status": "error",
        "code": code,
        "message": msg or f"扫码确认失败（HTTP {resp.status_code}）",
    }


# ---------------------------------------------------------------------------
# 用户 / 课程
# ---------------------------------------------------------------------------

def _normalize_user(data: Any) -> dict[str, Any]:
    if not isinstance(data, dict):
        return {}
    name = _text(
        _pick(data, ("name", "nickname", "nickName", "realName", "userName", "username"))
    )
    out: dict[str, Any] = {}
    if name:
        out["name"] = name
    for key, names in (
        ("id", ("id", "user_id", "userId", "uid")),
        ("school", ("school", "schoolName", "university_name")),
        ("schoolNumber", ("schoolNumber", "school_number", "studentNumber")),
        ("avatar", ("avatar", "avatarUrl", "headPic")),
    ):
        value = _text(_pick(data, names))
        if value:
            out[key] = value
    return out


def parse_user(client: httpx.AsyncClient) -> dict[str, Any]:
    """同步读取雨课堂用户昵称（拿不到就 {"name": "雨课堂用户"}）。

    poll_qr 成功 / fetch_user 成功都会把用户缓存到 client 上；本函数不发起请求，
    以保持与项目里 zhs.parse_user(client) 相同的同步调用方式。需要主动拉取时用
    `await fetch_user(client)`。
    """
    cached = getattr(client, "_ykt_user", None)
    if isinstance(cached, dict):
        out = _normalize_user(cached)
        if out.get("name") or out.get("id"):
            out.setdefault("name", "雨课堂用户")
            return out

    # 万一有站点把 uid 放在 cookie 里，也尽力读一下。
    for wanted in ("user_id", "userId", "uid", "UID"):
        try:
            for cookie in client.cookies.jar:
                if cookie.name == wanted and cookie.value:
                    return {"name": "雨课堂用户", "id": str(cookie.value)}
        except Exception:
            break
    return {"name": "雨课堂用户"}


async def fetch_user(
    client: httpx.AsyncClient, *, host: str | None = None
) -> dict[str, Any]:
    """请求 /api/v3/user/basic-info 取昵称/学校/学号，并缓存给 parse_user。"""
    current = _host(client, host)
    if not _sessionid(client):
        raise YktAuthError("还没有登录雨课堂（没有 sessionid），请先扫码登录")
    try:
        resp = await client.get(
            f"https://{current}{USER_INFO_PATH}",
            headers=_headers(current, "/v2/web/index"),
        )
    except httpx.HTTPError as exc:
        raise YktError(f"读取雨课堂用户信息失败：{type(exc).__name__}") from exc
    if resp.status_code in (401, 403):
        raise YktAuthError("雨课堂登录已失效，请重新扫码")
    payload = _parse_json(resp, "读取雨课堂用户信息")
    if _looks_auth_payload(payload):
        raise YktAuthError("雨课堂登录已失效（UNAUTHENTICATED），请重新扫码")
    if not isinstance(payload, dict) or payload.get("code") != 0:
        msg = payload.get("msg") if isinstance(payload, dict) else payload
        raise YktError(f"读取雨课堂用户信息失败：{str(msg)[:120]}")
    data = payload.get("data")
    user = _normalize_user(data)
    _remember_user(client, user)
    result = parse_user(client)
    return result


def _norm_progress(value: Any) -> dict[str, Any] | None:
    """课程列表通常没有进度；有的话尽量转成前端用的 {"rate": 0-100}。"""
    if isinstance(value, dict):
        raw = _pick(value, ("rate", "percent", "progress", "studyProgress"))
        if raw is None:
            return None
        value = raw
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, (int, float)):
        rate = float(value)
        if 0 < rate <= 1 and rate != 1:
            rate *= 100
        if 0 <= rate <= 100:
            return {"rate": round(rate, 1)}
        return None
    if isinstance(value, str):
        text = value.strip()
        if not text:
            return None
        try:
            rate = float(text.rstrip("%"))
        except ValueError:
            return None
        if 0 < rate <= 1 and "%" not in text and rate != 1:
            rate *= 100
        if 0 <= rate <= 100:
            return {"rate": round(rate, 1)}
    return None


def _normalize_course(item: Any, host: str) -> dict[str, Any] | None:
    if not isinstance(item, dict):
        return None
    course = item.get("course") if isinstance(item.get("course"), dict) else {}
    classroom_id = _text(
        _pick(item, ("classroom_id", "classroomId", "clazzId", "clazz_id", "cid"))
    )
    course_id = _text(
        _pick(course, ("id", "course_id", "courseId"))
        or _pick(item, ("course_id", "courseId"))
    )
    name = _text(
        _pick(course, ("name", "course_name", "courseName", "title"))
        or _pick(item, ("name", "course_name", "title"))
    )
    if not name:
        return None
    if not course_id:
        course_id = classroom_id
    if not classroom_id:
        classroom_id = course_id
    if not classroom_id and not course_id:
        return None

    teacher: Any = item.get("teacher")
    if isinstance(teacher, dict):
        teacher_name = _text(
            _pick(teacher, ("name", "teacher_name", "teacherName", "user_name"))
        )
    elif isinstance(teacher, str):
        teacher_name = teacher.strip()
    else:
        teacher_name = ""
    if not teacher_name:
        teacher_name = _text(
            _pick(item, ("teacher_name", "teacherName", "teacher"))
        )

    school = _text(
        _pick(
            course,
            ("university_name", "universityName", "school_name", "schoolName", "school"),
        )
        or _pick(
            item,
            ("university_name", "universityName", "school_name", "schoolName", "school"),
        )
    )
    cover = _text(
        _pick(
            item,
            ("cover", "cover_url", "coverUrl", "course_cover", "courseCover", "logo", "image"),
        )
        or _pick(
            course,
            ("cover", "cover_url", "coverUrl", "cover_image", "logo", "image"),
        )
    )
    if cover.startswith("//"):
        cover = "https:" + cover
    term = _pick(item, ("term", "term_id", "termId")) or _pick(course, ("term", "term_id"))
    progress = _norm_progress(
        _pick(item, ("progress", "learn_progress", "study_progress", "schedule", "rate"))
        or _pick(course, ("progress", "learn_progress", "study_progress", "rate"))
    )
    try:
        students = int(_pick(item, ("students_count", "studentsCount", "student_count")) or 0)
    except (TypeError, ValueError):
        students = 0
    role = _pick(item, ("role", "identity"))
    university_id = _pick(course, ("university_id", "universityId"))
    class_name = _text(_pick(item, ("name", "class_name", "className"))) or name
    cid = classroom_id or course_id

    return {
        "platform": "ykt",
        "id": f"ykt-{cid}",
        "courseId": course_id,
        "clazzId": classroom_id,
        "classroomId": classroom_id,
        "name": name,
        "className": class_name,
        "teacher": teacher_name,
        "school": school,
        "term": term if term is not None else "",
        "date": "",
        "cover": cover,
        "coverLocal": "",
        "href": f"https://{host}/v2/web/index",
        "progress": progress,
        "lessonName": class_name,
        "studentsCount": students,
        "role": role,
        "universityId": university_id,
    }


async def fetch_courses(
    client: httpx.AsyncClient, *, host: str | None = None
) -> list[dict[str, Any]]:
    """拉取当前学生课程列表，返回统一课程结构（失败抛 YktError / YktAuthError）。

    统一字段：platform / id / courseId / clazzId / classroomId / name / className /
    teacher / school / term / date / cover / coverLocal / href / progress /
    lessonName / studentsCount / role / universityId。
    其中 courseId 是课程 id，clazzId == classroomId 是教学班 id（后续接口主键）。
    """
    current = _host(client, host)
    if not _sessionid(client):
        raise YktAuthError("还没有登录雨课堂（没有 sessionid），请先扫码登录")
    try:
        resp = await client.get(
            f"https://{current}{COURSE_LIST_PATH}",
            params={"identity": 2},
            headers=_headers(current, "/v2/web/index"),
        )
    except httpx.HTTPError as exc:
        raise YktError(f"读取雨课堂课程列表失败：{type(exc).__name__}") from exc
    if resp.status_code in (401, 403):
        raise YktAuthError("雨课堂登录已失效，请重新扫码")

    try:
        payload = resp.json()
    except Exception:
        text = resp.text[:1000] if resp.text else ""
        low = text.lower()
        if "login" in low or "登录" in text or "/web" in low:
            raise YktAuthError("雨课堂登录已失效，请重新扫码")
        raise YktError(f"雨课堂课程列表返回的不是 JSON（HTTP {resp.status_code}）：{text[:120]!r}")
    if _looks_auth_payload(payload):
        raise YktAuthError("雨课堂登录已失效，请重新扫码")
    if not isinstance(payload, dict):
        raise YktError("雨课堂课程列表响应结构异常")
    errcode = payload.get("errcode")
    if errcode not in (None, 0, "0"):
        if str(errcode) == "401002":
            raise YktAuthError("雨课堂登录已失效（Cookie has no sessionid），请重新扫码")
        raise YktError(
            f"读取雨课堂课程列表失败：{errcode} {payload.get('errmsg') or payload.get('msg') or ''}"
        )
    code = payload.get("code")
    if code not in (None, 0, "0"):
        raise YktError(
            f"读取雨课堂课程列表失败：{code} {payload.get('msg') or payload.get('errmsg') or ''}"
        )

    data = payload.get("data")
    items: Any = None
    if isinstance(data, dict):
        for key in ("list", "courses", "course_list", "courseList"):
            if isinstance(data.get(key), list):
                items = data[key]
                break
    elif isinstance(data, list):
        items = data
    if not isinstance(items, list):
        raise YktError("雨课堂课程列表结构异常（缺少 data.list）")

    courses: list[dict[str, Any]] = []
    seen: set[str] = set()
    for item in items:
        normalized = _normalize_course(item, current)
        if normalized is None:
            continue
        key = normalized["classroomId"] or normalized["courseId"]
        if key in seen:
            continue
        seen.add(key)
        courses.append(normalized)
    return courses


# ---------------------------------------------------------------------------
# 会话序列化辅助（save/load 由调用方按项目现有方式写）
# ---------------------------------------------------------------------------

def cookie_list(client: httpx.AsyncClient) -> list[dict[str, str]]:
    """把 client 里的雨课堂 cookie 序列化成可 JSON 保存的列表。

    与 server.py 里 zhs 的 session 保存格式兼容：{name, value, domain, path}。
    只保留 yuketang.cn 域（或没有 domain 的）cookie，避免把别家平台的 cookie
    写进雨课堂 session 文件。
    """
    out: list[dict[str, str]] = []
    try:
        jar = client.cookies.jar
    except Exception:
        return out
    for cookie in jar:
        domain = (cookie.domain or "").strip()
        if domain and "yuketang.cn" not in domain.lower():
            continue
        if not cookie.name:
            continue
        out.append(
            {
                "name": str(cookie.name),
                "value": str(cookie.value or ""),
                "domain": domain,
                "path": str(cookie.path or "/"),
            }
        )
    return out
