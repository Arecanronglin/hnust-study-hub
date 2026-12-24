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
