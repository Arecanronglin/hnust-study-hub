"""学习通（超星）学生端网页接口封装。

只依赖 httpx + lxml，所有请求都由本机后端发出，登录使用学习通官方扫码登录。
接口参考（2026-12 可用）：
- 课程列表：POST mooc2-ans.chaoxing.com/mooc2-ans/visit/courselistdata
- 任务点进度：GET  mooc2-ans.chaoxing.com/mooc2-ans/mycourse/stu-job-info
- 章节目录：GET  mooc2-ans.chaoxing.com/mooc2-ans/mycourse/studentcourse
- 扫码登录：passport2.chaoxing.com/login → createqr → getauthstatus
"""

from __future__ import annotations

import base64
import json
import re
import time
import urllib.parse
from typing import Any

import httpx
from lxml import html as LH

UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36 Edg/131.0.0.0"
)

PASSPORT = "https://passport2.chaoxing.com"
COURSE_LIST_URL = "https://mooc2-ans.chaoxing.com/mooc2-ans/visit/courselistdata"
JOB_INFO_URL = "https://mooc2-ans.chaoxing.com/mooc2-ans/mycourse/stu-job-info"
STUDENT_COURSE_URL = "https://mooc2-ans.chaoxing.com/mooc2-ans/mycourse/studentcourse"
COURSE_HOME = "https://mooc1.chaoxing.com/mooc-ans/mycourse/studentstudy"

CX_HEADERS = {
    "User-Agent": UA,
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.6",
}

XHR_HEADERS = {
    "User-Agent": UA,
    "Accept": "text/html, */*; q=0.01",
    "Accept-Language": "zh-CN,zh;q=0.9",
    "X-Requested-With": "XMLHttpRequest",
    "Origin": "https://mooc2-ans.chaoxing.com",
    "Referer": "https://mooc2-ans.chaoxing.com/visit/interaction",
}


def new_client() -> httpx.AsyncClient:
    return httpx.AsyncClient(
        headers=CX_HEADERS,
        timeout=httpx.Timeout(25.0, connect=12.0),
        follow_redirects=True,
    )


def norm(text: str | None) -> str:
    return " ".join((text or "").replace("\xa0", " ").split())


def _hidden_value(page: str, name: str) -> str | None:
    """登录页/课程页的隐藏 input：兼容 value 在 id 前/后两种写法。"""
    pats = [
        rf'id=["\']{re.escape(name)}["\'][^>]*?value=["\']([^"\']*)["\']',
        rf'value=["\']([^"\']*)["\'][^>]*?id=["\']{re.escape(name)}["\']',
    ]
    for pat in pats:
        m = re.search(pat, page, re.I)
        if m and m.group(1):
            return m.group(1)
    return None


def _js_value(page: str, name: str) -> str:
    """兜底找 JS 里的 `name: '...'` / `name = '...'`。"""
    m = re.search(rf"\b{re.escape(name)}\s*[:=]\s*['\"]([^'\"]+)['\"]", page)
    return m.group(1) if m else ""


def _page_value(page: str, name: str) -> str:
    """先找隐藏 input，再兜底找 JS。"""
    return _hidden_value(page, name) or _js_value(page, name)


def _looks_logged_out(r: httpx.Response) -> bool:
    url = str(r.url)
    if "passport2.chaoxing.com" in url or "/login" in urllib.parse.urlsplit(url).path:
        return True
    text = r.text[:20000] if r.text else ""
    if "请输入手机号" in text and "密码" in text and len(text) < 60000:
        return True
    if "https://passport2.chaoxing.com/login" in text and len(text) < 30000:
        return True
    return False


# ---------------------------------------------------------------------------
# 扫码登录
# ---------------------------------------------------------------------------

async def start_qr(client: httpx.AsyncClient) -> dict[str, Any]:
    """获取登录二维码。

    关键坑：uuid 绑定在取二维码图片那次请求的 JSESSIONID 上，
    所以必须由同一个 client 依次请求 login → createqr，然后由它轮询。
    """
    client.cookies.clear()
    r = await client.get(
        f"{PASSPORT}/login",
        params={"fid": "", "newversion": "true", "refer": "https://i.chaoxing.com"},
    )
    uuid = _hidden_value(r.text, "uuid")
    enc = _hidden_value(r.text, "enc")
    if not uuid or not enc:
        raise RuntimeError("学习通登录页改版了：没有取到 uuid/enc")

    img = await client.get(
        f"{PASSPORT}/createqr",
        params={"uuid": uuid, "fid": "-1"},
        headers={"Referer": str(r.url)},
    )
    data = img.content
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        mime = "image/png"
    elif data[:3] == b"\xff\xd8\xff":
        mime = "image/jpeg"
    else:
        raise RuntimeError("学习通没有返回二维码图片")

    return {
        "uuid": uuid,
        "enc": enc,
        "image": f"data:{mime};base64,{base64.b64encode(data).decode()}",
    }


async def poll_qr(client: httpx.AsyncClient, uuid: str, enc: str) -> dict[str, Any]:
    """轮询扫码状态。返回原始 JSON；常见 value：
    {"mes":"未登录","type":"3","status":false}
    {"mes":"验证通过","status":true}
    """
    r = await client.post(
        f"{PASSPORT}/getauthstatus",
        data={"enc": enc, "uuid": uuid},
        headers={
            "User-Agent": UA,
            "Accept": "*/*",
            "X-Requested-With": "XMLHttpRequest",
            "Origin": "https://passport2.chaoxing.com",
            "Referer": f"{PASSPORT}/login?fid=&newversion=true&refer=https%3A%2F%2Fi.chaoxing.com",
        },
    )
    try:
        return r.json()
    except Exception:
        known = {
            "未登录": {"mes": "未登录", "type": "3", "status": False},
            "失效": {"mes": "二维码已失效", "type": "2", "status": False},
        }
        for key, value in known.items():
            if key in r.text:
                return value
        raise RuntimeError(f"扫码状态返回异常：{r.text[:120]}")


