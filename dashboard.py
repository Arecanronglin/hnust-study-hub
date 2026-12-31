"""Read-only dashboard normalization, independent of FastAPI and platform transport."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
import re
from urllib.parse import urljoin, urlsplit

CHINA = timezone(timedelta(hours=8))


def _remaining_seconds(text: str) -> int | None:
    """Only rank an unambiguous Chinese duration; never manufacture a deadline."""
    text = re.sub(r"\s+", "", text or "").removeprefix("剩余")
    match = re.fullmatch(r"(?:(\d+)天)?(?:(\d+)小时)?(?:(\d+)分钟)?(?:(\d+)秒)?", text)
    if not match or not any(match.groups()):
        return None
    d, h, m, s = (int(x or 0) for x in match.groups())
    return d * 86400 + h * 3600 + m * 60 + s


def _exam_remaining(text: str, now: datetime) -> int | None:
    if not text:
        return None
    try:
        end = datetime.fromisoformat(text)
        if end.tzinfo is None:
            end = end.replace(tzinfo=CHINA)
        return int((end - now).total_seconds())
    except ValueError:
        return None


def _official_url(url: str | None, fallback: str) -> str:
    try:
        resolved = urljoin(fallback, url or "")
        parsed = urlsplit(resolved)
        if parsed.scheme == "https" and (parsed.hostname == "chaoxing.com" or (parsed.hostname or "").endswith(".chaoxing.com")):
            return resolved
    except ValueError:
        pass
    return fallback


def normalize_dashboard(course_results: list[tuple[dict, str, dict]], notices: dict, now: datetime | None = None) -> dict:
    now = now or datetime.now(CHINA)
    items: list[dict] = []
    errors: list[dict] = []
    seen: set[tuple] = set()
    partial = False
    needs_login = False
    unknown = 0
    for course, kind, result in course_results:
        name = str(course.get("name") or "未命名课程")
        cid, clz = str(course.get("courseId") or ""), str(course.get("clazzId") or "")
        if not result.get("ok"):
            errors.append({"course": name, "kind": kind, "message": str(result.get("error") or "读取失败")})
            needs_login |= bool(result.get("needLogin"))
            partial = True
        if result.get("partial") or (kind == "work" and len(result.get("items") or []) < (result.get("total") or 0)):
            partial = True
        for row in result.get("items") or []:
            code = row.get("statusCode")
            if code == "done":
                continue
            if code not in ({"todo"} if kind == "work" else {"not_started", "available"}):
                unknown += 1
                continue
            rid = row.get("workId" if kind == "work" else "examId") or row.get("title")
            key = (kind, cid, clz, rid)
            if key in seen or not rid:
                continue
            seen.add(key)
            countdown = str(row.get("countdown") or "")
            end = str(row.get("endTime") or "") if kind == "exam" else ""
            remaining = _exam_remaining(end, now) if end else _remaining_seconds(countdown)
            items.append({
                "kind": kind, "course": name, "title": str(row.get("title") or "未命名事项"),
                "status": str(row.get("status") or ""), "countdown": countdown, "endTime": end,
                "remainingSeconds": remaining,
                "url": _official_url(row.get("url"), _official_url(course.get("href"), "https://i.chaoxing.com/base")),
                "source": "学习通",
            })
    if not notices.get("ok"):
        partial = True
        needs_login |= bool(notices.get("needLogin"))
        errors.append({"course": "通知中心", "kind": "notice", "message": str(notices.get("error") or "读取失败")})
    # Only the recent window is read; do not imply the global unread count is complete.
    notice_more = bool(notices.get("hasMore") or notices.get("partial"))
    partial |= bool(notices.get("partial"))
    for row in notices.get("items") or []:
        if row.get("isRead") is not False:
            if row.get("isRead") is not True:
                unknown += 1
            continue
        key = ("notice", row.get("idCode"))
        if not key[1] or key in seen:
            continue
        seen.add(key)
        items.append({
            "kind": "notice", "course": str(row.get("courseName") or "通知中心"),
            "title": str(row.get("title") or "未命名通知"), "status": "未读",
            "sentAt": str(row.get("sendTime") or ""), "remainingSeconds": None,
            "url": _official_url(row.get("url"), "https://notice.chaoxing.com/pc/notice/myNotice"),
            "source": "学习通",
        })
    items.sort(key=lambda it: (it["kind"] == "notice", it["remainingSeconds"] is None,
                              it["remainingSeconds"] if it["remainingSeconds"] is not None else 0))
    return {
        "ok": True, "items": items, "partial": partial or bool(unknown), "errors": errors,
        "unknownStatusCount": unknown, "noticeHasMore": notice_more, "needLogin": needs_login,
        "counts": {kind: sum(i["kind"] == kind for i in items) for kind in ("work", "exam", "notice")},
        "updatedAt": now.isoformat(timespec="seconds"),
    }
