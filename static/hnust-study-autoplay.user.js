// ==UserScript==
// @name         湖科大学习台 · 自动播放助手
// @namespace    http://127.0.0.1:8792/
// @version      0.1.0
// @description  学习通章节视频自动播放 / 自动下一节。只模拟点击播放与下一节，不伪造进度、不自动答题。
// @author       湖科大学习台
// @match        https://mooc1.chaoxing.com/mooc-ans/mycourse/studentstudy*
// @match        https://mooc2-ans.chaoxing.com/mooc2-ans/mycourse/studentstudy*
// @run-at       document-idle
// @grant        GM_xmlhttpRequest
// @connect      127.0.0.1
// @connect      localhost
// ==/UserScript==

(function () {
  'use strict';

  // 只在最外层章节页运行；视频在同一个域名下的 iframe 里，可以直接访问。
  if (window.top !== window.self) return;
  if (!/\/mycourse\/studentstudy/.test(location.pathname)) return;

  const LS_KEY = 'hnust_autoplay_v1';
  const DEFAULTS = { enabled: false, muted: true, speed: 1.5, autoNext: true, autoHint: true };
  let cfg = loadCfg();
  let currentQuizKey = '';
  let dismissedQuizKey = '';
  let quizHideTimer = null;
  let aiBusy = false;
  let manualQuizOpen = false;
  let timer = null;
  let currentVideo = null;
  let currentDoc = null;
  let endedHandled = false;
  let lastTabClick = 0;
  let lastNextClick = 0;
  let nextAttempts = 0;
  let noVideoSince = 0;
  let playRejected = false;
  let panel = null;

  function loadCfg() {
    try {
      const raw = localStorage.getItem(LS_KEY);
      const obj = raw ? JSON.parse(raw) : {};
      return Object.assign({}, DEFAULTS, obj && typeof obj === 'object' ? obj : {});
    } catch (e) {
      return Object.assign({}, DEFAULTS);
    }
  }

  function saveCfg() {
    try { localStorage.setItem(LS_KEY, JSON.stringify(cfg)); } catch (e) { /* ignore */ }
  }

  function setStatus(text, tone) {
    if (!panel) return;
    const el = panel.querySelector('[data-hp-status]');
    if (el) {
      el.textContent = text;
      el.style.color = tone === 'warn' ? '#ffd38a' : tone === 'ok' ? '#b8f0c9' : 'rgba(255,255,255,.82)';
    }
  }

  // 收集当前页面 + 同源 iframe 的 document（学习通的「视频」页签和播放器都在 iframe 里）
  function collectDocs() {
    const docs = [document];
    for (let i = 0; i < docs.length; i++) {
      let frames = [];
      try { frames = docs[i].querySelectorAll('iframe'); } catch (e) { continue; }
      for (const f of frames) {
        try {
          const cd = f.contentDocument;
          if (cd && docs.indexOf(cd) === -1) docs.push(cd);
        } catch (e) { /* 跨域 iframe 跳过 */ }
      }
    }
    return docs;
  }

  function findVideo() {
    const docs = collectDocs();
    let fallback = null;
    for (const d of docs) {
      let vids = [];
      try { vids = d.querySelectorAll('video'); } catch (e) { continue; }
      for (const v of vids) {
        if (!fallback) fallback = v;
        try {
          if (v.offsetWidth > 0 || v.offsetHeight > 0) {
            currentDoc = d;
            return v;
          }
        } catch (e) { /* ignore */ }
      }
    }
    return fallback;
  }

  function clickVideoTab() {
    const now = Date.now();
    if (now - lastTabClick < 3500) return false;
    const docs = collectDocs();
    for (const d of docs) {
      let spans = [];
      try { spans = d.querySelectorAll('.spanText, .prev_white, [role="tab"], a, span, div'); } catch (e) { continue; }
      for (const el of spans) {
        let text = '';
        try { text = (el.textContent || '').trim(); } catch (e) { continue; }
        if (text !== '视频') continue;
        let target = null;
        try { target = el.closest('.prev_white') || el; } catch (e) { target = el; }
        let rect = null;
        try { rect = target.getBoundingClientRect(); } catch (e) { rect = null; }
        if (!rect || rect.width <= 0 || rect.height <= 0) continue;
        try { target.click(); lastTabClick = now; return true; } catch (e) { /* ignore */ }
      }
    }
    return false;
  }

  function currentChapterId() {
    try {
      const el = document.querySelector('#curChapterId, #chapterIdid, #chapterId');
      if (el && el.value) return String(el.value).trim();
    } catch (e) { /* ignore */ }
    const m = location.search.match(/[?&]chapterId=(\d+)/);
    return m ? m[1] : '';
  }

  // 直接点右侧目录里的下一节（比页面底部「下一节」按钮可靠：
  // 底部按钮会先切到「章节测验」页签，要按两次才会换章节）
  function goNextChapter() {
    if (!cfg.enabled) return;
    const now = Date.now();
    if (now - lastNextClick < 5000) return;
    let items = [];
    try { items = Array.from(document.querySelectorAll('.posCatalog_select[id^="cur"]')); } catch (e) { items = []; }
    const cur = currentChapterId();
    let idx = items.findIndex((x) => x.id === 'cur' + cur);
    if (idx < 0) idx = items.findIndex((x) => x.classList && x.classList.contains('posCatalog_active'));
    const next = idx >= 0 ? items[idx + 1] : null;
    if (!next) {
      setStatus('已经是目录最后一节，自动播放结束。', 'ok');
      setEnabled(false);
      return;
    }
    lastNextClick = now;
    nextAttempts += 1;
    if (nextAttempts > 3) {
      setStatus('切到下一节没有反应（下一节可能未解锁），已暂停。', 'warn');
      setEnabled(false);
      return;
    }
    const target = next.querySelector('.posCatalog_name') || next;
    setStatus('本节已播完，正在进入下一节…', 'ok');
    try { target.click(); } catch (e) { setStatus('切换下一节失败：' + (e && e.message ? e.message : e), 'warn'); }
    const fromHref = location.href;
    const fromId = cur;
    setTimeout(() => {
      if (!cfg.enabled) return;
      if (location.href === fromHref && currentChapterId() === fromId) {
        setStatus('下一节没有切换成功（可能未解锁 / 有未完成测验），已暂停。', 'warn');
        setEnabled(false);
      }
    }, 6000);
  }

  function onVideoEnded() {
    if (!cfg.enabled || endedHandled) return;
    endedHandled = true;
    if (cfg.autoNext) {
      setStatus('本节视频已播完，2 秒后自动进入下一节…', 'ok');
      setTimeout(() => { if (cfg.enabled) goNextChapter(); }, 2200);
    } else {
      setStatus('本节视频已播完（自动下一节已关）。', 'ok');
    }
  }

  /* ---------------- 弹题 AI 提示：只给参考，不自动选择/提交 ---------------- */

  function isVisible(el) {
    try {
      if (!el) return false;
      var s = window.getComputedStyle(el);
      if (s.display === 'none' || s.visibility === 'hidden' || Number(s.opacity) === 0) return false;
      var r = el.getBoundingClientRect();
      return r.width > 0 && r.height > 0;
    } catch (e) { return false; }
  }

  function quizLike(text) {
    if (!text) return false;
    var t = String(text).replace(/[ \t]+/g, ' ').trim();
    if (t.length < 12 || t.length > 3500) return false;
    if (/播放速度|字幕设定|清晰度|倍速/.test(t) && !/单选题|多选题|判断题|下列|以下/.test(t)) return false;
    var marks = 0;
    if (/[A-DＡ-Ｄ][．.、:：)）]/.test(t)) marks += 1;
    if (/(单选题|多选题|判断题|填空题|简答题|不定项|选择题|弹题)/.test(t)) marks += 1;
    if (/[（(]\s*[）)]/.test(t)) marks += 1;
    if (/[?？]/.test(t)) marks += 1;
    if (/(下列|以下|正确|错误|关于|属于|不属于|是指|含义|特征|主要|原因|方法)/.test(t)) marks += 1;
    return marks >= 2;
  }

  function findQuizText() {
    var docs = collectDocs();
    var i, j, k;
    // 1) 弹窗 iframe（#popFrameId / #hidePopFrameId / 题目页）
    for (i = 0; i < docs.length; i++) {
      var ifr = [];
      try { ifr = docs[i].querySelectorAll('iframe#popFrameId, iframe#hidePopFrameId, iframe[src*="question"], iframe[src*="exam"], iframe[src*="work"], iframe[src*="pop"]'); } catch (e) { ifr = []; }
      for (j = 0; j < ifr.length; j++) {
        var f = ifr[j];
        if (!isVisible(f)) continue;
        try {
          var cd = f.contentDocument;
          if (cd && cd.body) {
            var tx = (cd.body.innerText || '').trim();
            if (quizLike(tx)) return tx.slice(0, 5000);
          }
        } catch (e) { /* 跨域 iframe 跳过 */ }
      }
    }
    // 2) 任何可见的题目容器（取文本最短的候选，避免拿到整页外壳）
    var best = null;
    var bestLen = 999999;
    for (k = 0; k < docs.length; k++) {
      var els = [];
      try { els = docs[k].querySelectorAll('[class*="question"],[id*="question"],[class*="exam"],[id*="exam"],[class*="quiz"],[class*="timu"],[class*="subject"],[class*="pop"]'); } catch (e) { els = []; }
      for (var m = 0; m < els.length; m++) {
        var el = els[m];
        if (!isVisible(el)) continue;
        var txt = '';
        try { txt = (el.innerText || '').trim(); } catch (e) { continue; }
        if (!quizLike(txt)) continue;
        if (txt.length < bestLen) { best = el; bestLen = txt.length; }
      }
    }
    return best ? (best.innerText || '').trim().slice(0, 5000) : '';
  }

  function localPost(path, data, onOk, onErr) {
    var url = 'http://127.0.0.1:8792' + path;
    var body = JSON.stringify(data);
    function handle(xhr) {
      var j = null;
      try { j = JSON.parse(xhr.responseText); } catch (e) { j = null; }
      if (j && j.ok) onOk(j); else onErr((j && j.error) || ('HTTP ' + (xhr.status || '?') + ' · 请确认湖科大学习台在运行'));
    }
    try {
      if (typeof GM_xmlhttpRequest === 'function') {
        GM_xmlhttpRequest({
          method: 'POST', url: url, headers: { 'Content-Type': 'application/json', 'Accept': 'application/json' },
          data: body, timeout: 100000,
          onload: handle,
          onerror: function () { onErr('连不上本机 127.0.0.1:8792（湖科大学习台要开着）'); },
          ontimeout: function () { onErr('AI 请求超时'); }
        });
        return;
      }
    } catch (e) { /* fallthrough fetch */ }
    fetch(url, { method: 'POST', headers: { 'Content-Type': 'application/json', 'Accept': 'application/json' }, body: body })
      .then(function (r) { return r.json().then(function (j) { if (j && j.ok) onOk(j); else onErr((j && j.error) || ('HTTP ' + r.status)); }); })
      .catch(function (e) { onErr('连不上本机 127.0.0.1:8792：' + (e && e.message ? e.message : e)); });
  }

  function setQuizAnswer(text, tone) {
    if (!panel) return;
    var ans = panel.querySelector('[data-hp-ai-answer]');
    var st = panel.querySelector('[data-hp-ai-state]');
    if (ans) {
      ans.style.display = text ? 'block' : 'none';
      ans.textContent = text || '';
      ans.scrollTop = 0;
      ans.style.color = tone === 'err' ? '#a2402f' : '#2a2a1f';
    }
    if (st) st.textContent = tone === 'err' ? '请求失败' : (text ? '仅供参考 · 不自动提交' : '');
  }

  function askHint(question, manual) {
    if (aiBusy) return;
    if (!question || !question.trim()) return;
    aiBusy = true;
    if (panel) {
      var ans = panel.querySelector('[data-hp-ai-answer]');
      var st = panel.querySelector('[data-hp-ai-state]');
      if (ans) { ans.style.display = 'block'; ans.style.color = '#6b5b3a'; ans.textContent = 'AI 正在思考这道题…'; }
      if (st) st.textContent = '思考中…';
    }
    localPost('/api/ai/hint', { question: question.trim().slice(0, 6000) }, function (j) {
      aiBusy = false;
      setQuizAnswer(j.content || '（AI 没有返回内容）', 'ok');
    }, function (msg) {
      aiBusy = false;
      setQuizAnswer('AI 提示失败：' + msg + '\n（请检查「刷课助手」里的模型 API 设置）', 'err');
    });
  }

  function showQuiz(text, manual) {
    if (!panel) return;
    var box = panel.querySelector('[data-hp-quiz]');
    var qEl = panel.querySelector('[data-hp-quiz-q]');
    var title = panel.querySelector('[data-hp-quiz-title]');
    if (!box || !qEl) return;
    if (manual) {
      manualQuizOpen = true;
    } else {
      currentQuizKey = text.slice(0, 240);
      manualQuizOpen = false;
    }
    var changed = qEl.textContent !== text;
    box.style.display = 'block';
    if (title) title.textContent = manual ? '手动提问 · 题目' : '检测到弹题（已暂停视频）';
    if (changed) { qEl.textContent = text || ''; qEl.scrollTop = 0; }
    if (cfg.enabled) {
      try { if (currentVideo && !currentVideo.paused) currentVideo.pause(); } catch (e) { /* ignore */ }
      setStatus(manual ? '已把题目发给 AI，请稍等…' : '检测到弹题，已暂停视频；AI 提示仅供参考。', 'warn');
    }
    if (manual || cfg.autoHint) askHint(text, !!manual);
  }

  function hideQuiz() {
    manualQuizOpen = false;
    if (!panel) return;
    var box = panel.querySelector('[data-hp-quiz]');
    if (box) box.style.display = 'none';
    var ans = panel.querySelector('[data-hp-ai-answer]');
    if (ans) { ans.textContent = ''; ans.style.display = 'none'; }
    var st = panel.querySelector('[data-hp-ai-state]');
    if (st) st.textContent = '';
  }

  function checkQuiz() {
    if (!cfg.enabled) return;
    if (manualQuizOpen) return;
    var t = findQuizText();
    if (t) {
      var key = t.slice(0, 240);
      if (key === dismissedQuizKey) return;
      if (key !== currentQuizKey) showQuiz(t, false);
    } else {
      if (currentQuizKey) {
        currentQuizKey = '';
        clearTimeout(quizHideTimer);
        quizHideTimer = setTimeout(function () {
          if (!manualQuizOpen && !findQuizText()) {
            hideQuiz();
            if (cfg.enabled) setStatus('弹题已关闭，继续播放。');
          }
        }, 1400);
      }
      dismissedQuizKey = '';
    }
  }

  function tick() {
    if (!cfg.enabled) return;
    checkQuiz();
    const v = findVideo();
    if (currentQuizKey) {
      try { if (v && !v.paused) v.pause(); } catch (e) { /* ignore */ }
      return;
    }
    if (!v) {
      if (endedHandled && cfg.autoNext) {
        setStatus('本节已播完，等待进入下一节…', 'ok');
        return;
      }
      if (!noVideoSince) noVideoSince = Date.now();
      const elapsed = Date.now() - noVideoSince;
      if (elapsed < 4000) {
        if (clickVideoTab()) setStatus('正在打开「视频」页签…');
        else setStatus('正在寻找视频…');
        return;
      }
      if (elapsed < 12000) {
        clickVideoTab();
        setStatus('等待视频加载…（如果是章节测验 / 无视频章节，请手动切换）');
        return;
      }
      setStatus('本页 12 秒内没找到视频，已暂停。可手动切到下一节，或点「停止」后再开。', 'warn');
      setEnabled(false);
      return;
    }
    noVideoSince = 0;

    if (v !== currentVideo) {
      currentVideo = v;
      endedHandled = false;
      playRejected = false;
      nextAttempts = 0;
      try {
        v.addEventListener('ended', onVideoEnded);
        v.addEventListener('timeupdate', () => {
          if (!cfg.enabled) return;
          try {
            if (v.duration && isFinite(v.duration) && v.currentTime >= v.duration - 0.35) onVideoEnded();
          } catch (e) { /* ignore */ }
        });
      } catch (e) { /* ignore */ }
    }

    try {
      if (!v.paused) {
        if (v.muted !== !!cfg.muted) v.muted = !!cfg.muted;
        if (Math.abs((v.playbackRate || 1) - Number(cfg.speed)) > 0.01) v.playbackRate = Number(cfg.speed);
      }
      if (v.ended) {
        onVideoEnded();
      } else if (v.paused) {
        v.muted = !!cfg.muted;
        v.playbackRate = Number(cfg.speed) || 1.5;
        const p = v.play();
        if (p && typeof p.catch === 'function') {
          p.catch((err) => {
            if (!playRejected) {
              playRejected = true;
              setStatus('浏览器拦截了自动播放：请点一下页面空白处，或勾选「静音」。', 'warn');
            }
          });
        }
      }
      const cur = Math.floor(v.currentTime || 0);
      const dur = isFinite(v.duration) ? Math.floor(v.duration || 0) : 0;
      const fmt = (s) => Math.floor(s / 60) + ':' + String(Math.floor(s % 60)).padStart(2, '0');
      if (!v.paused) {
        setStatus(dur ? `播放中 ${fmt(cur)} / ${fmt(dur)} · ${cfg.speed}×${cfg.muted ? ' · 静音' : ''}` : `播放中 · ${cfg.speed}×`);
      }
    } catch (e) {
      setStatus('操作播放器失败：' + (e && e.message ? e.message : e), 'warn');
    }
  }

  function start() {
    if (timer) return;
    noVideoSince = 0;
    nextAttempts = 0;
    endedHandled = false;
    currentVideo = null;
    timer = setInterval(tick, 1000);
    tick();
  }

  function stop() {
    if (timer) { clearInterval(timer); timer = null; }
    try {
      if (currentVideo && !currentVideo.paused) currentVideo.pause();
    } catch (e) { /* ignore */ }
    currentVideo = null;
    noVideoSince = 0;
  }

  function setEnabled(on) {
    cfg.enabled = !!on;
    saveCfg();
    refreshPanel();
    if (cfg.enabled) {
      setStatus('已开启，正在寻找视频…', 'ok');
      start();
    } else {
      stop();
      setStatus('已停止。点「自动播放」开关可重新开始。');
    }
  }

  function refreshPanel() {
    if (!panel) return;
    const btn = panel.querySelector('[data-hp-toggle]');
    if (btn) {
      btn.textContent = cfg.enabled ? '■ 停止' : '▶ 自动播放';
      btn.style.background = cfg.enabled ? '#b98a3e' : '#2f7a55';
      btn.style.color = '#fff';
    }
    const mute = panel.querySelector('[data-hp-mute]');
    if (mute) mute.checked = !!cfg.muted;
    const next = panel.querySelector('[data-hp-next]');
    if (next) next.checked = !!cfg.autoNext;
    const autoHint = panel.querySelector('[data-hp-autohint]');
    if (autoHint) autoHint.checked = !!cfg.autoHint;
    const speed = panel.querySelector('[data-hp-speed]');
    if (speed) speed.value = String(cfg.speed);
    if (!cfg.enabled) {
      const el = panel.querySelector('[data-hp-status]');
      if (el && !el.textContent) el.textContent = '点「自动播放」开始：自动点视频页签 → 静音播放 → 下一节';
    }
  }

  function buildPanel() {
    if (document.getElementById('hnust-autoplay-panel')) return;
    panel = document.createElement('div');
    panel.id = 'hnust-autoplay-panel';
    panel.style.cssText = 'position:fixed;right:18px;bottom:18px;z-index:2147483000;width:278px;background:#10372c;color:#fff;border:1px solid rgba(230,193,130,.55);border-radius:14px;box-shadow:0 16px 40px rgba(0,0,0,.35);font:12px/1.5 "Microsoft YaHei",system-ui,sans-serif;padding:11px 12px;';
    panel.innerHTML =
      '<div style="display:flex;align-items:center;justify-content:space-between;gap:8px;margin-bottom:8px;">' +
        '<strong style="font-size:13px;letter-spacing:.02em;color:#f4e4c5;">湖科大 · 自动播放</strong>' +
        '<button type="button" data-hp-toggle style="border:0;border-radius:8px;padding:6px 10px;font-size:12px;font-weight:700;cursor:pointer;background:#2f7a55;color:#fff;">▶ 自动播放</button>' +
      '</div>' +
      '<div style="display:flex;align-items:center;gap:10px;flex-wrap:wrap;margin-bottom:7px;color:rgba(255,255,255,.86);">' +
        '<label style="display:inline-flex;align-items:center;gap:4px;cursor:pointer;">倍速 <select data-hp-speed style="background:#0b2a21;color:#fff;border:1px solid rgba(255,255,255,.25);border-radius:6px;padding:2px 4px;"><option value="1">1×</option><option value="1.25">1.25×</option><option value="1.5">1.5×</option><option value="2">2×</option></select></label>' +
        '<label style="display:inline-flex;align-items:center;gap:4px;cursor:pointer;"><input type="checkbox" data-hp-mute> 静音</label>' +
        '<label style="display:inline-flex;align-items:center;gap:4px;cursor:pointer;"><input type="checkbox" data-hp-next> 自动下一节</label>' +
        '<label style="display:inline-flex;align-items:center;gap:4px;cursor:pointer;"><input type="checkbox" data-hp-autohint> 弹题AI</label>' +
      '</div>' +
      '<div data-hp-status style="font-size:11.5px;line-height:1.55;color:rgba(255,255,255,.82);min-height:34px;">点「自动播放」开始：自动点视频页签 → 静音播放 → 下一节</div>' +
      '<div data-hp-quiz style="display:none;margin-top:8px;padding:9px 10px;border-radius:9px;background:#fff8e8;color:#3c2f17;font-size:11.5px;line-height:1.55;">' +
        '<div style="display:flex;align-items:center;justify-content:space-between;gap:6px;margin-bottom:4px;"><strong data-hp-quiz-title style="color:#7b5a21;">检测到弹题（已暂停视频）</strong><button type="button" data-hp-dismiss style="border:0;background:transparent;color:#8a7a5e;cursor:pointer;font-size:11px;padding:0;">忽略</button></div>' +
        '<div data-hp-quiz-q style="white-space:pre-wrap;max-height:76px;overflow:auto;background:#fff;border:1px solid rgba(185,138,62,.25);border-radius:7px;padding:5px 7px;margin-bottom:6px;"></div>' +
        '<div style="display:flex;gap:6px;align-items:center;margin-bottom:5px;"><button type="button" data-hp-ask style="border:0;border-radius:7px;background:#b98a3e;color:#fff;font-size:11px;font-weight:700;padding:4px 9px;cursor:pointer;">✨ AI 提示</button><span data-hp-ai-state style="font-size:10.5px;color:#8a7a5e;"></span></div>' +
        '<div data-hp-ai-answer style="display:none;white-space:pre-wrap;background:#fff;border:1px solid rgba(185,138,62,.25);border-radius:7px;padding:6px 8px;color:#2a2a1f;max-height:150px;overflow:auto;"></div>' +
      '</div>' +
      '<details data-hp-manual style="margin-top:7px;font-size:11px;color:rgba(255,255,255,.72);"><summary style="cursor:pointer;">手动粘贴题目问 AI</summary><textarea data-hp-manual-input placeholder="把弹题/测验题粘贴到这里（选项一起）" style="width:100%;height:52px;margin-top:5px;box-sizing:border-box;background:#0b2a21;color:#fff;border:1px solid rgba(255,255,255,.25);border-radius:6px;padding:5px 6px;font:11px/1.5 inherit;resize:vertical;"></textarea><button type="button" data-hp-manual-ask style="margin-top:4px;border:0;border-radius:7px;padding:4px 9px;background:#2f7a55;color:#fff;font-size:11px;cursor:pointer;">发送给 AI</button></details>' +
      '<div style="margin-top:6px;font-size:10px;line-height:1.5;color:rgba(255,255,255,.45);">仅模拟点击，不伪造进度；弹题 AI 只给参考，不自动选择/提交。验证码/测验请手动处理。</div>';
    document.body.appendChild(panel);

    panel.querySelector('[data-hp-toggle]').addEventListener('click', () => setEnabled(!cfg.enabled));
    panel.querySelector('[data-hp-speed]').addEventListener('change', (ev) => {
      cfg.speed = Number(ev.target.value) || 1.5;
      saveCfg();
      try { if (currentVideo) currentVideo.playbackRate = cfg.speed; } catch (e) { /* ignore */ }
    });
    panel.querySelector('[data-hp-mute]').addEventListener('change', (ev) => {
      cfg.muted = !!ev.target.checked;
      saveCfg();
      try { if (currentVideo) currentVideo.muted = cfg.muted; } catch (e) { /* ignore */ }
      if (cfg.enabled && !currentVideo && !ev.target.checked) playRejected = false;
    });
    panel.querySelector('[data-hp-next]').addEventListener('change', (ev) => {
      cfg.autoNext = !!ev.target.checked;
      saveCfg();
    });
    panel.querySelector('[data-hp-autohint]').addEventListener('change', (ev) => {
      cfg.autoHint = !!ev.target.checked;
      saveCfg();
    });
    panel.querySelector('[data-hp-ask]').addEventListener('click', () => {
      var qEl = panel.querySelector('[data-hp-quiz-q]');
      var q = qEl ? (qEl.textContent || '') : '';
      if (q.trim()) askHint(q, !!manualQuizOpen);
    });
    panel.querySelector('[data-hp-dismiss]').addEventListener('click', () => {
      if (currentQuizKey) dismissedQuizKey = currentQuizKey;
      currentQuizKey = '';
      hideQuiz();
      if (cfg.enabled) setStatus('已忽略本题，继续播放。');
    });
    panel.querySelector('[data-hp-manual-ask]').addEventListener('click', () => {
      var ta = panel.querySelector('[data-hp-manual-input]');
      var txt = ta ? String(ta.value || '').trim() : '';
      if (!txt) { setStatus('先把题目/选项粘贴进来。', 'warn'); return; }
      showQuiz(txt, true);
    });
    refreshPanel();
    if (cfg.enabled) {
      setStatus('已开启，正在寻找视频…', 'ok');
      start();
    }
  }

  buildPanel();

  // 单页切换（不刷新页面）时重置状态
  let lastHref = location.href;
  setInterval(() => {
    if (location.href !== lastHref) {
      lastHref = location.href;
      currentVideo = null;
      endedHandled = false;
      lastTabClick = 0;
      lastNextClick = 0;
      nextAttempts = 0;
      noVideoSince = 0;
      playRejected = false;
      if (cfg.enabled) setStatus('章节已切换，继续自动播放…', 'ok');
    }
  }, 1200);
})();
