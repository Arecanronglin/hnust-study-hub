"""Offline end-to-end checks using the actual userscript with synthetic player pages."""
import os
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect
from playback_smoke import FRAME, TOP, VIDEO, page_html

PAGE = TOP + "&courseId=909&clazzid=100"
MOCK = """
<script>
window.asked = []; window.results = []; window.fail = false; window.delay = 50;
window.answer = 'B';
window.GM_xmlhttpRequest = cfg => {
    if (cfg.url !== 'http://127.0.0.1:8792/api/ai/hint') throw Error('unexpected request');
    asked.push(JSON.parse(cfg.data).question);
    const data = window.fail ? {ok:false,error:'offline'} : {ok:true,
      content:'【建议答案】'+answer+'\\n【解析】选项 A 是干扰项。'};
    // Deliberately deliver late responses even when the caller has cancelled.
    setTimeout(()=>cfg.onload({responseText:JSON.stringify(data)}),window.delay);
    return {abort(){}};
};
function finish(){
    sim.paused=true; sim.ended=true; document.querySelector('video').dispatchEvent(new Event('ended'));
}
</script>
"""
CATALOG = """
<input id="curChapterId" value="1"><div class="chapter_item" id="cur1">1<span id="done"></span></div>
<div class="chapter_item" id="cur2"><button class="chapter_name" onclick="window.switched=(window.switched||0)+1; document.querySelector('#curChapterId').value='2'">2</button><span id="done2"></span></div>
"""
QUIZ = """(kind) => {
  const box = document.createElement('section');
  box.className = 'ans-videoquiz';
  const multi = kind === 'many';
  const choices = kind === 'bool' ? ['错误','正确'] : ['甲','乙','丙'];
  box.innerHTML = '<b>' + (multi ? '多选题' : kind === 'bool' ? '判断题' : '单选题') +
    ' 以下说法哪个正确？</b>' + choices.map((c,i) =>
    '<label><input name="practice" type="' + (multi ? 'checkbox' : 'radio') + '" value="' + i + '">' +
    'ABC'[i] + '. ' + c + '</label>').join('') + '<button>提交答案</button>';
  const btn = box.querySelector('button');
  btn.onclick = () => {
    window.results.push([...box.querySelectorAll(':checked')].map(n=>Number(n.value)));
    if (window.stuck) return;
    if (window.feedback) {
      box.innerHTML = '<span>回答正确</span><button>继续播放</button>';
      box.querySelector('button').onclick = () => box.remove();
    } else box.remove();
  };
  document.body.appendChild(box);
}"""

