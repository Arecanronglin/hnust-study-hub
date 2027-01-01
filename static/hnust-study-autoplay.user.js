// ==UserScript==
// @name         湖科大学习台 · 自动播放助手
// @namespace    http://127.0.0.1:8792/
// @version      0.3.0
// @description  学习通视频顺序连播。可选 AI 提示或自动处理获准的视频练习。
// @author       湖科大学习台
// @match        https://*.chaoxing.com/*/mycourse/studentstudy*
// @match        https://*.chaoxing.com/mycourse/studentstudy*
// @match        https://*.chaoxing.com/ananas/modules/video/*
// @run-at       document-idle
// @grant        GM_xmlhttpRequest
// @connect      127.0.0.1
// @connect      localhost
// ==/UserScript==

(function () {
  'use strict';

  const CHANNEL = 'hnust-study-player-3';
  const isFrame = window.top !== window;
  const PLAYER = /\/ananas\/modules\/video\//;
  const CHAPTER = /\/mycourse\/studentstudy/i;
  const trusted = origin => /^https:\/\/(?:[\w-]+\.)*chaoxing\.com$/i.test(origin);
  if (!trusted(location.origin) || !(isFrame ? PLAYER : CHAPTER).test(location.pathname)) return;
  const norm = s => String(s || '').normalize('NFKC').replace(/\s+/g, ' ').trim();
  const visible = el => {
    if (!el?.isConnected || !el.ownerDocument.defaultView) return false;
    const s = el.ownerDocument.defaultView.getComputedStyle(el);
    const r = el.getBoundingClientRect();
    return s.visibility === 'visible' && s.display !== 'none' && +s.opacity > 0 && r.width > 0 && r.height > 0;
  };
  const shown = (root, sel) => Array.from(root.querySelectorAll(sel)).filter(visible);
  const textOf = node => norm(node.innerText || node.value || node.getAttribute('aria-label'));
  const alpha = 'ABCDEFGH';
  const popupFrame = 'iframe#popFrameId,iframe#hidePopFrameId';
  const popupBox = '.ans-videoquiz,.ans-videoquiz-container,.video-quiz,.videoQuiz,[data-video-quiz],.video-js .quiz,.video-js .question,#popFrameId:not(iframe)';
  const guard = 'iframe[src*="/exam/"],iframe[src*="/work/"],iframe[src*="/exam-"],iframe[src*="captcha"],.nc-container,.captcha,.verify-wrap,.face-recognition,.exam-paper,.chapter-test';
  const restricted = /验证码|人脸识别|签到验证|身份核验|考试|交卷|测验|章节测试|作业提交|计入成绩|计分题|分值|满分|[\d.]+\s*分(?:[)）\s]|$)/;
  const submitText = /^(提交|提交本题|提交答案|确认答案|确认提交|确定|确认|回答)$/;
  const continueText = /^(继续播放|继续观看|返回视频|下一题|继续学习)$/;
  const disabled = el => !el || el.matches(':disabled,[disabled],[aria-disabled="true"],.disabled');
  const checked = el => !!el.checked || el.getAttribute('aria-checked') === 'true';
  const buttons = root => shown(root, 'button,input[type=button],input[type=submit],[role=button],a,.ans-videoquiz-submit,.submitBtn,.submit')
    .filter(el => !el.closest('label') && !(el.href && !/^(javascript:|#)/i.test(el.getAttribute('href') || '')));
  const unique = list => list.length === 1 ? list[0] : null;
  const ids = new WeakMap();
  let serial = 0;
  function identity(obj) {
    if (!ids.has(obj)) ids.set(obj, ++serial);
    return ids.get(obj);
  }

  // Each player reads only its own document and visible same-origin children.
  function documents() {
    const docs = [document];
    for (const d of docs) {
      for (const f of shown(d, 'iframe')) {
        try {
          const child = f.contentDocument;
          if (child?.body && !docs.includes(child)) docs.push(child);
        } catch (_) { /* A different origin reports its own state. */ }
      }
    }
    return docs;
  }

  function optionFor(input) {
    const label = [...(input.labels || [])].find(visible) ||
      input.closest('label,.ans-videoquiz-opt,.option,li,[role=radio],[role=checkbox]') ||
      (input.nextElementSibling?.matches('span') ? input.nextElementSibling : null);
    if (!visible(label) || disabled(input) || disabled(label) || input.closest('[hidden],[aria-hidden="true"]')) return null;
    const name = textOf(label);
    if (!name || name.length > 450) return null;
    return { input, name, target: visible(input) ? input : label };
  }

  function readPopup(docs, hasMedia) {
    const candidates = new Set();
    const popupDocs = new Set();
    for (const d of docs) {
      if (shown(d, guard).length || shown(d, '[role=dialog],.modal,.dialog,.popDiv')
        .some(el => restricted.test(textOf(el)))) {
        return { block: '遇到验证或独立考核，请在原页处理' };
      }
      for (const f of shown(d, popupFrame)) {
        let body;
        try { body = f.contentDocument?.body; } catch (_) {}
        if (!body) return { block: '弹题窗口不可读，请在原页处理' };
        popupDocs.add(body.ownerDocument);
        candidates.add(body);
      }
      if (!popupDocs.has(d)) {
        for (const box of shown(d, popupBox)) {
          if (!box.parentElement?.closest(popupBox) && !box.querySelector(popupFrame)) candidates.add(box);
        }
      }
    }
    if (!candidates.size) {
      // An unknown overlay can pause the session, but never drives a click.
      for (const d of docs) {
        const overlay = shown(d, '[role=dialog],.question,.quiz,.timu,.pop-question,iframe[src*="question"]')
          .find(n => n.tagName === 'IFRAME' || /[单多]选题|判断题|不定项|填空题|弹题/.test(textOf(n)));
        if (overlay) return { block: '未识别的视频题型，请在原页完成' };
      }
      return null;
    }
    if (candidates.size !== 1 || !hasMedia) return { block: '题目或播放器不唯一，请手动确认' };
    const root = [...candidates][0];
    const text = norm(root.innerText);
    const locationPath = root.ownerDocument.location.pathname;
    if (!text || text.length > 3000 || restricted.test(text) || /\/(exam|work|test|homework)(?:[/-]|$)/i.test(locationPath)) {
      return { block: '题面不可用或属于独立任务，请手动确认' };
    }
    const controls = buttons(root);
    const next = unique(controls.filter(x => continueText.test(textOf(x)) && !disabled(x)));
    if (next) return { root, next, action: 'continue' };
    if (/回答错误|答题错误|答错|重新作答|正确答案|再次作答|回答正确/.test(text)) {
      return { block: '已显示反馈，请手动确认，助手不会重答' };
    }
    if (shown(root, 'img,svg,math,canvas,textarea,input[type=text],.MathJax,.katex').length) {
      return { block: '含图片、公式或填空，请手动处理' };
    }
    const inputs = [...root.querySelectorAll('input[type=radio],input[type=checkbox],[role=radio],[role=checkbox]')]
      .filter(el => el.matches('input') || !el.querySelector('input[type=radio],input[type=checkbox]'));
    const options = inputs.map(optionFor);
    if (options.length < 2 || options.length > 8 || options.some(x => !x))
      return { block: '选项尚未加载或无法精确定位，请手动处理' };
    const names = options.map(x => x.name);
    const multi = inputs.every(el => el.matches('input[type=checkbox],[role=checkbox]'));
    const single = inputs.every(el => el.matches('input[type=radio],[role=radio]'));
    const namesOfGroup = new Set(inputs.map(el => el.name).filter(Boolean));
    if ((!multi && !single) || namesOfGroup.size > 1 || new Set(names).size !== inputs.length ||
        (multi && /单选题|判断题/.test(text)) || (single && /多选题/.test(text)) ||
        (text.match(/单选题|多选题|判断题/g) || []).length > 1)
      return { block: '题型或选项分组不明确' };
    const labels = names.map(s => s.match(/^([A-H])(?:[.、:)\s]|$)/i)?.[1].toUpperCase());
    if (labels.some(Boolean) && labels.some((s,i) => s !== alpha[i]))
      return { block: '选项标号与顺序不一致，请手动选择' };
    const submit = unique(controls.filter(el => submitText.test(textOf(el))));
    // Remove the inline copies of the options and buttons. Reject incomplete prompts.
    let stem = text;
    for (const name of [...names].reverse()) {
      const pos = stem.lastIndexOf(name);
      if (pos !== -1) stem = stem.slice(0,pos) + ' ' + stem.slice(pos + name.length);
    }
    stem = norm(stem.replace(/(?:提交答案|提交本题|确认提交|提交|确定|确认)\s*$/,''));
    if (stem.replace(/单选题|多选题|判断题|[\s【】()：:]/g,'').length < 2)
      return { block: '未读到完整题干，请在原页确认' };
    const prompt = [stem, multi ? '多选题，选项按下列字母对应' : '单选或判断，选项按下列字母对应',
      ...names.map((n,i) => alpha[i] + '. ' + n.replace(/^[A-H][.、:)\s]+\s*/i,''))].join('\n');
    if (prompt.length > 5600)
      return { block: '题面过长或不完整，请手动处理' };
    return { root, prompt, names, multi, submit, options, action: 'question',
      checked: options.map(x => checked(x.input)), submitReady: !!submit && !disabled(submit) };
  }

  // Never derive a choice from the explanation, an option substring, or an arbitrary model command.
  function parseAnswer(content, q) {
    const lines = String(content).normalize('NFKC').trim().split(/\r?\n/);
    if (lines.length < 2 || !/^【解析】/.test(lines[1].trim()) ||
        /信息不足|无法确定|不确定|无法判断|无法作答|不够明确|仅供猜测|缺少题干/.test(content) ||
        lines.filter(l => /【建议答案】/.test(l)).length !== 1) return null;
    const match = lines[0].trim().match(/^【建议答案】\s*:?\s*(.+?)\s*$/);
    if (!match) return null;
    const answer = match[1].toUpperCase();
    let chosen;
    if (/^[A-H](?:[\s,、]*[A-H])*$/.test(answer)) {
      chosen = answer.match(/[A-H]/g).map(letter => alpha.indexOf(letter));
    } else {
      const truth = value => /^(正确|对|是|√|TRUE)$/.test(value) ? 1 : /^(错误|错|否|×|FALSE)$/.test(value) ? 0 : -1;
      const flags = q.names.map(n => truth(n.replace(/^[A-H][.、:)\s]+\s*/i,'').toUpperCase()));
      if (q.multi || flags.length !== 2 || !flags.includes(0) || !flags.includes(1) || truth(answer) < 0) return null;
      chosen = [flags.indexOf(truth(answer))];
    }
    if (!chosen.length || (!q.multi && chosen.length !== 1) || new Set(chosen).size !== chosen.length ||
        chosen.some(i => i < 0 || i >= q.names.length)) return null;
    return chosen;
  }

  function chooseRate(video, wanted) {
    // Respect the official player's available menu. No forced rate/seek overrides.
    const root = video.closest('.video-js') || video.parentElement;
    if (!root || Math.abs(video.playbackRate - wanted) < 0.01) return;
    const menu = root.querySelector('.vjs-playback-rate .vjs-menu, .vjs-playback-rate-menu');
    if (!menu) return;
    const choices = [...menu.querySelectorAll('.vjs-menu-item, [role="menuitemradio"], button')];
    const option = choices.find(el => {
      const text = (el.textContent || '').replace(/\s/g, '').replace(/[×x倍]$/i, '');
      return Number(text) === wanted && !el.matches('[disabled], [aria-disabled="true"]');
    });
    if (option) option.click();
  }

  // The same driver runs in the top document and in a cross-origin video player.
  // DOM references never cross the frame boundary. A command names one exact snapshot.
  function makeDriver() {
    const instance = crypto.randomUUID();
    let previous = '', generation = 0, lastPlay = 0, lastRate = 0, playing = null;
    let mediaKey = '', mediaGeneration = 0;
    let rejected = false, lastCommand = '';
    function inspect(active) {
      const docs = documents();
      const videos = docs.flatMap(d => shown(d, 'video'));
      const video = videos.find(x => !x.ended) || videos[0];
      // Keep potentially signed media URLs inside this document.
      const refs = JSON.stringify(videos.map(v => [identity(v), v.currentSrc || v.src || '']));
      if (refs !== mediaKey) { mediaKey = refs; mediaGeneration++; }
      const media = instance + ':' + mediaGeneration;
      const pop = active ? readPopup(docs, !!video) : null;
      const fingerprint = pop && JSON.stringify([media, pop.root && identity(pop.root), pop.action, pop.prompt, pop.block,
        pop.options?.map(x => identity(x.input)), pop.submit && identity(pop.submit)]);
      if (fingerprint !== previous) { previous = fingerprint; generation++; }
      let quiz = null;
      if (pop) {
        const { block, action, prompt, names, multi, checked, submitReady } = pop;
        quiz = { key: instance + ':' + generation,
          block, action, prompt, names, multi, checked, submitReady, canSubmit: !!pop.submit };
      }
      return { video, pop, state: { instance, media, quiz, count: videos.length,
        allEnded: videos.length > 0 && videos.every(x => x.ended),
        time: Math.floor(video?.currentTime || 0), duration: Math.floor(video?.duration || 0),
        rate: video?.playbackRate || 1, paused: !!video?.paused, rejected } };
    }
    function pause() {
      if (playing && !playing.paused) playing.pause();
      playing = null;
    }
    function drive(msg) {
      if (!msg.live || document.hidden) { pause(); return; }
      const {video, pop, state} = inspect(true);
      if (msg.play && video && !video.ended && !pop && msg.instance === instance) {
        if (playing !== video) { pause(); playing = video; lastPlay = lastRate = 0; rejected = false; }
        if (video.muted !== msg.mute) video.muted = msg.mute;
        if (Date.now() - lastRate >= 3000) { chooseRate(video, msg.rate); lastRate = Date.now(); }
        if (video.paused && Date.now() - lastPlay >= 3000) {
          lastPlay = Date.now();
          Promise.resolve(video.play()).then(() => { rejected = false; }, () => { rejected = true; });
        }
        return;
      }
      pause();
      if (pop && video && !video.paused) video.pause();
      const cmd = msg.command;
      if (!cmd || !pop || pop.block || msg.instance !== instance || cmd.key !== state.quiz.key || cmd.id === lastCommand) return;
      lastCommand = cmd.id;
      if (cmd.step === 'continue' && pop.next) { pop.next.click(); return; }
      if (!pop.submit || !pop.checked || cmd.mask !== pop.checked.join(',')) return;
      if (cmd.step === 'select') {
        const item = pop.options[cmd.index];
        if (item && !checked(item.input)) item.target.click();
      } else if (cmd.step === 'submit' && pop.submitReady && pop.checked.some(Boolean)) {
        pop.submit.click();
      }
    }
    return { inspect, drive, pause };
  }

  const driver = makeDriver();
  if (isFrame) {
    const origins = [...(location.ancestorOrigins || [])];
    const parentOrigin = origins.at(-1);
    // A same-origin player is handled by the parent, never by a second loop.
    if (!trusted(parentOrigin) || origins.every(o => o === location.origin)) return;
    let liveUntil = 0;
    function report() {
      const live = liveUntil > Date.now() && !document.hidden;
      if (!live) driver.pause();
      const {state} = driver.inspect(live);
      window.top.postMessage({ channel: CHANNEL, type: 'state', state }, parentOrigin);
    }
    window.addEventListener('message', e => {
      if (e.source !== window.top || e.origin !== parentOrigin || e.data?.channel !== CHANNEL || e.data.type !== 'drive') return;
      liveUntil = e.data.live ? Date.now() + 3500 : 0;
      driver.drive(e.data);
      report();
    });
    setInterval(report, 950);
    report();
    return;
  }

  const remotes = new Map();
  function frameMatch(source, origin) {
    return documents().some(d => shown(d, 'iframe[src]').some(f => {
      if (f.contentWindow !== source) return false;
      try {
        const url = new URL(f.src);
        return url.origin === origin && PLAYER.test(url.pathname);
      } catch (_) { return false; }
    }));
  }
  window.addEventListener('message', e => {
    const {channel, type, state} = e.data || {};
    if (channel !== CHANNEL || type !== 'state' || !trusted(e.origin) || e.source === window ||
        !frameMatch(e.source, e.origin) || !state || typeof state.instance !== 'string') return;
    remotes.set(e.source, { source: e.source, origin: e.origin, state, received: Date.now() });
  });
  function decks() {
    const result = [{state: driver.inspect(true).state}];
    for (const [win, item] of remotes) {
      if (!frameMatch(win, item.origin) || Date.now() - item.received > 3700) { remotes.delete(win); continue; }
      result.push(item);
    }
    return result;
  }
  function send(deck, play, command) {
    const msg = { channel: CHANNEL, type:'drive', instance:deck.state.instance,
      live:running && !document.hidden, play, rate:cfg.speed, mute:cfg.muted, command };
    if (deck.source) deck.source.postMessage(msg, deck.origin);
    else driver.drive(msg);
  }
  function quiet() {
    driver.pause();
    for (const deck of remotes.values()) send(deck, false);
  }

  // Settings are distinct from the opt-in for a particular running course.
  const PREFS = 'hnust_player_prefs_v3', RUN = 'hnust_player_run_v3';
  const cfg = {speed:1.5, muted:true, autoNext:true, mode:'hint'};
  try {
    const old = JSON.parse(localStorage.getItem(PREFS) || localStorage.getItem('hnust_autoplay_v1') || '{}');
    if ([1,1.25,1.5,2].includes(old.speed)) cfg.speed = old.speed;
    for (const k of ['muted','autoNext']) if (typeof old[k] === 'boolean') cfg[k] = old[k];
    if (old.autoHint === false || old.mode === 'pause') cfg.mode = 'pause';
  } catch (_) {}
  function courseKey() {
    const params = new URLSearchParams(location.search.toLowerCase());
    const course = params.get('courseid') || document.querySelector('#courseId,#courseid')?.value;
    const clazz = params.get('clazzid') || params.get('classid') || document.querySelector('#clazzId,#classId')?.value || '';
    return course && /^\d+$/.test(course) ? course + '/' + clazz : '';
  }
  const scope = courseKey();
  const routeKey = () => location.href + '|' + catalog().current?.id;
  let running = false, cycle = null, lastPage = '', lastMedia = '', waitingForReplacement = '';
  let endSince = 0, emptySince = 0, tabAt = 0, movedAt = 0, changedAt = 0;
  let submitted = 0, visited = 0, runId = 0;
  let episode = null, request = null, review = false, lastSent = null;
  let actions = new Set();
  function save() {
    try {
      localStorage.setItem(PREFS, JSON.stringify({...cfg, mode:cfg.mode === 'auto' ? 'hint' : cfg.mode}));
      if (running && scope) sessionStorage.setItem(RUN,JSON.stringify({scope, mode:cfg.mode, at:Date.now(), submitted, visited}));
      else sessionStorage.removeItem(RUN);
    } catch (_) {}
  }
  function restore() {
    try {
      const saved = JSON.parse(sessionStorage.getItem(RUN));
      if (scope && saved?.scope === scope && Date.now() - saved.at < 90000 &&
          ['pause','auto','hint'].includes(saved.mode)) {
        cfg.mode = saved.mode;
        submitted = +saved.submitted || 0;
        visited = +saved.visited || 0;
        return true;
      }
    } catch (_) {}
    return false;
  }

  function catalog() {
    const rows = [...document.querySelectorAll('.chapter_item[id^=cur],.posCatalog_select[id^=cur]')].filter(x => /^cur\d+$/.test(x.id));
    const id = document.querySelector('#curChapterId,#chapterIdid,#chapterId')?.value ||
      new URLSearchParams(location.search.toLowerCase()).get('chapterid');
    const current = rows.find(x => x.id === 'cur' + id) || unique(rows.filter(x => x.matches('.posCatalog_active,.active,.current')));
    const idx = rows.indexOf(current);
    const pending = current && [...current.querySelectorAll('.catalog_points_yi')].some(x => /[1-9]/.test(x.textContent));
    const done = !!current?.querySelector('.icon_yiwanc,.icon_Completed') && !pending;
    return {rows, current, idx, next: idx < 0 ? null : rows[idx+1], done};
  }
  function advance(c) {
    if (movedAt || !cfg.autoNext) return;
    if (!c.current || !c.done) {
      status('视频已结束，未确认任务点完成，正在等待平台更新。', true);
      if (Date.now() - endSince > 60000) stop('任务点尚未确认，请检查本节后重新开始。',true);
      return;
    }
    if (!c.next) { stop('已到目录末尾，视频连播结束。请在课程页核对学习记录。'); return; }
    if (/未解锁|暂未开放|未开放|考试|章节测验/.test(c.next.textContent) ||
        [c.next,...c.next.querySelectorAll('[class]')].some(el => /(?:^|[\s_-])lock/i.test(el.className)) ||
        c.next.matches('[aria-disabled=true]')) {
      stop('下一节未开放或需要人工处理，已停在这里。', true); return;
    }
    const target = c.next.querySelector('.posCatalog_name,.chapter_item_title,.chapter_name,.clicktitle,.catalog_name,.chapter_title,.chapter_text,.chapter-name') || c.next;
    movedAt = Date.now(); visited++; save();
    status('已确认完成，正在打开下一节…');
    target.click();
  }
  function openVideoTab() {
    if (Date.now() - tabAt < 4500) return;
    for (const d of documents()) {
      const target = shown(d,'.prev_white,.spanText,[role=tab],a,button').find(el => textOf(el) === '视频' &&
        !el.closest('#hnust-autoplay-panel') && !el.matches('[aria-selected=true],.active,.current'));
      if (target) { tabAt = Date.now(); (target.closest('.prev_white') || target).click(); break; }
    }
  }

  // Requests can be cancelled. Replies only update their originating question, never click directly.
  function cancel() {
    const old = request;
    request = null;
    if (old) { clearTimeout(old.timer); old.abort?.(); }
  }
  function closeQuiz() {
    cancel();
    review = false;
    lastSent = null;
    episode = null;
    $('quiz').hidden = true;
    $('answer').textContent = '';
  }
  function ask(job, question, useAnswer) {
    cancel();
    const token = { page:routeKey(), runId };
    request = token;
    $('answer').textContent = '正在请求学习台…';
    const url = 'http://127.0.0.1:8792/api/ai/hint';
    const headers = {'Content-Type':'application/json','Accept':'application/json'};
    const body = JSON.stringify({question:question.trim().slice(0,5900)});
    const fail = msg => finish({ok:false,error:msg});
    function finish(res) {
      if (request !== token) return;
      request = null;
      clearTimeout(token.timer);
      if (token.page !== routeKey() || token.runId !== runId || job !== episode || document.hidden) return;
      const text = res?.ok ? String(res.content || '') : '';
      $('answer').textContent = text || ('AI 未能作答 · ' + (res?.error || '请检查学习台和模型设置'));
      if (!job || !useAnswer || job.manual || !running || cfg.mode !== 'auto') return;
      const choices = text && parseAnswer(text,job.q);
      if (!choices) { job.warn = '答案不明确或请求失败，请手动确认。'; return; }
      job.plan = choices;
      job.notBefore = Date.now() + 500;
    }
    token.timer = setTimeout(() => { fail('请求超时'); token.abort?.(); },95000);
    try {
      if (typeof GM_xmlhttpRequest === 'function') {
        const handle = GM_xmlhttpRequest({method:'POST',url,headers,data:body,timeout:94000,anonymous:true,
          onload: r => {
            let json;
            try { json = JSON.parse(r.responseText); } catch (_) { fail('本地接口返回格式异常'); return; }
            finish(json);
          },
          onerror: () => fail('请先启动湖科大学习台'), ontimeout: () => fail('模型超时')});
        token.abort = () => handle?.abort?.();
      } else {
        const controller = new AbortController();
        token.abort = () => controller.abort();
        fetch(url,{method:'POST',credentials:'omit',headers,body,signal:controller.signal})
          .then(r => r.json()).then(finish).catch(() => fail('无法连接本机学习台'));
      }
    } catch (_) { fail('无法连接本机学习台'); }
  }
  function displayQuestion(question) {
    $('quiz').hidden = false;
    $('question').textContent = question;
    $('answer').textContent = '';
  }
  function command(job, q, step, index) {
    job.lastAction = Date.now();
    return {id:crypto.randomUUID(), key:q.key, step, index, mask:q.checked?.join(',')};
  }

  // At most one change against each observed state. No retrying a submit or a rejected selection.
  function handleQuiz(deck) {
    const {instance, quiz:q} = deck.state;
    const now = Date.now();
    if (q.block) {
      if (episode) closeQuiz();
      status(q.block, true); return;
    }
    if (q.action === 'continue') {
      cancel();
      if (cfg.mode === 'auto' && episode?.sent && !episode.manual && lastSent?.instance === instance && !lastSent.used && now - lastSent.at < 12000) {
        lastSent.used = true;
        status('已提交，正在返回视频。');
        return command(episode, q, 'continue');
      }
      status('请在原页查看反馈并继续。',true); return;
    }
    if (!q.prompt) return;
    if (episode?.q?.key !== q.key) {
      closeQuiz();
      const job = {q, first:now, plan:null, selected:[], invoked:false, manual:false};
      episode = job;
      $('dismiss').textContent = '转为手动';
      displayQuestion(q.prompt);
      status('已暂停，正在确认视频弹题。');
      return;
    }
    const job = episode;
    if (job.manual) { status('请在原页处理本题，关闭弹题后自动继续。'); return; }
    if (job.sent) {
      status(now - job.lastAction > 6000 ? '已点提交，页面未关闭，请核对结果。' : '已点提交，等待页面反馈。');
      return;
    }
    if (job.warn) { status(job.warn,true); return; }
    if (now - job.first < 650) return;
    if (!job.invoked) {
      job.invoked = true;
      if (cfg.mode === 'pause') { status('已暂停，完成本题后自动继续。'); return; }
      const auto = cfg.mode === 'auto';
      if (q.checked.some(Boolean) || actions.has(q.prompt)) {
        job.warn = '发现已有选择或重复题目，请手动确认。'; return;
      }
      if (auto && !q.canSubmit) { job.warn = '未找到唯一提交按钮，请手动处理。'; return; }
      ask(job, q.prompt, auto);
      status(auto ? '正在获取本题答案。' : 'AI 仅提示，请手动选择和提交。');
      return;
    }
    if (!job.plan || cfg.mode !== 'auto' || now < job.notBefore) return;
    const selected = q.checked.flatMap((on,i) => on ? [i] : []);
    if (selected.some(i => !job.selected.includes(i))) {
      job.warn = '选择已被手动更改，已停止操作本题。'; return;
    }
    if (job.selected.some(i => !selected.includes(i))) {
      if (now - job.lastAction > 3200) job.warn = '选项未生效，已停止操作本题。';
      return;
    }
    const index = job.plan.find(i => !selected.includes(i));
    if (index !== undefined) {
      actions.add(q.prompt);
      job.selected.push(index);
      status('正在选择 ' + alpha[index] + '，等待页面确认。');
      return command(job, q, 'select', index);
    }
    if (!q.submitReady) {
      if (now - job.lastAction > 4000) job.warn = '提交按钮不可用，请手动确认。';
      return;
    }
    job.sent = true;
    lastSent = {instance, at:now, used:false};
    submitted++;
    save();
    status('正在提交视频练习。');
    return command(job,q,'submit');
  }

  function resetChapter() {
    closeQuiz();
    actions = new Set();
    lastPage = routeKey();
    changedAt = Date.now();
    waitingForReplacement = movedAt ? lastMedia : '';
    lastMedia = '';
    movedAt = endSince = emptySince = tabAt = 0;
    for (const d of remotes.values()) send(d,false);
    remotes.clear();
    driver.pause();
  }
  function tick() {
    if (!running) return;
    try { step(); }
    catch (err) { stop('页面发生变化，已暂停。' + String(err?.message || '').slice(0,70),true); }
  }
  function step() {
    if (document.hidden) { quiet(); return; }
    if (!CHAPTER.test(location.pathname) || courseKey() !== scope) {
      stop('课程已改变，请重新开启。',true); return;
    }
    if (routeKey() !== lastPage) resetChapter();
    if (Date.now() - savedAt >= 15000) { save(); savedAt = Date.now(); }
    if (review) { quiet(); return; }
    const list = decks();
    const media = list.filter(d => d.state.count);
    const c = catalog();
    const current = c.idx >= 0 ? '第 ' + (c.idx+1) + ' / ' + c.rows.length + ' 节' : '章节连播';
    $('counter').textContent = current + '   ·   已切换 ' + visited + ' 次   ·   提交尝试 ' + submitted + ' 次';
    if (movedAt) {
      quiet();
      if (Date.now() - movedAt > 12000) stop('未检测到切章结果，已暂停，避免重复点击。',true);
      return;
    }
    const pending = list.filter(d => d.state.quiz);
    if (pending.length) {
      endSince = 0;
      if (pending.length > 1) {
        closeQuiz(); quiet(); status('同时出现多个弹窗，暂停自动处理。',true); return;
      }
      const cmd = handleQuiz(pending[0]);
      for (const d of list) send(d, false, d === pending[0] ? cmd : null);
      return;
    }
    if (episode) closeQuiz();
    const stamp = media.map(d => d.state.media).join(';');
    if (waitingForReplacement && stamp === waitingForReplacement && media.every(d => d.state.allEnded)) {
      quiet();
      if (Date.now() - changedAt > 15000) stop('新播放器未就绪，已停在当前章节。',true);
      else status('等待下一节播放器就绪…');
      return;
    }
    if (media.length) waitingForReplacement = '';
    if (stamp !== lastMedia) { lastMedia = stamp; endSince = 0; }
    const active = media.find(d => !d.state.allEnded);
    for (const d of list) send(d, d === active);
    if (!media.length) {
      if (!emptySince) emptySince = Date.now();
      const wait = Date.now() - emptySince;
      if (wait > 30000) { stop('没有可播放的视频，请检查当前章节及脚本权限。',true); return; }
      if (wait > 6000 && c.done && cfg.autoNext && !documents().some(d => shown(d,'iframe').some(f => PLAYER.test(f.src)))) {
        advance(c); return;
      }
      openVideoTab();
      status('正在查找本节视频…');
      return;
    }
    emptySince = 0;
    if (active) {
      endSince = 0;
      const s = active.state;
      const clock = n => Number.isFinite(n) && n >= 0 ? Math.floor(n/60) + ':' + String(n%60).padStart(2,'0') : '--:--';
      if (s.rejected) status('浏览器未允许自动播放，请手动点一次视频。',true);
      else status((active.source ? '嵌入播放器' : '本节视频') + ' · ' + (s.paused ? '准备播放' : '播放中') +
        ' ' + clock(s.time) + ' / ' + clock(s.duration) + ' · ' + s.rate + '×');
      return;
    }
    if (!cfg.autoNext) { stop('本节视频已播完，自动下一节未开启。'); return; }
    if (!endSince) endSince = Date.now();
    if (Date.now() - endSince < 1600) { status('视频已结束，等待平台确认任务点。'); return; }
    advance(c);
  }


  let savedAt = 0;
  function start() {
    if (running) return;
    runId++;
    running = true;
    resetChapter();
    render();
    save();
    cycle = setInterval(tick,500);
    tick();
  }
  function stop(reason, warning=false) {
    running = false;
    runId++;
    clearInterval(cycle);
    closeQuiz();
    quiet();
    save();
    render();
    status(reason,warning);
  }
  document.addEventListener('visibilitychange', () => {
    if (!running) return;
    if (document.hidden) {
      cancel();
      if (episode && !episode.sent) episode.manual = true;
      quiet();
      endSince = 0;
      status('已暂停，返回此页后继续。');
    } else tick();
  });
  window.addEventListener('pagehide', () => {
    save();
    cancel();
    driver.pause();
  });

  // Keep installation as a single file; controls use only textContent for page/model data.
  if (document.getElementById('hnust-autoplay-panel')) return;
  const panel = document.createElement('aside');
  panel.id = 'hnust-autoplay-panel';
  panel.setAttribute('aria-label','湖科大学习台视频助手');
  panel.innerHTML = `
    <style>
      #hnust-autoplay-panel { position:fixed; right:14px; bottom:14px; z-index:2147483000;
        box-sizing:border-box; width:min(320px,calc(100vw - 28px)); overflow:auto; max-height:calc(100vh - 28px);
        color:#f6f4ec; background:#103b32; border:1px solid #ad965e; border-radius:16px;
        box-shadow:0 12px 34px #071b1844; padding:14px; font:13px/1.5 "Microsoft YaHei",sans-serif; text-align:left; }
      #hnust-autoplay-panel * { box-sizing:border-box; font:inherit; color:inherit; }
      #hnust-autoplay-panel [hidden] {display:none!important}
      #hnust-autoplay-panel .hp-row {display:flex; align-items:center; gap:8px; justify-content:space-between;}
      #hnust-autoplay-panel button,#hnust-autoplay-panel select {border:1px solid #699084;
        background:#174a40; padding:4px 8px; border-radius:7px; height:auto; width:auto; cursor:pointer;}
      #hnust-autoplay-panel button[data-hp-toggle] {color:#18342c; background:#f1ce8a; font-weight:700; border:0; padding:6px 11px;}
      #hnust-autoplay-panel strong {font:700 16px/1.3 "Microsoft YaHei",sans-serif; color:#f2d9ac;}
      #hnust-autoplay-panel [data-hp-status] {margin:7px 0 9px; color:#d8f1df; overflow-wrap:anywhere;}
      #hnust-autoplay-panel .hp-note {font-size:12px; margin-top:8px; color:#bed6cc;}
      #hnust-autoplay-panel label {display:flex;align-items:center;gap:4px;cursor:pointer;}
      #hnust-autoplay-panel input {margin:0; accent-color:#ecc680;width:14px;height:14px;}
      #hnust-autoplay-panel .hp-box {padding:9px; background:#fff8e8; color:#203931; border-radius:9px; margin-top:9px;}
      #hnust-autoplay-panel .hp-box button {font-size:12px; background:white; border-color:#b2bfb3;}
      #hnust-autoplay-panel .hp-box>div:not(.hp-row) {white-space:pre-wrap; overflow:auto; overflow-wrap:anywhere; max-height:125px; margin-bottom:7px;}
      #hnust-autoplay-panel summary {cursor:pointer;}
      #hnust-autoplay-panel textarea {display:block; width:100%; color:#142e23; background:white; min-height:50px; margin:6px 0;}
    </style>
    <div class="hp-row">
      <strong>湖科大 · 视频连播</strong>
      <button type="button" data-hp-fold aria-label="收起或展开设置">收起</button>
      <button type="button" data-hp-toggle>▶ 自动播放</button>
    </div>
    <div class="hp-note" data-hp-counter>学习通 · 开发版 0.3</div>
    <div role="status" data-hp-status>请打开要开始的章节，选择弹题处理方式。</div>
    <div data-hp-settings>
      <div class="hp-row">
        <select data-hp-speed aria-label="播放速度"><option value="1">1×</option><option value="1.25">1.25×</option><option value="1.5">1.5×</option><option value="2">2×</option></select>
        <label><input type="checkbox" data-hp-mute>静音</label>
        <label><input type="checkbox" data-hp-next>自动下一节</label>
      </div>
      <label class="hp-row" style="margin-top:9px">视频弹题
        <select data-hp-mode><option value="pause">暂停等我</option><option value="hint">AI 只提示</option><option value="auto">AI 选择并提交</option></select>
      </label>
      <div class="hp-note" data-hp-note></div>
      <details class="hp-note"><summary>手动粘贴练习问 AI</summary>
        <textarea data-hp-input placeholder="粘贴题干和选项"></textarea><button data-hp-manual type="button">获取提示</button>
      </details>
    </div>
    <div class="hp-box" data-hp-quiz hidden>
      <div data-hp-question></div><div data-hp-answer></div>
      <div class="hp-row"><button type="button" data-hp-ask>重新获取提示</button><button type="button" data-hp-dismiss>转为手动</button></div>
    </div>`;
  document.body.appendChild(panel);
  const $ = name => panel.querySelector('[data-hp-' + name + ']');
  function status(text, warning=false) {
    $('status').textContent = text;
    $('status').style.color = warning ? '#ffda98' : '#d8f1df';
    if (warning) unfold();
  }
  function unfold() { $('settings').hidden = false; $('fold').textContent = '收起'; }
  function render() {
    $('toggle').textContent = running ? '■ 停止' : '▶ 自动播放';
    $('mode').value = cfg.mode;
    $('mute').checked = cfg.muted;
    $('next').checked = cfg.autoNext;
    $('speed').value = String(cfg.speed);
    $('note').textContent = cfg.mode === 'auto' ? '仅对允许自动操作的非计分视频练习启用。模型可能答错，遇到不确定项会暂停。' :
      cfg.mode === 'hint' ? '题面会发送给学习台配置的模型，由你选择、提交。' : '遇到弹题先暂停，手动作答后继续。';
  }
  $('toggle').onclick = () => running ? stop('已停止，可随时重新开始。') : start();
  $('fold').onclick = () => {
    $('settings').hidden = !$('settings').hidden;
    $('fold').textContent = $('settings').hidden ? '展开' : '收起';
  };
  $('speed').onchange = () => {cfg.speed = Number($('speed').value); save();};
  $('mute').onchange = () => {cfg.muted = $('mute').checked; save();};
  $('next').onchange = () => {cfg.autoNext = $('next').checked; save();};
  $('mode').onchange = ev => {
    const mode = $('mode').value;
    if (mode === 'auto' && (!ev.isTrusted || !window.confirm(
      '开启本次课程的自动练习？\n题目和选项将发给已配置的模型，可能产生费用。助手将点击选项并提交，模型可能答错。\n仅限允许自动操作的非计分视频练习。请确认课程允许。'))) {
      render(); return;
    }
    closeQuiz();
    cfg.mode = mode;
    save(); render();
  };
  $('ask').onclick = () => {
    const text = $('question').textContent;
    if (!text) return;
    if (episode) episode.manual = true;
    ask(episode,text,false);
  };
  $('dismiss').onclick = () => {
    if (review) closeQuiz();
    else {
      cancel();
      if (episode) episode.manual = true;
      lastSent = null;
      $('quiz').hidden = true;
    }
    status('已转为手动，原页弹题关闭后继续。');
  };
  $('manual').onclick = () => {
    const text = $('input').value.trim();
    if (!text) { status('请先粘贴题面。',true); return; }
    closeQuiz();
    review = true;
    if (running) quiet();
    displayQuestion(text);
    $('dismiss').textContent = '关闭提示';
    ask(null,text,false);
  };
  const resume = restore();
  render();
  if (resume) start();
})();
