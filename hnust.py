"""湖南科技大学公开页面抓取（官网首页 + 本科生院）。

只抓公开的新闻/通知标题、日期、链接，以及官网页面的简介文字；
不涉及任何登录或个人信息。抓取失败时使用上次缓存的 JSON。
"""

from __future__ import annotations

import asyncio
import json
import re
import time
from datetime import datetime
from pathlib import Path
from urllib.parse import urljoin

import httpx
from lxml import html as LH

WWW = "https://www.hnust.edu.cn/"
JWC = "https://jwc.hnust.edu.cn/"

UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)
HEADERS = {
    "User-Agent": UA,
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "zh-CN,zh;q=0.9",
}

INTRO = (
    "湖南科技大学肇始于1949年成立的湘北建设学院，2003年由湘潭工学院与湘潭师范学院合并组建而成，"
    "是湖南省人民政府与自然资源部共建高校、湖南省人民政府与国家国防科技工业局共建高校、"
    "湖南省“双一流”建设高校。学校现有21个教学院和潇湘学院（独立学院），"
    "工程学、化学、计算机科学、材料科学、地球科学、环境/生态学、社会科学总论等7个学科进入ESI全球排名前1%。"
)

MOTTO = "唯实惟新，至诚致志"

LINKS = [
    {"title": "学校官网", "desc": "www.hnust.edu.cn", "url": "https://www.hnust.edu.cn/", "tag": "官方"},
    {"title": "融合门户", "desc": "统一身份认证入口", "url": "https://i.hnust.edu.cn/", "tag": "办事"},
    {"title": "教务系统", "desc": "kdjw.hnust.edu.cn", "url": "https://kdjw.hnust.edu.cn/", "tag": "教务"},
    {"title": "本科生院", "desc": "jwc.hnust.edu.cn", "url": "https://jwc.hnust.edu.cn/", "tag": "教务"},
    {"title": "图书馆", "desc": "馆藏 · 数据库 · 借阅", "url": "https://lib.hnust.edu.cn/", "tag": "学习"},
    {"title": "中国知网", "desc": "CNKI · 期刊 / 学位论文", "url": "https://www.cnki.net/", "tag": "学习"},
    {"title": "校园风光", "desc": "VR 与校园影像", "url": "https://www.hnust.edu.cn/zjkd/xyfg/index.htm", "tag": "校园"},
    {"title": "校园地图", "desc": "桃园路 · 湘潭", "url": "https://www.hnust.edu.cn/zjkd/xydt/index.htm", "tag": "校园"},
    {"title": "校历查询", "desc": "教学周历", "url": "https://jwc.hnust.edu.cn/sylm/jxrl/index.htm", "tag": "教务"},
    {"title": "智慧学工", "desc": "学工系统", "url": "https://xgxt.hnust.edu.cn/xsfw/sys/xggzptapp/*default/syindex.do#/lbsy", "tag": "办事"},
    {"title": "WebVPN", "desc": "校外访问校内资源", "url": "https://webvpn.hnust.edu.cn/login", "tag": "网络"},
]

SERVICES_FALLBACK = [
    {"title": "课程成绩查询", "url": "https://kdjw.hnust.edu.cn/jsxsd/sso.jsp?jumpUrl=/kscj/cjcx_frm"},
    {"title": "学生个人课表", "url": "https://kdjw.hnust.edu.cn/jsxsd/sso.jsp?jumpUrl=/xskb/xskb_list.do"},
    {"title": "考试安排查询", "url": "https://kdjw.hnust.edu.cn/jsxsd/sso.jsp?jumpUrl=/xsks/xsksap_query"},
    {"title": "学生课程评价", "url": "https://kdjw.hnust.edu.cn/jsxsd/sso.jsp?jumpUrl=/xspj/xspj_find.do"},
    {"title": "创新学分申报", "url": "https://kdjw.hnust.edu.cn/jsxsd/sso.jsp?jumpUrl=/pyfa/cxxfsb_query"},
    {"title": "学习教学周历", "url": "https://jwc.hnust.edu.cn/sylm/jxrl/index.htm"},
]

ROOT = Path(__file__).resolve().parent
CACHE_FILE = ROOT / "data" / "hnust_cache.json"


def _norm(s: str | None) -> str:
    return " ".join((s or "").replace("\xa0", " ").split())


def _abs(base: str, href: str) -> str:
    href = (href or "").strip()
    if not href or href.startswith("javascript") or href.startswith("#"):
        return ""
    return urljoin(base, href)


def _month_day(text: str) -> str:
    """把 '12.24 xxx' 的 12.24 变成 12-24。"""
    m = re.match(r"^(\d{1,2})\.(\d{1,2})\s+", text or "")
    if not m:
        return ""
    return f"{int(m.group(1)):02d}-{int(m.group(2)):02d}"


def _strip_leading_date(text: str) -> str:
    return re.sub(r"^\d{1,2}\.\d{1,2}\s+", "", text or "").strip()


def parse_www(page: str) -> dict:
    doc = LH.fromstring(page)
    news: list[dict] = []
    notices: list[dict] = []
    seen_urls: set[str] = set()

    for ul in doc.xpath("//ul[contains(@class,'m-list1')]"):
        for li in ul.xpath("./li"):
            txt = _norm(li.text_content())
            hrefs = li.xpath(".//a/@href")
            if not hrefs:
                continue
            url = _abs(WWW, hrefs[0])
            if not url or url in seen_urls:
                continue
            title = _strip_leading_date(txt)
            if len(title) < 6:
                continue
            seen_urls.add(url)
            item = {"title": title, "date": _month_day(txt), "url": url}
            if "news.hnust.edu.cn" in url:
                news.append(item)
            else:
                notices.append(item)

    # 学术讲座：ul.m-list4（没有固定日期列，保留原文标题）
    lectures: list[dict] = []
    for li in doc.xpath("//ul[contains(@class,'m-list4')]/li"):
        txt = _norm(li.text_content())
        hrefs = li.xpath(".//a/@href")
        if not txt or not hrefs:
            continue
        url = _abs(WWW, hrefs[0])
        if not url:
            continue
        lectures.append({"title": txt, "url": url})

    return {"news": news[:8], "notices": notices[:8], "lectures": lectures[:6]}