async def complete_login(client: httpx.AsyncClient) -> None:
    """扫码确认后，访问跳转页让服务端补全 vc3/_uid/fid 等 Cookie。"""
    await client.get(
        "https://v1.chaoxing.com/backSchool/toLogin",
        params={"source": "num8"},
        headers={"Referer": "https://passport2.chaoxing.com/", "User-Agent": UA},
    )
    await client.get(
        "https://i.chaoxing.com/base",
        params={"ws": "1"},
        headers={"Referer": "https://i.chaoxing.com/", "User-Agent": UA},
    )


# ---------------------------------------------------------------------------
# 个人信息 + 课程列表
# ---------------------------------------------------------------------------

def parse_profile(page: str) -> dict[str, Any] | None:
    doc = LH.fromstring(page)
    name = ""
    for xp in (
        "//p[contains(@class,'user-name')]",
        "//h3[contains(@class,'user-name')]",
        "//h3[starts-with(@aria-label,'账号：')]",
        "//*[contains(@class,'user-name')]",
    ):
        vals = [norm(v) for v in doc.xpath(f"{xp}//text()" if xp.endswith("]") else xp)]
        vals += [norm(v) for v in doc.xpath(f"{xp}/@aria-label")]
        vals = [v.replace("账号：", "").strip() for v in vals if v and v.strip()]
        if vals:
            name = vals[0]
            break
    if not name:
        return None

    avatar = ""
    for xp in (
        "//img[contains(@class,'head-img')]/@src",
        "//img[contains(@class,'icon-head')]/@src",
        "//img[contains(@class,'avatar')]/@src",
    ):
        vals = doc.xpath(xp)
        if vals:
            avatar = vals[0]
            break
    if avatar.startswith("//"):
        avatar = "https:" + avatar
    elif avatar.startswith("/"):
        avatar = "https://i.chaoxing.com" + avatar

    uid = ""
    fid = ""
    m = re.search(r"var\s+uid\s*=\s*['\"](\d+)['\"]", page)
    if m:
        uid = m.group(1)
    m = re.search(r"var\s+fid\s*=\s*['\"](\d+)['\"]", page) or re.search(
        r"siteFid\s*=\s*['\"](\d+)['\"]", page
    )
    if m:
        fid = m.group(1)
    if not uid:
        m = re.search(r"photo\.chaoxing\.com/p/(\d+)_", page)
        if m:
            uid = m.group(1)
    return {"name": name, "avatar": avatar, "uid": uid, "fid": fid}


async def fetch_profile(client: httpx.AsyncClient) -> dict[str, Any] | None:
    r = await client.get(
        "https://i.chaoxing.com/base",
        params={"ws": "1"},
        headers={"Referer": "https://i.chaoxing.com/", "User-Agent": UA},
    )
    if _looks_logged_out(r):
        return None
    return parse_profile(r.text)


def _course_cards(page: str) -> list[dict[str, Any]]:
    doc = LH.fromstring(page)
    cards = doc.xpath(
        "//div[contains(@class,'course') and contains(@class,'learnCourse')]"
    )
    out: list[dict[str, Any]] = []

    def first(node: Any, xp: str) -> str:
        vals = [norm(v) for v in node.xpath(xp) if isinstance(v, str) and norm(v)]
        return vals[0] if vals else ""

    for c in cards:
        def hidden(cls: str) -> str:
            vals = c.xpath(f".//input[contains(@class,'{cls}')]/@value")
            return vals[0].strip() if vals else ""

        name = first(c, ".//span[contains(@class,'course-name')]/@title") or first(
            c, ".//span[contains(@class,'course-name')]/text()"
        )
        if not name:
            continue
        href = ""
        hs = c.xpath(".//h3//a/@href")
        if hs:
            href = hs[0]
        if not href:
            hs = c.xpath(".//a[contains(@href,'stucoursemiddle')]/@href")
            if hs:
                href = hs[0]
        if href.startswith("//"):
            href = "https:" + href
        elif href.startswith("/"):
            href = "https://mooc1.chaoxing.com" + href

        cover = ""
        imgs = c.xpath(".//div[contains(@class,'course-cover')]//img/@src")
        if imgs:
            cover = imgs[0]
        if cover.startswith("//"):
            cover = "https:" + cover
        cover = cover.replace("http://", "https://", 1)

        ps = [norm(p) for p in c.xpath(".//div[contains(@class,'course-info')]//p/text()")]
        ps = [p for p in ps if p]
        school = first(c, ".//p[contains(@class,'color2')]/@title")
        teacher = first(c, ".//p[contains(@class,'color3')]/@title")
        if not school and len(ps) >= 1:
            school = ps[0]
        if not teacher and len(ps) >= 2:
            teacher = ps[1]
        date_text = ""
        for p in ps:
            if "开课时间" in p:
                date_text = p.split("开课时间", 1)[1].lstrip("：: ").strip()
        if not date_text:
            m = re.search(r"开课时间[：:]\s*([^\s<]+)", " ".join(ps))
            if m:
                date_text = m.group(1)
        # 有些校内课只给了教师、没有学校字段（备用的 ps 列表会错把教师当学校）
        if teacher and school == teacher:
            school = ""
        if not school:
            school = "湖南科技大学"

        out.append(
            {
                "id": f"{hidden('courseId')}_{hidden('clazzId')}",
                "courseId": hidden("courseId"),
                "clazzId": hidden("clazzId"),
                "cpi": hidden("curPersonId"),
                "name": name,
                "teacher": teacher,
                "school": school,
                "date": date_text,
                "cover": cover,
                "href": href,
            }
        )
    return out


async def fetch_courses(client: httpx.AsyncClient) -> list[dict[str, Any]] | None:
    """返回课程列表；登录失效返回 None。"""
    form = {
        "courseType": "1",
        "courseFolderId": "0",
        "query": "",
        "pageHeader": "-1",
        "single": "0",
        "superstarClass": "0",
        "isFirefly": "0",
        "courseLevelLabelId": "0",
        "fid": "",
        "from": "",
    }
    r = await client.post(COURSE_LIST_URL, data=form, headers=XHR_HEADERS)
    if _looks_logged_out(r):
        return None
    text = r.text
    if "passport2.chaoxing.com/login" in text and "learnCourse" not in text:
        return None
    courses = _course_cards(text)
    if not courses and "暂无课程" not in text and "course" not in text.lower():
        return None
    # 有些账号没有课程，页面会给出“暂无课程”，这时是合法空列表
    return courses


