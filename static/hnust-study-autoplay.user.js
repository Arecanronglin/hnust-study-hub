// ==UserScript==
// @name         湖科大学习台 · 自动播放助手
// @namespace    http://127.0.0.1:8792/
// @version      0.1.0
// @description  学习通章节视频自动播放 / 自动下一节。只模拟点击播放与下一节，不伪造进度、不自动答题。
// @author       湖科大学习台
// @match        https://mooc1.chaoxing.com/mooc-ans/mycourse/studentstudy*
// @match        https://mooc2-ans.chaoxing.com/mooc2-ans/mycourse/studentstudy*
// @run-at       document-idle
// @grant        none
// ==/UserScript==

(function () {
  'use strict';

  // 只在最外层章节页运行；视频在同一个域名下的 iframe 里，可以直接访问。
  if (window.top !== window.self) return;
  if (!/\/mycourse\/studentstudy/.test(location.pathname)) return;

  const LS_KEY = 'hnust_autoplay_v1';
  const DEFAULTS = { enabled: false, muted: true, speed: 1.5, autoNext: true };
  let cfg = loadCfg();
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

  function tick() {
    if (!cfg.enabled) return;
    const v = findVideo();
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
      '</div>' +
      '<div data-hp-status style="font-size:11.5px;line-height:1.55;color:rgba(255,255,255,.82);min-height:34px;">点「自动播放」开始：自动点视频页签 → 静音播放 → 下一节</div>' +
      '<div style="margin-top:6px;font-size:10px;line-height:1.5;color:rgba(255,255,255,.45);">仅模拟点击，不伪造进度、不自动答题。遇到弹题/验证码请手动处理。</div>';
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