def main():
    errors = []
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=os.environ.get('HNUST_TEST_CHROMIUM') or None,
                                    headless=True,args=['--no-sandbox'])
        def fresh(remote=False, mode="auto", accept=True):
            page = browser.new_page()
            page.set_default_timeout(8500)
            page.on('pageerror',lambda exc: errors.append(str(exc)))
            page.on('dialog',lambda dialog: dialog.accept() if accept else dialog.dismiss())
            def route(r):
                u = urlsplit(r.request.url)
                if u.hostname == 'mooc1.chaoxing.com':
                    frame = f'<iframe src="{FRAME}" width="640" height="420"></iframe>'
                    r.fulfill(body=page_html(MOCK+CATALOG+(frame if remote else VIDEO)),
                              content_type='text/html; charset=utf-8')
                elif r.request.url == FRAME:
                    r.fulfill(body=page_html(MOCK+VIDEO), content_type='text/html; charset=utf-8')
                else:
                    r.abort()
            page.route('**/*',route)
            page.goto(PAGE)
            expect(page.locator('[data-hp-mode]')).to_have_value('hint')
            page.locator('[data-hp-mode]').press('ArrowDown' if mode=='auto' else 'ArrowUp')
            expect(page.locator('[data-hp-mode]')).to_have_value(mode if accept else 'hint')
            page.locator('[data-hp-toggle]').click()
            deck = page.frame(url=FRAME) if remote else page
            deck.wait_for_function('sim.plays > 0')
            return page,deck

        # A single run: delayed task credit, in-place chapter switch, second player, end of catalog.
        page,d = fresh()
        d.evaluate('window.feedback=true')
        d.evaluate(QUIZ,'one')
        d.wait_for_function('results.length && !document.querySelector(".ans-videoquiz") && !sim.paused')
        assert d.evaluate('results') == [[1]]
        assert page.evaluate('asked.length') == 1
        d.evaluate("finish()")
        page.wait_for_timeout(2400)
        assert not page.evaluate('window.switched')
        page.evaluate("document.querySelector('#done').className='icon_Completed'")
        page.wait_for_function('window.switched===1')
        page.evaluate("""() => {
          const old = document.querySelector('video');
          const v = old.cloneNode(false);
          window.sim2 = {ended:false,paused:true,plays:0};
          for(const name of ['paused','ended']) Object.defineProperty(v,name,{get(){return sim2[name]}});
          v.play=()=>{sim2.plays++;sim2.paused=false;return Promise.resolve()};
          v.pause=()=>sim2.paused=true; old.replaceWith(v);
        }""")
        page.wait_for_function('sim2.plays>0')
        page.evaluate("answer='A、C'")
        page.evaluate(QUIZ, 'many')
        page.wait_for_function('results.length===2 && !sim2.paused')
        assert page.evaluate('results[1]') == [0,2]
        page.evaluate("sim2.ended=true; document.querySelector('#done2').className='icon_yiwanc'")
        expect(page.locator('[data-hp-status]')).to_contain_text('目录末尾')
        assert page.evaluate('switched') == 1
        print('PASS: one course, 2 chapters, single/multi, feedback, delayed completion, final stop',flush=True)
        page.close()

        page,d = fresh(remote=True)
        page.evaluate("answer='正确'")
        d.evaluate(QUIZ, 'bool')
        d.wait_for_function('results.length===1 && !sim.paused')
        assert d.evaluate('results') == [[1]]
        page.evaluate("document.querySelector('#done').className='icon_Completed'")
        d.evaluate('finish()')
        page.wait_for_function('window.switched===1')
        print('PASS: cross-origin player, true/false in reversed order, resume and advance',flush=True)
        page.close()

        page,d = fresh()
        d.evaluate("window.stuck=true")
        d.evaluate(QUIZ,'one')
        d.wait_for_function('results.length')
        page.wait_for_timeout(2400)
        assert d.evaluate('results.length===1 && asked.length===1 && sim.paused')
        page.close()
        print('PASS: no double submit when the popup stays visible',flush=True)

        page,d = fresh()
        d.evaluate("window.delay=1600")
        d.evaluate(QUIZ,'one')
        page.wait_for_function('asked.length===1')
        d.evaluate("document.querySelector('.ans-videoquiz label:nth-of-type(2)').lastChild.textContent='B. 改变的选项'; answer='信息不足'")
        page.wait_for_timeout(3600)
        assert d.evaluate("!results.length && !document.querySelector('.ans-videoquiz :checked') && sim.paused")
        page.locator('[data-hp-toggle]').click()
        page.close()
        print('PASS: outdated AI reply and insufficient information never submit',flush=True)

        page,d = fresh()
        d.evaluate("window.delay=1700")
        d.evaluate(QUIZ,'one')
        page.wait_for_function('asked.length===1')
        page.locator('[data-hp-toggle]').click()
        page.wait_for_timeout(1900)
        assert d.evaluate("!results.length && !document.querySelector('.ans-videoquiz :checked') && sim.paused")
        page.close()
        print('PASS: stop cancels in-flight actions',flush=True)

        page,d = fresh(accept=False)
        d.evaluate(QUIZ,'one')
        page.wait_for_function('asked.length===1')
        page.wait_for_timeout(1200)
        assert d.evaluate("!document.querySelector('.ans-videoquiz :checked') && !results.length && sim.paused")
        page.close()
        print('PASS: declined opt-in preserves hint-only mode',flush=True)

        page,d = fresh()
        d.evaluate(QUIZ,'one')
        d.evaluate("document.querySelector('section b').textContent='章节测验（10分）'")
        page.wait_for_timeout(1700)
        assert d.evaluate('!asked.length && !results.length && sim.paused')
        d.evaluate("document.querySelector('section').remove();document.body.insertAdjacentHTML('beforeend','<div class=captcha>验证码</div>')")
        page.wait_for_timeout(1700)
        assert d.evaluate('!asked.length && sim.paused')
        page.close()
        print('PASS: graded activity and verification stop without contacting model',flush=True)
        page,d = fresh()
        d.evaluate("""() => {
          const f=document.createElement('iframe');
          f.id='popFrameId';
          f.style.cssText='width:600px;height:180px';
          document.body.appendChild(f);
          f.contentDocument.body.innerHTML='<h3>单选题 示例二加一是多少？</h3><input type=radio name=test id=m><label for=m>A. 2</label><input type=radio name=test id=n><label for=n>B. 3</label><button>提交</button>';
          f.contentDocument.querySelector('button').onclick=()=>{
            results.push(f.contentDocument.querySelector(':checked').id);
            f.remove();
          };
        }""")
        page.wait_for_function("results.length===1 && !sim.paused")
        assert page.evaluate('results') == ['n']
        page.close()
        print('PASS: same-origin popup iframe and separate labels',flush=True)

        page,d = fresh()
        page.evaluate("""() => {
          const v=document.createElement('video');
          v.width=200;v.height=100;document.body.appendChild(v);
          window.simB = {ended:false,paused:true,plays:0};
          for(const name of ['ended','paused']) Object.defineProperty(v,name,{get(){return simB[name]}});
          v.play=()=>{simB.plays++;simB.paused=false;return Promise.resolve()};
          v.pause=()=>simB.paused=true;
          document.getElementById('cur2').classList.add('lock');
          document.getElementById('done').className='icon_yiwanc';
        }""")
        page.wait_for_timeout(875)
        assert page.evaluate("simB.plays===0 && !sim.paused")
        page.evaluate("finish()")
        page.wait_for_function("simB.plays>0")
        assert not page.evaluate('window.switched')
        page.evaluate("simB.ended=true; simB.paused=true")
        expect(page.locator('[data-hp-status]')).to_contain_text('未开放')
        assert not page.evaluate('window.switched')
        page.close()
        print('PASS: sequential local videos and locked next chapter',flush=True)

        page,d = fresh()
        page.reload()
        page.wait_for_function('sim.plays>0')
        expect(page.locator('[data-hp-mode]')).to_have_value('auto')
        page.goto(PAGE.replace('909','908'))
        expect(page.locator('[data-hp-mode]')).to_have_value('hint')
        page.wait_for_timeout(900)
        assert page.evaluate('sim.plays===0')
        page.close()
        print('PASS: reload keeps the same course, a different course never auto-starts',flush=True)

        page,d = fresh()
        d.evaluate("window.fail=true")
        d.evaluate(QUIZ,'one')
        expect(page.locator('[data-hp-status]')).to_contain_text('请求失败')
        assert d.evaluate("sim.paused && !results.length && !document.querySelector('.ans-videoquiz :checked')")
        page.close()
        print('PASS: model unavailability fails closed', flush=True)

        browser.close()
        assert not errors,errors
if __name__ == '__main__':
    main()