async def fetch_job_info(client: httpx.AsyncClient, courses: list[dict[str, Any]]) -> dict[str, Any]:
    pairs = [f"{c['clazzId']}_{c['cpi']}" for c in courses if c.get("clazzId") and c.get("cpi")]
    if not pairs:
        return {}
    try:
        r = await client.get(
            JOB_INFO_URL,
            params={"clazzPersonStr": ",".join(pairs)},
            headers={**XHR_HEADERS, "Referer": "https://mooc2-ans.chaoxing.com/visit/interaction"},
        )
        data = r.json()
    except Exception:
        return {}
    out: dict[str, Any] = {}
    for row in data.get("jobArray", []) or []:
        try:
            out[str(row.get("clazzId"))] = {
                "finish": int(row.get("jobFinishCount") or 0),
                "count": int(row.get("jobCount") or 0),
                "rate": float(row.get("jobRate") or 0),
            }
        except Exception:
            continue
    return out


def attach_jobs(courses: list[dict[str, Any]], jobs: dict[str, Any]) -> None:
    for c in courses:
        j = jobs.get(str(c.get("clazzId")))
        if j:
            c["progress"] = j
        else:
            c["progress"] = None


# ---------------------------------------------------------------------------
# 课程详情：章节目录
# ---------------------------------------------------------------------------

_CUR_ID_RE = re.compile(r"^cur(\d+)$")

_TITLE_CLASSES = ("clicktitle", "catalog_name", "chapter_title", "chapter_text", "chapter-name")


def _belongs_to(el: Any, node: Any) -> bool:
    """el 是否属于 node 自身（而不是 node 里面更深一层的 chapter_item）。"""
    p = el.getparent()
    while p is not None and p is not node:
        if "chapter_item" in (p.get("class") or ""):
            return False
        p = p.getparent()
    return p is node


def _own_title(node: Any) -> str:
    """只取节点自身的标题，避免把子章节文字拼进来。"""
    for cls in _TITLE_CLASSES:
        for el in node.xpath(f".//*[contains(@class,'{cls}')]"):
            if not _belongs_to(el, node):
                continue
            txt = norm(el.text_content())
            if txt:
                return txt[:180]
            title = norm(el.get("title"))
            if title:
                return title[:180]
    t = norm(node.get("title"))
    if t:
        return t[:180]
    # 兜底：如 <a class="clicktitle"><span title="章节名">...</span></a>
    for el in node.xpath(".//*[@title]"):
        if _belongs_to(el, node):
            t = norm(el.get("title"))
            if t:
                return t[:180]
    return ""


def _own_num(node: Any) -> str:
    for el in node.xpath(".//*[contains(@class,'catalog_sbar')]"):
        if _belongs_to(el, node):
            return norm(el.text_content())[:24]
    return ""


def _is_leaf(node: Any) -> bool:
    return bool(_CUR_ID_RE.match((node.get("id") or "").strip()))


def _chapter_url(cid: str, course_id: str, clazz_id: str, enc: str, cpi: str) -> str:
    if not enc:
        return ""
    q = {
        "chapterId": cid,
        "courseId": course_id,
        "clazzid": clazz_id,
        "enc": enc,
        "mooc2": "1",
    }
    if cpi:
        q["cpi"] = cpi
    return f"{COURSE_HOME}?{urllib.parse.urlencode(q)}"


_CHAPTER_ITEM_XP = "contains(concat(' ', normalize-space(@class), ' '), ' chapter_item ')"
_CATALOG_NAME_XP = "contains(concat(' ', normalize-space(@class), ' '), ' catalog_name ')"
_CATALOG_ITEM_XP = "contains(concat(' ', normalize-space(@class), ' '), ' catalog_item ')"


def _has_ancestor_chapter_item(node: Any) -> bool:
    return bool(node.xpath(f"ancestor::*[{_CHAPTER_ITEM_XP}]"))


def _catalog_num(node: Any) -> str:
    """一级章节的序号（catalog_num 里的 em，如 1）。"""
    for xp in (
        ".//*[contains(@class,'catalog_num')]//em//text()",
        ".//*[contains(@class,'catalog_num')]//text()",
        "preceding-sibling::*[contains(@class,'catalog_num')][1]//em//text()",
        "preceding-sibling::*[contains(@class,'catalog_num')][1]//text()",
        "../*[contains(@class,'catalog_num')]//em//text()",
        "../*[contains(@class,'catalog_num')]//text()",
    ):
        for v in node.xpath(xp):
            t = norm(v)
            m = re.search(r"(\d+)", t)
            if m:
                return m.group(1)
    return ""


def _leaf_status(node: Any) -> tuple[bool, bool, int]:
    """返回 (已完成, 未解锁/未开放, 待完成任务点数)。"""
    txt = norm(node.text_content())
    done = bool(
        node.xpath(".//*[contains(@class,'icon_yiwanc')] | .//*[contains(@class,'icon_Completed')]")
    )
    pending = 0
    for v in node.xpath(".//*[contains(@class,'catalog_points_yi')]//text()"):
        m = re.search(r"(\d+)", v or "")
        if m:
            pending = int(m.group(1))
            break
    cls_all = " ".join(node.xpath(".//@class")) + " " + (node.get("class") or "")
    locked = bool(re.search(r"(?:^|[\s_-])lock", cls_all.lower())) or ("未解锁" in txt) or ("暂未开放" in txt)
    return done, locked, (0 if done else pending)