def parse_jwc(page: str) -> dict:
    doc = LH.fromstring(page)
    notices: list[dict] = []
    seen: set[str] = set()
    for li in doc.xpath("//ul[contains(@class,'m-list4')]/li"):
        txt = _norm(li.text_content())
        hrefs = li.xpath(".//a/@href")
        if not txt or not hrefs:
            continue
        m = re.match(r"^(.*?)\s+(\d{4}-\d{2}-\d{2})\s*(.*)$", txt)
        if not m:
            continue
        title, date, audience = m.group(1).strip(), m.group(2), m.group(3).strip()
        url = _abs(JWC, hrefs[0])
        if not url or url in seen:
            continue
        seen.add(url)
        notices.append({"title": title, "date": date, "audience": audience, "url": url})

    # 只展示给本科生看的主校区通知：去掉潇湘学院、纯教师通知；保持官网原有时间顺序
    filtered = [
        n
        for n in notices
        if "潇湘学院" not in n["title"]
        and not ("教师" in (n.get("audience") or "") and "学生" not in (n.get("audience") or ""))
    ]
    if len(filtered) < 6:
        filtered = [n for n in notices if "潇湘学院" not in n["title"]] or notices

    services: list[dict] = []
    for ul in doc.xpath("//ul[contains(@class,'m-list1')]"):
        tmp = []
        for li in ul.xpath("./li"):
            hrefs = li.xpath(".//a/@href")
            txt = _norm(li.text_content())
            if not hrefs or not txt:
                continue
            url = _abs(JWC, hrefs[0])
            if "kdjw.hnust.edu.cn" in url or "jwc.hnust.edu.cn" in url:
                tmp.append({"title": txt, "url": url})
        if any("成绩查询" in x["title"] for x in tmp):
            services = tmp
            break

    return {"jwcNotices": filtered[:10], "services": services[:8]}


async def _fetch(client: httpx.AsyncClient, url: str) -> str:
    r = await client.get(url)
    r.raise_for_status()
    # 官网页面声明 UTF-8；个别子站可能是 GBK，兜底
    if "charset=gb" in r.headers.get("content-type", "").lower():
        return r.content.decode("gb18030", errors="replace")
    return r.text


async def fetch_hnust() -> dict:
    """抓取官网和本科生院页面，合并成一个 JSON。"""
    result: dict = {
        "intro": INTRO,
        "motto": MOTTO,
        "links": LINKS,
        "services": SERVICES_FALLBACK,
        "news": [],
        "notices": [],
        "lectures": [],
        "jwcNotices": [],
        "updatedAt": "",
        "sources": {"www": WWW, "jwc": JWC},
        "ok": False,
    }
    errors: list[str] = []
    failed: list[str] = []
    cached = load_cache() or {}
    stamp = datetime.now().strftime("%Y-%m-%d %H:%M")
    source_times = dict(cached.get("sourceUpdatedAt") or {})
    # Older caches don't have per-source timestamps.
    if cached.get("updatedAt") and not source_times:
        source_times = {"www": cached["updatedAt"], "jwc": cached["updatedAt"]}
    async with httpx.AsyncClient(headers=HEADERS, timeout=httpx.Timeout(20.0, connect=10.0), follow_redirects=True) as client:
        responses = await asyncio.gather(
            _fetch(client, WWW), _fetch(client, JWC), return_exceptions=True
        )
    for name, payload, parser, fields in [
        ("www", responses[0], parse_www, ("news", "notices", "lectures")),
        ("jwc", responses[1], parse_jwc, ("jwcNotices", "services")),
    ]:
        try:
            if not isinstance(payload, str):
                raise ValueError(type(payload).__name__)
            parsed = parser(payload)
            # The campus front pages normally contain public news or services.
            # An empty parse after HTML changes/captcha isn't evidence of no news.
            if not any(parsed.get(field) for field in fields):
                raise ValueError("未识别到资讯结构")
            for field in fields:
                if field == "services" and not parsed.get(field):
                    result[field] = cached.get(field) or result[field]
                else:
                    result[field] = parsed.get(field, [])
            source_times[name] = stamp
        except Exception as exc:
            failed.append(name)
            errors.append(("官网" if name == "www" else "本科生院") + "读取失败: " + str(exc)[:80])
            for field in fields:
                if field in cached:
                    result[field] = cached[field]

    result["updatedAt"] = stamp if len(failed) < 2 else cached.get("updatedAt", "")
    result["sourceUpdatedAt"] = source_times
    result["stale"] = bool(failed)
    result["staleSources"] = failed
    result["ok"] = True  # static links/cache are still usable even while offline
    if errors:
        result["errors"] = errors
    if len(failed) < 2:
        save_cache(result)
    return result


def load_cache() -> dict | None:
    try:
        if CACHE_FILE.exists():
            return json.loads(CACHE_FILE.read_text(encoding="utf-8"))
    except Exception:
        return None
    return None


def save_cache(data: dict) -> None:
    try:
        CACHE_FILE.parent.mkdir(parents=True, exist_ok=True)
        tmp = CACHE_FILE.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(CACHE_FILE)
    except Exception:
        pass
