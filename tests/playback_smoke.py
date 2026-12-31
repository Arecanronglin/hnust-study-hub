"""Synthetic page and cross-origin iframe checks; never signs into Chaoxing."""
from pathlib import Path
import os
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect

SCRIPT = (Path(__file__).resolve().parents[1] / "static/hnust-study-autoplay.user.js").read_text(encoding="utf-8")
TOP = "https://mooc1.chaoxing.com/mooc-ans/mycourse/studentstudy?chapterId=1"
FRAME = "https://mooc2-ans.chaoxing.com/ananas/modules/video/index.html"
# No media is fetched. Native playback state is emulated to test the assistant's choices.
VIDEO = '''<div class="video-js"><video width="400" height="220"></video>
<div class="vjs-playback-rate"><div class="vjs-menu"><button class="vjs-menu-item" id="rate1">1×</button><button class="vjs-menu-item" id="rate15">1.5×</button></div></div></div>
<script>
const v = document.querySelector('video');
window.sim = {paused:true, ended:false, currentTime:0, playbackRate:1, plays:0};
for (const k of ['paused','ended','currentTime','playbackRate']) Object.defineProperty(v,k,{get(){return sim[k]},set(v){sim[k]=v},configurable:true});
Object.defineProperty(v,'duration',{get(){return 100}});
v.play = () => {sim.plays++; sim.paused=false; return Promise.resolve()};
v.pause = () => {sim.paused=true};
document.getElementById('rate1').onclick = () => {sim.playbackRate=1};
document.getElementById('rate15').onclick = () => {sim.playbackRate=1.5};
</script>'''
CATALOG = '''<input id="curChapterId" value="1"><div class="posCatalog_select posCatalog_active" id="cur1"><div class="posCatalog_name">当前章节</div><span id="done"></span></div>
<div class="posCatalog_select" id="cur2"><button class="posCatalog_name" onclick="window.advanced=true; document.getElementById('curChapterId').value='2'">下一节</button></div>'''

def page_html(body):
    return "<html><body>" + body + "<script>" + SCRIPT + "</script></body></html>"


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=os.environ.get("HNUST_TEST_CHROMIUM") or None, headless=True, args=["--no-sandbox"])
        page = browser.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        mode = {"remote": False}
        def handle(route):
            u = urlsplit(route.request.url)
            if u.hostname == "mooc1.chaoxing.com":
                inner = f'<iframe src="{FRAME}" width="640" height="420"></iframe>' if mode["remote"] else VIDEO
                route.fulfill(body=page_html(CATALOG + inner), content_type="text/html; charset=utf-8")
            elif u.hostname == "mooc2-ans.chaoxing.com":
                route.fulfill(body=page_html(VIDEO), content_type="text/html; charset=utf-8")
            else:
                route.abort()
        page.route("**/*", handle)
        page.goto(TOP)
        page.locator("[data-hp-toggle]").click()
        page.wait_for_function("sim.plays > 0 && sim.playbackRate === 1.5", timeout=10000)
        # A near-end timestamp must never advance the chapter.
        page.evaluate("sim.currentTime=99.8; document.querySelector('video').dispatchEvent(new Event('timeupdate'))")
        page.wait_for_timeout(2400)
        assert not page.evaluate("Boolean(window.advanced)")
        # Official completion is required before the auto-next click.
        page.evaluate("sim.ended=true; sim.paused=true; document.querySelector('video').dispatchEvent(new Event('ended'))")
        page.wait_for_timeout(2600)
        assert not page.evaluate("Boolean(window.advanced)")
        expect(page.locator("[data-hp-status]")).to_contain_text("未确认")
        # Fresh page with explicit platform completion permits the existing feature.
        page.evaluate("localStorage.clear()")
        page.reload()
        page.locator("[data-hp-toggle]").click()
        page.wait_for_function("sim.plays > 0")
        page.evaluate("document.getElementById('done').className='icon_Completed'; sim.ended=true; sim.paused=true; document.querySelector('video').dispatchEvent(new Event('ended'))")
        page.wait_for_function("Boolean(window.advanced)")
        # Cross-origin iframe receives state, respects the native menu, user stop works.
        mode["remote"] = True
        page.evaluate("localStorage.clear()")
        page.reload()
        page.locator("[data-hp-toggle]").click()
        child = page.frame(url=FRAME)
        assert child is not None
        child.wait_for_function("sim.plays > 0 && sim.playbackRate === 1.5")
        expect(page.locator("[data-hp-status]")).to_contain_text("嵌入播放器")
        page.locator("[data-hp-toggle]").click()
        child.wait_for_function("sim.paused")
        assert not page.evaluate("Boolean(window.advanced)")
        assert not errors, errors
        browser.close()
    print("PASS: real-end handling, confirmed-completion advance, cross-origin player handshake, allowed speed, stop; no real platform calls.")


if __name__ == "__main__":
    main()