def _parse_chapters_new(doc: Any, course_id: str, clazz_id: str, enc: str, cpi: str) -> list[dict[str, Any]]:
    """新版学生端（2025-2026）：

    - `div.chapter_item[id=cur<knowledgeId>]` 才是可学节点（knowledgeId 即 chapterId）；
    - 一级章节标题在 `div.catalog_name`（配 `div.catalog_num`），不是 chapter_item；
    - 完成态看 `icon_yiwanc`，待完成任务点数看 `catalog_points_yi`；
    - 旧一点的页面用不带 cur 的 chapter_item 外壳当分组，这里做兼容。
    """
    nodes = doc.xpath(f"//*[{_CHAPTER_ITEM_XP} or {_CATALOG_NAME_XP} or {_CATALOG_ITEM_XP}]")
    cat_groups = [
        n
        for n in nodes
        if "catalog_name" in (n.get("class") or "") and not _has_ancestor_chapter_item(n)
    ]
    use_cat = bool(cat_groups)
    out: list[dict[str, Any]] = []
    seen: set[str] = set()
    seen_groups: set[str] = set()

    def add_group(title: str) -> None:
        title = (title or "").strip()[:120]
        if not title or title in seen_groups:
            return
        seen_groups.add(title)
        out.append(
            {
                "id": "",
                "title": title,
                "level": 0,
                "group": True,
                "done": False,
                "locked": False,
                "pending": 0,
                "url": "",
            }
        )

    for node in nodes:
        cls = node.get("class") or ""
        own_id = (node.get("id") or "").strip()
        m = _CUR_ID_RE.match(own_id)

        if m:
            cid = m.group(1)
            if cid in seen:
                continue
            seen.add(cid)
            title = _own_title(node) or f"章节 {cid}"
            num = _own_num(node)
            if num and not title.startswith(num):
                title = f"{num} {title}"
            done, locked, pending = _leaf_status(node)
            out.append(
                {
                    "id": cid,
                    "title": title,
                    "level": 0,
                    "group": False,
                    "done": done,
                    "locked": locked,
                    "pending": pending,
                    "url": _chapter_url(cid, course_id, clazz_id, enc, cpi),
                }
            )
            continue

        if "catalog_name" in cls:
            if _has_ancestor_chapter_item(node):
                continue
            title = _own_title(node)
            if not title:
                continue
            num = _catalog_num(node)
            if num:
                prefix = f"第{num}章"
                if not title.startswith(prefix) and not title.startswith("第"):
                    if title.startswith(num):
                        title = f"{prefix} {title[len(num):].strip()}"
                    else:
                        title = f"{prefix} {title}"
            add_group(title)
            continue

        # 其余：没有 cur id 的 chapter_item —— 一级章节标题（div.catalog_num em + catalog_name）。
        # 注意：它和下面的小节是兄弟节点（同在 chapter_unit 里），并不互相嵌套。
        if use_cat:
            continue
        title = _own_title(node)
        if not title:
            continue
        num = _catalog_num(node) or _own_num(node)
        if num:
            prefix = f"第{num}章"
            if not title.startswith(prefix) and not title.startswith("第"):
                if title.startswith(num):
                    title = f"{prefix} {title[len(num):].strip()}"
                else:
                    title = f"{prefix} {title}"
        add_group(title)

    return out


def _parse_chapters_legacy(doc: Any, course_id: str, clazz_id: str, enc: str, cpi: str) -> list[dict[str, Any]]:
    """旧版结构兜底：没有 cur 节点时，把所有 chapter_item 当成章节。"""
    nodes = doc.xpath("//*[contains(concat(' ', normalize-space(@class), ' '), ' chapter_item ')]")
    out: list[dict[str, Any]] = []
    seen: set[str] = set()
    for node in nodes:
        cid = None
        for raw in [node.get("id")] + node.xpath(".//@id"):
            if not raw:
                continue
            m = re.search(r"(\d{5,})", str(raw))
            if m:
                cid = m.group(1)
                break
        if not cid or cid in seen:
            continue
        seen.add(cid)
        title = _own_title(node) or f"章节 {cid}"
        num = _own_num(node)
        if num and not title.startswith(num):
            title = f"{num} {title}"
        level = 0
        p = node.getparent()
        while p is not None:
            if "chapter_item" in (p.get("class") or ""):
                level += 1
            p = p.getparent()
        done, locked, pending = _leaf_status(node)
        out.append(
            {
                "id": cid,
                "title": title,
                "level": min(level, 3),
                "group": False,
                "done": done,
                "locked": locked,
                "pending": pending,
                "url": _chapter_url(cid, course_id, clazz_id, enc, cpi),
            }
        )
    return out


def parse_chapters(
    doc: Any, course_id: str, clazz_id: str, enc: str = "", cpi: str = ""
) -> list[dict[str, Any]]:
    """解析学生端章节目录。返回扁平列表；group=True 的行是章分组标题。"""
    nodes = doc.xpath("//*[contains(concat(' ', normalize-space(@class), ' '), ' chapter_item ')]")
    if any(_is_leaf(n) for n in nodes):
        return _parse_chapters_new(doc, course_id, clazz_id, enc, cpi)
    return _parse_chapters_legacy(doc, course_id, clazz_id, enc, cpi)


async def fetch_course_detail(
    client: httpx.AsyncClient,
    course: dict[str, Any],
    debug_dir: str | None = None,
) -> dict[str, Any]:
    """进入一门课，拿到章节目录。"""
    course_id = str(course.get("courseId") or "")
    clazz_id = str(course.get("clazzId") or "")
    href = course.get("href") or ""
    result: dict[str, Any] = {
        "ok": False,
        "course": course,
        "chapters": [],
        "openUrl": href,
        "error": "",
    }

    def dump(tag: str, text: str, final_url: str = "") -> None:
        if not debug_dir:
            return
        try:
            import os

            os.makedirs(debug_dir, exist_ok=True)
            p = os.path.join(debug_dir, f"{course_id}_{tag}.html")
            with open(p, "w", encoding="utf-8", errors="replace") as f:
                f.write(f"<!-- URL: {final_url} -->\n")
                f.write(text)
        except Exception:
            pass

    try:
        r = await client.get(
            href,
            headers={**CX_HEADERS, "Referer": "https://i.chaoxing.com/"},
        )
        final_url = str(r.url)
        page = r.text
        # “在学习通打开 / 打开课程主页”永远用课程中间页链接：每次点开都会重新换取新鲜 enc
        result["openUrl"] = href or final_url
        if _looks_logged_out(r):
            result["error"] = "登录状态已失效，请重新扫码登录"
            result["needLogin"] = True
            return result

        qs = urllib.parse.parse_qs(urllib.parse.urlsplit(final_url).query)
        # 新流程：课程跳转页里藏着 enc / openc / workEnc / t
        enc = _hidden_value(page, "enc") or (qs.get("enc") or qs.get("stuenc") or [""])[0] or _js_value(page, "enc")
        oldenc = _hidden_value(page, "oldenc") or ""
        openc = _hidden_value(page, "openc") or (qs.get("openc") or [""])[0] or _js_value(page, "openc")
        work_enc = _hidden_value(page, "workEnc") or (qs.get("workEnc") or [""])[0] or _js_value(page, "workEnc")
        hidden_t = _hidden_value(page, "t") or (qs.get("t") or [""])[0]
        cpi = (qs.get("cpi") or [str(course.get("cpi") or "")])[0]
        # 关键：studentstudy 章节页认的是 oldenc（或 studentcourse 页里的 enc），
        # 不是课程首页当前这个会轮换的 enc —— 用错就会「enc校验失败」。
        link_enc = oldenc or enc

        doc = LH.fromstring(page)
        promise_page = ("在线学习诚信承诺书" in page) or ("开始学习" in page and "承诺" in page)
        # 有的版本课程首页本身就是章节目录
        chapters = parse_chapters(doc, course_id, clazz_id, link_enc, cpi)

        if not chapters:
            now_ms = str(int(time.time() * 1000))
            base: dict[str, str] = {
                "courseid": course_id,
                "clazzid": clazz_id,
                "ut": "s",
            }
            if cpi:
                base["cpi"] = cpi

            def with_opt(extra: dict[str, str]) -> dict[str, str]:
                d = dict(base)
                for k, v in extra.items():
                    if v:
                        d[k] = v
                return d

            variants: list[tuple[str, dict[str, str]]] = [
                (
                    "new",
                    with_opt(
                        {
                            "enc": enc,
                            "openc": openc,
                            "fromMiddle": "1",
                            "t": hidden_t or now_ms,
                        }
                    ),
                ),
                (
                    "new_nowt",
                    with_opt(
                        {
                            "enc": enc,
                            "openc": openc,
                            "fromMiddle": "1",
                            "t": now_ms,
                        }
                    ),
                ),
                (
                    "enc_only",
                    with_opt({"enc": enc, "fromMiddle": "1", "t": now_ms}),
                ),
                (
                    "legacy",
                    with_opt({"stuenc": enc, "t": hidden_t or now_ms}),
                ),
                ("minimal", dict(base)),
            ]

            last_page2 = ""
            for tag, params in variants:
                r2 = await client.get(
                    STUDENT_COURSE_URL,
                    params=params,
                    headers={**CX_HEADERS, "Referer": final_url or "https://i.chaoxing.com/"},
                )
                if _looks_logged_out(r2):
                    result["error"] = "登录状态已失效，请重新扫码登录"
                    result["needLogin"] = True
                    return result
                page2 = r2.text
                last_page2 = page2
                # studentcourse 页里的隐藏 enc 才是 studentstudy 能通过校验的那一个
                sc_enc = _hidden_value(page2, "enc") or oldenc or enc
                chapters = parse_chapters(LH.fromstring(page2), course_id, clazz_id, sc_enc, cpi)
                if chapters:
                    page = page2
                    link_enc = sc_enc
                    break
                dump(f"fail_studentcourse_{tag}", page2, str(r2.url))

            if not chapters:
                dump("fail_studentstudy", r.text, final_url)
                if "没有此页面访问权限" in last_page2:
                    result["error"] = "学习通拒绝访问章节页（签名校验失败），请重试或回到课程页重新进入"
                    return result
                if "无效的参数" in last_page2:
                    result["error"] = "学习通章节页提示「无效的参数」（enc/t 可能已过期），请重试"
                    return result
                if promise_page:
                    result["needPromise"] = True
                    result["error"] = (
                        "这门课还停在《在线学习诚信承诺书》页面：请先点「在学习通打开」→ 签承诺书 → 点「开始学习」，"
                        "签完再回来点「重试」。"
                    )
                    return result
                if "暂无章节内容" in last_page2:
                    result["error"] = (
                        "学习通里这门课显示「暂无章节内容」：可能老师还没发布，或需要先在学习通里点「开始学习」完成课程引导。"
                    )
                    return result

        if not chapters:
            if promise_page:
                result["needPromise"] = True
                result["error"] = (
                    "这门课还停在《在线学习诚信承诺书》页面：请先点「在学习通打开」→ 签承诺书 → 点「开始学习」，"
                    "签完再回来点「重试」。"
                )
                return result
            result["error"] = "没有解析到章节目录，可能这门课还没有发布章节，或学习通页面改版了"
            return result

        leaves = [c for c in chapters if not c.get("group")]
        result["ok"] = True
        result["chapters"] = chapters
        result["chapterCount"] = len(leaves)
        result["enc"] = link_enc
        result["openc"] = openc
        result["workEnc"] = work_enc
        return result
    except httpx.HTTPError as e:
        result["error"] = f"访问学习通失败：{type(e).__name__} {str(e)[:80]}"
        return result
    except Exception as e:  # noqa: BLE001
        result["error"] = f"读取课程章节失败：{type(e).__name__} {str(e)[:80]}"
        return result


# ---------------------------------------------------------------------------
# 课程资料 / 作业 / 考试 / 通知（只读）
# 实测 2026-12-24：见 README 与 D:\_tmp_dsh\cx_extras\REPORT.md
# ---------------------------------------------------------------------------

WORK_LIST_URL = "https://mooc1.chaoxing.com/mooc2/work/list"
EXAM_LIST_URL = "https://mooc1.chaoxing.com/exam-ans/mooc2/exam/exam-list"
EXAM_LOOK_URL = "https://mooc1.chaoxing.com/mooc-ans/exam/test/look"
COURSE_DATA_URL = "https://mooc2-ans.chaoxing.com/mooc2-ans/coursedata/stu-datalist"
COURSE_DATA_PREVIEW_URL = "https://mooc2-ans.chaoxing.com/mooc2-ans/coursedata/get-preview-url"
COURSE_NOTICES_URL = "https://mooc2-ans.chaoxing.com/mooc2-ans/mycourse/coursenotices"
NOTICE_LIST_URL = "https://notice.chaoxing.com/pc/notice/getNoticeList"
NOTICE_DETAIL_URL = "https://notice.chaoxing.com/pc/course/notice/{id}/getNoticeDetail"
NOTICE_PAGE = "https://notice.chaoxing.com/pc/notice/{id}/detail"
NOTICE_HEADERS = {
    **CX_HEADERS,
    "Accept": "application/json, text/javascript, */*; q=0.01",
    "X-Requested-With": "XMLHttpRequest",
    "Origin": "https://notice.chaoxing.com",
    "Referer": "https://notice.chaoxing.com/pc/notice/myNotice",
}
_COURSE_REFERER = "https://mooc2-ans.chaoxing.com/mooc2-ans/mycourse/stu"
_DATA_REFERER = "https://mooc2-ans.chaoxing.com/mooc2-ans/coursedata/stu-datalist"


def _course_ids(course: dict) -> tuple[str, str, str]:
    return (
        str(course.get("courseId") or ""),
        str(course.get("clazzId") or ""),
        str(course.get("cpi") or ""),
    )


async def fetch_course_data(client: httpx.AsyncClient, course: dict, folder_id: str | None = None) -> dict[str, Any]:
    """课程资料列表；folder_id 非空时列该文件夹内容。"""
    cid, clz, cpi = _course_ids(course)
    params = {"courseid": cid, "clazzid": clz, "cpi": cpi, "ut": "s"}
    if folder_id:
        params.update({"dataId": str(folder_id), "type": "1"})
    try:
        r = await client.get(COURSE_DATA_URL, params=params, headers={**CX_HEADERS, "Referer": _DATA_REFERER})
    except httpx.HTTPError as e:
        return {"ok": False, "items": [], "error": f"访问资料列表失败：{type(e).__name__}"}
    if _looks_logged_out(r):
        return {"ok": False, "items": [], "error": "登录状态已失效，请重新扫码", "needLogin": True}
    page = r.text
    if "无权限" in page[:3000] and "dataBody_td" not in page:
        return {"ok": False, "items": [], "error": "学习通拒绝访问资料列表"}
    try:
        doc = LH.fromstring(page)
    except Exception:
        return {"ok": False, "items": [], "error": "资料列表解析失败"}
    items: list[dict[str, Any]] = []
    for ul in doc.xpath("//ul[contains(@class,'dataBody_td')]"):
        typ = (ul.get("type") or "").lower()
        data_id = ul.get("id") or ""
        is_dir = typ == "afolder"
        dl = (ul.xpath(".//li[contains(@class,'operate_down')]//a/@href") or [""])[0]
        ext_url = (ul.get("url") or "") if typ == "url" else ""
        obj_id = ul.get("objectid") or ""
        if is_dir:
            kind, open_url = "folder", ""
        elif typ == "zt":
            kind = "book"
            open_url = f"https://mooc1.chaoxing.com/course/{obj_id}.html" if obj_id else ""
        elif typ == "url":
            kind, open_url = "link", ext_url
        elif typ in ("mp4", "video", "svideo"):
            kind, open_url = "video", ""
        else:
            kind, open_url = "file", ""
        items.append({
            "id": data_id,
            "title": ul.get("dataname") or "",
            "type": typ,
            "kind": kind,
            "isFolder": is_dir,
            "size": norm(ul.xpath("string(.//li[contains(@class,'dataBody_size_stu')])")),
            "creator": norm(ul.xpath("string(.//li[contains(@class,'dataBody_creater_stu')])")),
            "time": norm(ul.xpath("string(.//li[contains(@class,'dataBody_time_stu')])")),
            "downloadUrl": dl,
            "openUrl": open_url,
            "externalUrl": ext_url,
        })
    return {"ok": True, "courseId": cid, "folderId": folder_id or "", "total": len(items), "items": items}


async def fetch_course_data_preview(client: httpx.AsyncClient, course: dict, data_id: str) -> dict[str, Any]:
    cid, clz, cpi = _course_ids(course)
    try:
        r = await client.get(
            COURSE_DATA_PREVIEW_URL,
            params={"dataId": data_id, "courseid": cid, "clazzid": clz, "cpi": cpi, "ut": "s"},
            headers={**CX_HEADERS, "Referer": _DATA_REFERER, "X-Requested-With": "XMLHttpRequest"},
        )
        j = r.json()
    except Exception:
        return {"ok": False, "url": "", "error": "预览地址解析失败"}
    return {"ok": bool(j.get("status")), "url": j.get("url") or ""}


async def fetch_works(client: httpx.AsyncClient, course: dict, status: int = 0) -> dict[str, Any]:
    """作业列表（自动翻页合并）。course 需带 workEnc（/api/course 返回）。"""
    cid, clz, cpi = _course_ids(course)
    work_enc = str(course.get("workEnc") or "")
    if not work_enc:
        return {"ok": False, "items": [], "error": "缺少 workEnc：课程页未成功进入（可能停在承诺书）"}
    base_params = {"courseId": cid, "classId": clz, "cpi": cpi, "enc": work_enc}
    if status:
        base_params["status"] = str(status)
    all_items: list[dict[str, Any]] = []
    total = done = 0
    total_pages = 1
    for page in range(1, 7):
        params = dict(base_params)
        if page > 1:
            params["pageNum"] = str(page)
        try:
            r = await client.get(WORK_LIST_URL, params=params, headers={**CX_HEADERS, "Referer": _COURSE_REFERER})
        except httpx.HTTPError as e:
            return {"ok": False, "items": all_items, "error": f"访问作业列表失败：{type(e).__name__}"}
        if _looks_logged_out(r):
            return {"ok": False, "items": [], "error": "登录状态已失效，请重新扫码", "needLogin": True}
        html = r.text
        if "无权限" in html and "bottomList" not in html:
            return {"ok": False, "items": [], "error": "作业列表无权限（workEnc 可能已失效，请重新进入课程）"}
        try:
            doc = LH.fromstring(html)
        except Exception:
            return {"ok": False, "items": all_items, "error": "作业列表解析失败"}
        if not doc.xpath("//div[contains(@class,'bottomList')]"):
            return {"ok": False, "items": all_items, "error": "未识别到作业列表结构，请在官方页面确认"}
        page_items = 0
        for li in doc.xpath("//div[contains(@class,'bottomList')]/ul/li"):
            url = li.get("data") or ""
            if not url:
                continue
            q = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(url).query))
            countdown = norm(li.xpath("string(.//div[contains(@class,'time')])")).replace("剩余", "").strip()
            st = norm(li.xpath("string(.//p[contains(@class,'status')])"))
            code = "todo" if st == "未交" else ("done" if st == "已完成" else st)
            all_items.append({
                "workId": q.get("workId", ""),
                "answerId": q.get("answerId", ""),
                "title": norm(li.xpath("string(.//p[contains(@class,'overHidden2')])")),
                "status": st,
                "statusCode": code,
                "countdown": countdown,
                "url": url,
                "insightUrl": (li.xpath(".//a[contains(@class,'insightBtn')]/@href") or [""])[0],
            })
            page_items += 1
        if page == 1:
            pm = re.search(r"<span>\s*(\d+)\s*/\s*(\d+)\s*</span>", html)
            done = int(pm.group(1)) if pm else 0
            total = int(pm.group(2)) if pm else page_items
            pages_m = re.search(r"pageNum\s*:\s*(\d+)", html)
            total_pages = int(pages_m.group(1)) if pages_m else 1
        if page >= total_pages or page_items == 0:
            break
    return {
        "ok": True,
        "courseId": cid,
        "items": all_items,
        "total": max(total, len(all_items)),
        "done": done,
        "pending": max(0, max(total, len(all_items)) - done),
        "partial": total_pages > 6 or total > len(all_items),
    }


async def fetch_work_detail(client: httpx.AsyncClient, task_url: str) -> dict[str, Any]:
    """按需（只读）：打开一条作业详情/作答页，取作答时间、满分、成绩。"""
    try:
        r = await client.get(task_url, headers={**CX_HEADERS, "Referer": WORK_LIST_URL})
    except httpx.HTTPError as e:
        return {"ok": False, "error": f"打不开作业页：{type(e).__name__}"}
    html = r.text
    if _looks_logged_out(r):
        return {"ok": False, "error": "登录状态已失效", "needLogin": True}
    m = re.search(r"作答时间\s*[:：]?\s*<em>([^<]+)</em>\s*至\s*<em>([^<]+)</em>", html)
    full = re.search(r"满分\s*[:：]?\s*(\d+)", html)
    score = re.search(r'class="(?:resultNum|totalScore[^"]*)"[^>]*>.*?<i[^>]*>\s*([\d.]+)\s*</i>\s*分', html, re.S)
    return {
        "ok": True,
        "isSubmitted": "未提交" not in html and ("已完成" in html or "resultNum" in html or "totalScore" in html),
        "startText": m.group(1) if m else "",
        "endText": m.group(2) if m else "",
        "fullScore": int(full.group(1)) if full else None,
        "score": float(score.group(1)) if score else None,
        "finalUrl": str(r.url),
    }


async def fetch_exams(client: httpx.AsyncClient, course: dict, status: int = 0) -> dict[str, Any]:
    cid, clz, cpi = _course_ids(course)
    params = {"courseid": cid, "clazzid": clz, "cpi": cpi}
    if status:
        params["status"] = str(status)
    try:
        r = await client.get(EXAM_LIST_URL, params=params, headers={**CX_HEADERS, "Referer": _COURSE_REFERER})
    except httpx.HTTPError as e:
        return {"ok": False, "items": [], "error": f"访问考试列表失败：{type(e).__name__}"}
    if _looks_logged_out(r):
        return {"ok": False, "items": [], "error": "登录状态已失效，请重新扫码", "needLogin": True}
    html = r.text
    try:
        doc = LH.fromstring(html)
    except Exception:
        return {"ok": False, "items": [], "error": "考试列表解析失败"}
    if not doc.xpath("//div[contains(@class,'bottomList')]"):
        return {"ok": False, "items": [], "error": "未识别到考试列表结构，请在官方页面确认"}
    rel: dict[str, Any] = {}
    mm = re.search(r"TestRelationInfo\s*=\s*(\{.*?\});", html, re.S)
    if mm:
        try:
            rel = json.loads(mm.group(1))
        except Exception:
            rel = {}
    list_url = EXAM_LIST_URL + "?" + urllib.parse.urlencode({"courseid": cid, "clazzid": clz, "cpi": cpi})
    items: list[dict[str, Any]] = []
    unparsed = 0
    for li in doc.xpath("//div[contains(@class,'bottomList')]/ul/li"):
        onclick = " ".join(li.xpath(".//*[@onclick]/@onclick"))
        title = norm(li.xpath("string(.//p[contains(@class,'overHidden2')])"))
        st = norm(li.xpath("string(.//p[contains(@class,'status')])"))
        tip = (li.xpath(".//div[contains(@class,'span_tip')]/@title") or [""])[0]
        countdown = ""
        cm = re.search(r"剩余([\d小时分钟]+)", " ".join(li.text_content().split()))
        if cm:
            countdown = cm.group(1)
        item: dict[str, Any] = {
            "examId": "", "title": title, "status": st,
            "statusCode": {"未开始": "not_started", "待做": "available", "已完成": "done"}.get(st, st),
            "tip": tip, "countdown": countdown, "endTime": "", "durationMin": None,
            "url": list_url, "answerUrl": "",
        }
        m = re.search(
            r"goTest\('([^']+)',\s*(\d+),\s*(\d+),\s*'([^']+)',\s*(\d+),\s*(true|false),\s*'([^']*)',\s*'([^']*)'\)",
            onclick,
        )
        if m:
            item["examId"] = m.group(2)
            item["endTime"] = m.group(4)
            item["durationMin"] = (rel.get(item["examId"]) or {}).get("limitTime")
        else:
            vm = re.search(r"viewExamAnswer\('(\d+)','(\d+)'\)", onclick)
            if vm:
                item["examId"] = vm.group(1)
                item["answerUrl"] = (
                    f"{EXAM_LOOK_URL}?courseId={cid}&classId={clz}&examId={vm.group(1)}&examAnswerId={vm.group(2)}&cpi={cpi}"
                )
                item["durationMin"] = (rel.get(item["examId"]) or {}).get("limitTime")
        if item["examId"]:
            items.append(item)
        elif title:
            unparsed += 1
    return {"ok": True, "courseId": cid, "items": items, "partial": bool(unparsed)}


async def fetch_notices(client: httpx.AsyncClient, max_pages: int = 2) -> dict[str, Any]:
    """学习通「通知中心」列表（全账号，倒序；用 cursor lastValue 翻页）。"""
    all_items: list[dict[str, Any]] = []
    last_value = ""
    seen: set[str] = set()
    last_id = ""
    has_more = False
    partial = False
    for _ in range(max(1, max_pages)):
        data = {"type": "0", "notice_type": "0", "lastValue": last_value, "sort": "0"}
        try:
            r = await client.post(NOTICE_LIST_URL, data=data, headers=NOTICE_HEADERS)
            j = r.json()
        except Exception:
            if not all_items:
                return {"ok": False, "items": [], "error": "通知列表解析失败（可能登录已失效）"}
            partial = True
            break
        if not j.get("status"):
            if not all_items:
                return {"ok": False, "items": [], "error": str(j.get("msg") or "通知列表请求失败")}
            partial = True
            break
        nd = j.get("notices") or {}
        arr = nd.get("list") or []
        for x in arr:
            idc = str(x.get("idCode") or "")
            if not idc or idc in seen:
                continue
            seen.add(idc)
            content = str(x.get("content") or "")
            course_name = ""
            m = re.search(r"课程名称\s*[:：]\s*([^\r\n]+)", content)
            if m:
                course_name = m.group(1).strip()
            atts: list[dict[str, Any]] = []
            try:
                for a in json.loads(x.get("attachment") or "[]"):
                    w = (a or {}).get("att_web") or {}
                    atts.append({
                        "type": a.get("attachmentType"),
                        "kind": w.get("examOrWork") or "",
                        "courseId": str(w.get("courseId") or ""),
                        "classId": str(w.get("clazzId") or ""),
                        "examOrWorkId": str(w.get("examOrWorkId") or ""),
                    })
            except Exception:
                pass
            all_items.append({
                "idCode": idc,
                "title": x.get("title") or "",
                "sender": x.get("createrName") or "",
                "sendTime": x.get("sendTime") or "",
                "isRead": (True if str(x.get("isread")).lower() in ("1", "true") else
                           False if str(x.get("isread")).lower() in ("0", "false") else None),
                "sourceType": x.get("sourceType"),
                "summary": " ".join(content.split())[:220],
                "courseName": course_name,
                "url": NOTICE_PAGE.format(id=idc),
                "attachments": atts,
            })
        last_id = str(nd.get("lastGetId") or "")
        has_more = bool(last_id) and str(nd.get("lastPage")) != "1"
        if not arr or not last_id or not has_more:
            break
        last_value = last_id
    return {"ok": True, "items": all_items, "lastGetId": last_id, "hasMore": has_more, "partial": partial}


async def fetch_notice_detail(client: httpx.AsyncClient, id_code: str) -> dict[str, Any]:
    try:
        r = await client.get(NOTICE_DETAIL_URL.format(id=id_code), headers=NOTICE_HEADERS)
        m = (r.json() or {}).get("msg") or {}
    except Exception:
        m = {}
    return {
        "ok": bool(m),
        "idCode": m.get("idCode") or id_code,
        "title": m.get("title") or "",
        "sender": m.get("createrName") or "",
        "sendTime": m.get("sendTime") or "",
        "content": m.get("content") or "",
        "html": m.get("rtf_content") or "",
        "url": NOTICE_PAGE.format(id=id_code),
    }


async def fetch_course_notice(client: httpx.AsyncClient, course: dict) -> dict[str, Any]:
    """课程须知（开课时间 / 考试时间 / 考核标准）。"""
    cid, clz, cpi = _course_ids(course)
    try:
        r = await client.get(
            COURSE_NOTICES_URL,
            params={"courseId": cid, "clazzId": clz, "cpi": cpi},
            headers={**CX_HEADERS, "Referer": _COURSE_REFERER},
        )
    except httpx.HTTPError as e:
        return {"ok": False, "text": "", "items": [], "error": f"访问课程须知失败：{type(e).__name__}"}
    try:
        doc = LH.fromstring(r.text)
    except Exception:
        return {"ok": False, "text": "", "items": [], "error": "课程须知解析失败"}
    text = norm(doc.xpath("string(//div[contains(@class,'course-content-dialog')])"))
    items: list[dict[str, str]] = []
    for li in doc.xpath("//div[contains(@class,'course-content-dialog')]//li"):
        label = norm(li.xpath("string(.//div[contains(@class,'label')])"))
        val = norm(li.xpath("string(.//div[contains(@class,'right-box')])"))
        if label or val:
            items.append({"label": label, "text": val})
    return {"ok": bool(text), "text": text, "items": items}
