/* 湖科大学习台 · 前端（原生 JS 单页） */
'use strict';

const DEFAULT_INTRO = '湖南科技大学肇始于1949年成立的湘北建设学院，2003年由湘潭工学院与湘潭师范学院合并组建而成，是湖南省人民政府与自然资源部共建高校、湖南省“双一流”建设高校。学校现有21个教学院和潇湘学院（独立学院），工程学、化学、计算机科学、材料科学、地球科学、环境/生态学、社会科学总论等7个学科进入ESI全球排名前1%。';

const QUICK_LINKS = [
  { label: '请假', sub: '智慧学工 · 学生请假', tag: '学工', ch: '假', hot: true, url: 'https://xgxt.hnust.edu.cn/' },
  { label: '占教室', sub: '教务 · 教室借用申请', tag: '教务', ch: '教', hot: true, url: 'https://kdjw.hnust.edu.cn/jsxsd/sso.jsp?jumpUrl=/kbxx/jsjy_query' },
  { label: '成绩查询', sub: '教务系统', tag: '教务', ch: '成', url: 'https://kdjw.hnust.edu.cn/jsxsd/sso.jsp?jumpUrl=/kscj/cjcx_frm' },
  { label: '学生课表', sub: '教务系统', tag: '教务', ch: '课', url: 'https://kdjw.hnust.edu.cn/jsxsd/sso.jsp?jumpUrl=/xskb/xskb_list.do' },
  { label: '考试安排', sub: '教务系统', tag: '教务', ch: '考', url: 'https://kdjw.hnust.edu.cn/jsxsd/sso.jsp?jumpUrl=/xsks/xsksap_query' },
  { label: '课程评价', sub: '教务系统', tag: '教务', ch: '评', url: 'https://kdjw.hnust.edu.cn/jsxsd/sso.jsp?jumpUrl=/xspj/xspj_find.do' },
  { label: '创新学分', sub: '教务系统', tag: '教务', ch: '创', url: 'https://kdjw.hnust.edu.cn/jsxsd/sso.jsp?jumpUrl=/pyfa/cxxfsb_query' },
  { label: '教学周历', sub: '本科生院', tag: '校历', ch: '历', url: 'https://jwc.hnust.edu.cn/sylm/jxrl/index.htm' },
  { label: '图书馆', sub: '馆藏 · 数据库 · 借阅', tag: '资源', ch: '图', url: 'https://lib.hnust.edu.cn/' },
  { label: '中国知网', sub: 'CNKI · 期刊 / 学位论文', tag: '文献', ch: '知', url: 'https://www.cnki.net/' },
  { label: '智慧学工', sub: '学工系统', tag: '学工', ch: '工', url: 'https://xgxt.hnust.edu.cn/' },
  { label: 'WebVPN', sub: '校外访问校内资源', tag: '网络', ch: 'V', url: 'https://webvpn.hnust.edu.cn/login' },
  { label: '融合门户', sub: '统一身份认证', tag: '门户', ch: '门', url: 'https://i.hnust.edu.cn/portal' },
  { label: '教务系统', sub: 'kdjw.hnust.edu.cn', tag: '教务', ch: '务', url: 'https://kdjw.hnust.edu.cn/' },
];

const CONTACT = {
  github: 'https://github.com/Arecanronglin',
  githubUser: 'Arecanronglin',
  qq: '2319241613',
  emails: [
    { addr: 'arecan114514@gmail.com', label: 'Gmail', icon: 'G', tone: 'gmail', primary: true },
    { addr: '2319241613@qq.com', label: 'QQ 邮箱', icon: 'Q', tone: 'qq', primary: false },
  ],
};

const CONTACT_TOPICS = {
  bug: {
    label: '🐞 Bug 反馈',
    subject: '湖科大学习台 · Bug 反馈',
    body: '你好 Ronglin_Are，我在用湖科大学习台时遇到了一个问题：\n\n1. 在哪个页面：\n2. 我做了什么：\n3. 看到了什么：\n4. 期望是什么：\n\n（如果方便，附个截图更好）\n',
  },
  feature: {
    label: '💡 功能建议',
    subject: '湖科大学习台 · 功能建议',
    body: '你好 Ronglin_Are，我有个功能建议：\n\n1. 想加的功能：\n2. 用在什么场景：\n\n',
  },
  hello: {
    label: '👋 打个招呼',
    subject: '你好 Ronglin_Are',
    body: '你好 Ronglin_Are，\n\n',
  },
};

const AI_PROVIDERS = [
  { id: 'deepseek', name: 'DeepSeek', baseUrl: 'https://api.deepseek.com/v1', model: 'deepseek-chat', note: '官方 API' },
  { id: 'doubao', name: '豆包（火山方舟）', baseUrl: 'https://ark.cn-beijing.volces.com/api/v3', model: 'doubao-seed-1-6-250615', note: '模型名可填接入点 ID' },
  { id: 'qwen', name: '通义千问（阿里云百炼）', baseUrl: 'https://dashscope.aliyuncs.com/compatible-mode/v1', model: 'qwen-plus', note: '兼容模式' },
  { id: 'zhipu', name: '智谱 GLM', baseUrl: 'https://open.bigmodel.cn/api/paas/v4', model: 'glm-4-flash', note: 'glm-4-flash 有免费额度' },
  { id: 'moonshot', name: '月之暗面 Kimi', baseUrl: 'https://api.moonshot.cn/v1', model: 'moonshot-v1-8k', note: 'Kimi' },
  { id: 'siliconflow', name: '硅基流动 SiliconFlow', baseUrl: 'https://api.siliconflow.cn/v1', model: 'deepseek-ai/DeepSeek-V3', note: '可用多种开源模型' },
  { id: 'openai', name: 'OpenAI', baseUrl: 'https://api.openai.com/v1', model: 'gpt-4o-mini', note: '官方 API' },
  { id: 'ollama', name: 'Ollama / 本地模型', baseUrl: 'http://127.0.0.1:11434/v1', model: 'qwen2.5:7b', note: '本地无需 key' },
  { id: 'custom', name: '自定义 OpenAI 兼容服务', baseUrl: '', model: '', note: '任何支持 /chat/completions 的服务' },
];

const S = {
  loggedIn: false,
  user: null,
  courses: [],
  semester: '',
  hnust: null,
  hnustLoading: true,
  qr: { phase: 'idle' },
  qrStarting: false,
  qrTimer: null,
  qrAuto: null,
  detail: {},
  demo: null,
  route: { name: 'home' },
  zhs: { loggedIn: false, user: null, courses: [], lastError: '', qr: { phase: 'idle' } },
  zhsQrStarting: false,
  zhsQrTimer: null,
  zhsQrAuto: null,
  zhsDetail: {},
  filter: 'all',
  courseSearch: '',
  ai: { config: null, chat: [], busy: false, loaded: false },
  contact: { github: null, loading: false, error: '' },
  extras: {},
  notes: { status: null, title: '', course: '', file: null, fileName: '', transcript: '', trInfo: null, trStatus: '', generating: false, notes: null, error: '', resultTab: 'notes', busy: '' },
  hnustConn: { status: null, portal: null, timer: null },
  ykt: { loggedIn: false, user: null, courses: [], host: '', lastError: '', qr: { phase: 'idle' }, qrStarting: false, timer: null, auto: null },
  exam: { sem: null },
};

/* ------------------------------------------------------------------ */
/* 小工具                                                              */
/* ------------------------------------------------------------------ */

const ESC_MAP = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' };
function esc(v) {
  return String(v == null ? '' : v).replace(/[&<>"']/g, (m) => ESC_MAP[m]);
}

function safeUrl(u, fallback) {
  const s = String(u || '').trim();
  if (/^https?:\/\//i.test(s)) return s;
  if (s.startsWith('#/')) return s;
  return fallback || '#/';
}

function icon(name, cls) {
  return `<svg class="ic ${cls || ''}" aria-hidden="true"><use href="#i-${name}"></use></svg>`;
}

async function api(path, opts) {
  const res = await fetch(path, Object.assign({ headers: { Accept: 'application/json' } }, opts || {}));
  let data = null;
  try {
    data = await res.json();
  } catch (e) {
    data = null;
  }
  if (!res.ok) {
    const msg = (data && (data.error || data.message)) || ('请求失败（HTTP ' + res.status + '）');
    const err = new Error(msg);
    err.data = data;
    throw err;
  }
  return data;
}

let toastTimer = null;
function toast(msg) {
  const el = document.getElementById('toast');
  if (!el) return;
  el.textContent = msg;
  el.classList.add('show');
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => el.classList.remove('show'), 3800);
}

function avatarHtml(u, size) {
  const px = size || 34;
  const name = (u && u.name) || '同';
  const initial = esc(name.slice(0, 1));
  const src = u && u.avatar ? esc(u.avatar) : '';
  return `<span class="avatar" style="width:${px}px;height:${px}px;font-size:${Math.round(px * 0.42)}px"><i>${initial}</i>${src ? `<img src="${src}" alt="" onerror="this.remove()">` : ''}</span>`;
}

function coverSrc(c) {
  return (c && (c.coverLocal || c.cover)) || '';
}

function anyLoggedIn() {
  return !!S.loggedIn || !!(S.zhs && S.zhs.loggedIn);
}

function connectedPlatforms() {
  return (S.loggedIn ? 1 : 0) + (S.zhs && S.zhs.loggedIn ? 1 : 0);
}

function primaryUser() {
  return S.user || (S.zhs && S.zhs.user) || null;
}

function allCourses() {
  const cxList = S.loggedIn ? S.courses.map((c) => Object.assign({}, c, { platform: 'cx' })) : [];
  const zhsList = S.zhs && S.zhs.loggedIn ? (S.zhs.courses || []).map((c) => Object.assign({}, c, { platform: 'zhs' })) : [];
  return cxList.concat(zhsList);
}

function fmtDur(sec) {
  let n = Math.max(0, Math.round(Number(sec) || 0));
  const h = Math.floor(n / 3600);
  const m = Math.floor((n % 3600) / 60);
  const s = n % 60;
  return h > 0 ? `${h}:${pad2(m)}:${pad2(s)}` : `${m}:${pad2(s)}`;
}

function formatDateRange(s) {
  return String(s || '').replace(/\s*[～~]\s*/g, ' – ').replace(/开课时间[：:]?/g, '').trim();
}

function pad2(n) {
  return String(n).padStart(2, '0');
}

function cnDate() {
  const d = new Date();
  const wd = ['日', '一', '二', '三', '四', '五', '六'][d.getDay()];
  return `${d.getFullYear()}年${d.getMonth() + 1}月${d.getDate()}日 · 星期${wd}`;
}

function clampPct(v) {
  const n = Number(v);
  if (!isFinite(n)) return 0;
  return Math.max(0, Math.min(100, n));
}

/* ------------------------------------------------------------------ */
/* 头部 / 路由                                                         */
/* ------------------------------------------------------------------ */

function parseHash() {
  const raw = (location.hash || '').replace(/^#\/?/, '');
  const parts = raw.split('/').filter(Boolean).map((p) => {
    try { return decodeURIComponent(p); } catch (e) { return p; }
  });
  if (!parts.length) return { name: 'home' };
  if (parts[0] === 'courses') return { name: 'courses' };
  if (parts[0] === 'hnust') return { name: 'hnust' };
  if (parts[0] === 'study') return { name: 'study' };
  if (parts[0] === 'notes') return { name: 'notes' };
  if (parts[0] === 'ykt') return { name: 'ykt' };
  if (parts[0] === 'exam' || parts[0] === 'resources') return { name: 'exam' };
  if (parts[0] === 'contact') return { name: 'contact' };
  if (parts[0] === 'cx') return { name: 'courses', presetCx: true };
  if (parts[0] === 'course' && parts.length >= 3) {
    return { name: 'course', courseId: parts[1], clazzId: parts[2] };
  }
  if (parts[0] === 'zhs' && parts[1] === 'course' && parts.length >= 3) {
    return { name: 'zhs-course', zhsId: parts[2] };
  }
  if (parts[0] === 'zhs') return { name: 'courses', presetZhs: true };
  return { name: 'home' };
}

function navKey(r) {
  if (r.name === 'home') return 'home';
  if (r.name === 'hnust') return 'hnust';
  if (r.name === 'study') return 'study';
  if (r.name === 'notes') return 'notes';
  if (r.name === 'ykt') return 'ykt';
  if (r.name === 'exam') return 'exam';
  if (r.name === 'contact') return 'contact';
  if (r.name === 'course' || r.presetCx || (r.name === 'courses' && S.filter === 'cx')) return 'cx';
  if (r.name === 'zhs-course' || r.presetZhs || (r.name === 'courses' && S.filter === 'zhs')) return 'zhs';
  return '';
}

function renderHeader() {
  const active = navKey(S.route);
  document.querySelectorAll('#mainNav a').forEach((a) => {
    a.classList.toggle('active', a.dataset.nav === active);
  });
  const el = document.getElementById('userArea');
  if (!el) return;
  const pu = primaryUser();
  if (anyLoggedIn() && pu) {
    const cnt = connectedPlatforms();
    const status = cnt >= 2 ? '学习通 · 知到 已连接' : (S.loggedIn ? '学习通已连接' : '知到已连接');
    const action = S.loggedIn ? 'logout' : 'zhs-logout';
    const title = S.loggedIn ? '退出学习通登录' : '退出知到登录';
    el.innerHTML = `<div class="user-chip">${avatarHtml(pu, 32)}<span class="u-txt"><strong>${esc(pu.name)}</strong><small>${status}</small></span></div><button class="icon-btn" type="button" data-action="${action}" title="${title}" aria-label="${title}">${icon('logout')}</button>`;
  } else {
    el.innerHTML = `<button class="login-link" type="button" data-action="login">${icon('qr', 'ic-sm')} 扫码登录</button>`;
  }
}

function crumbsHtml(items, light) {
  const parts = items.map((it, i) => {
    const last = i === items.length - 1;
    if (last || !it[1]) return `<span class="${last ? 'cur' : ''}">${esc(it[0])}</span>`;
    return `<a href="${esc(it[1])}">${esc(it[0])}</a>`;
  });
  return `<div class="crumbs${light ? ' light' : ''}">${parts.join('<span class="sep">/</span>')}</div>`;
}

async function renderRoute(opts) {
  const o = opts || {};
  const r = parseHash();
  const prevRoute = S.route;
  const prevName = prevRoute.name;
  S.route = r;
  if (r.name === 'courses') {
    const prevPreset = prevRoute.presetZhs ? 'zhs' : (prevRoute.presetCx ? 'cx' : 'all');
    const want = r.presetZhs ? 'zhs' : (r.presetCx ? 'cx' : 'all');
    if (prevName !== 'courses') {
      S.filter = want;
      S.courseSearch = '';
    } else if (want !== 'all' && prevPreset !== want) {
      S.filter = want;
    } else if (want === 'all' && prevPreset !== 'all') {
      S.filter = 'all';
    }
  }
  renderHeader();
  if (o.scroll !== false) window.scrollTo(0, 0);
  const view = document.getElementById('view');
  if (r.name === 'home') {
    view.innerHTML = homeHtml();
    afterRender();
  } else if (r.name === 'courses') {
    view.innerHTML = coursesHtml();
    afterRender();
  } else if (r.name === 'hnust') {
    view.innerHTML = hnustHtml();
    afterRender();
  } else if (r.name === 'study') {
    await renderStudyPage();
  } else if (r.name === 'notes') {
    await renderNotesPage();
  } else if (r.name === 'ykt') {
    await renderYktPage();
  } else if (r.name === 'exam') {
    renderExamPage();
  } else if (r.name === 'contact') {
    await renderContactPage();
  } else if (r.name === 'course') {
    await renderCoursePage(r.courseId, r.clazzId);
  } else if (r.name === 'zhs-course') {
    await renderZhsCoursePage(r.zhsId);
  } else {
    location.hash = '#/';
  }
}

function afterRender() {
  const qi = document.getElementById('courseSearch');
  if (qi) {
    qi.addEventListener('input', () => {
      S.courseSearch = qi.value;
      renderCourseArea();
    });
  }
  if (S.route.name === 'home') { loadDashboard(); loadPersonal(); }
  if (S.route.name === 'hnust') {
    initOfficialFrame(false);
    hnustInitConnect();
  }
}

/* ------------------------------------------------------------------ */
/* 扫码登录                                                            */
/* ------------------------------------------------------------------ */

function qrInnerHtml() {
  const q = S.qr || {};
  if (q.phase === 'success') {
    return `<div class="qr-box"><div class="qr-success"><span class="ok-ring">${icon('check')}</span><strong>登录成功</strong><span>正在同步学习通课程…</span></div></div>`;
  }
  if (q.phase === 'loading' || (!q.image && q.phase !== 'error')) {
    return `<div class="qr-box"><div class="qr-cap">${icon('qr', 'ic-sm')} 学习通扫码登录</div><div class="qr-skeleton"><span class="spinner"></span></div><div class="qr-status">正在生成登录二维码…</div></div>`;
  }
  if (q.phase === 'error') {
    return `<div class="qr-box"><div class="qr-cap">${icon('qr', 'ic-sm')} 学习通扫码登录</div><div class="qr-error">${icon('qr', 'ic-lg')}<p>${esc(q.message || '二维码加载失败')}</p><button class="btn btn-dark btn-sm" type="button" data-action="qr-refresh">${icon('refresh', 'ic-sm')} 重新获取</button></div></div>`;
  }
  const expired = q.phase === 'expired';
  return `<div class="qr-box">
    <div class="qr-cap">${icon('qr', 'ic-sm')} 学习通扫码登录</div>
    <div class="qr-frame">
      <img class="qr-img" id="qrImg" src="${q.image}" alt="学习通登录二维码" onerror="this.parentElement.classList.add('qr-broken')">
      ${expired ? `<div class="qr-mask"><p>二维码已失效<br>正在为你刷新…</p><button class="btn btn-dark btn-sm" type="button" data-action="qr-refresh">${icon('refresh', 'ic-sm')} 立即刷新</button></div>` : ''}
    </div>
    <div class="qr-status${q.phase === 'scanned' ? ' ok' : ''}">${esc(q.mes || '请用学习通 App 扫一扫')}</div>
    <button class="qr-refresh" type="button" data-action="qr-refresh">${icon('refresh', 'ic-sm')} 刷新二维码</button>
  </div>`;
}

function updateQrDom() {
  const el = document.getElementById('qrArea');
  if (!el) return;
  el.innerHTML = qrInnerHtml();
}

function clearQrTimers() {
  clearTimeout(S.qrTimer);
  clearTimeout(S.qrAuto);
  S.qrTimer = null;
  S.qrAuto = null;
}

async function startQr(force) {
  if (S.loggedIn || S.qrStarting) return;
  if (!force && S.qr && ['loading', 'waiting', 'scanned'].includes(S.qr.phase)) return;
  S.qrStarting = true;
  clearQrTimers();
  S.qr = { phase: 'loading', mes: '正在生成登录二维码…', id: null, image: '' };
  updateQrDom();
  try {
    const data = await api('/api/qr/new' + (force ? '?force=1' : ''), { method: 'POST' });
    if (!data || !data.ok) throw new Error((data && data.error) || '获取二维码失败');
    S.qr = { phase: 'waiting', id: data.id, image: data.image, mes: '请用学习通 App 扫一扫', errs: 0 };
    updateQrDom();
    schedulePoll(1600);
  } catch (e) {
    S.qr = { phase: 'error', message: (e && e.message) || '二维码加载失败，请重试' };
    updateQrDom();
  } finally {
    S.qrStarting = false;
  }
}

function schedulePoll(delay) {
  clearTimeout(S.qrTimer);
  S.qrTimer = setTimeout(pollQr, delay || 1800);
}

async function pollQr() {
  if (S.loggedIn) return;
  const q = S.qr;
  if (!q || !q.id || !['waiting', 'scanned'].includes(q.phase)) return;
  let d = null;
  try {
    d = await api('/api/qr/status?id=' + encodeURIComponent(q.id));
  } catch (e) {
    if (S.qr !== q) return;
    q.errs = (q.errs || 0) + 1;
    if (q.errs >= 4) {
      S.qr = { phase: 'error', message: '查询扫码状态失败：' + ((e && e.message) || '网络错误') };
      updateQrDom();
      return;
    }
    schedulePoll(3000);
    return;
  }
  if (S.qr !== q) return;
  if (d.status === 'success') {
    onLoginSuccess(d);
    return;
  }
  if (d.status === 'expired') {
    S.qr = Object.assign({}, q, { phase: 'expired', mes: d.message || '二维码已失效，正在刷新…' });
    updateQrDom();
    clearTimeout(S.qrAuto);
    S.qrAuto = setTimeout(() => {
      // 自动换码不强制：若另一个标签页已经换好新码，就直接复用它
      if (!S.loggedIn && S.qr && S.qr.phase === 'expired') startQr(false);
    }, 1600);
    return;
  }
  if (d.status === 'error') {
    S.qr = Object.assign({}, q, { phase: 'error', message: d.message || '登录失败，请刷新重试' });
    updateQrDom();
    return;
  }
  q.errs = 0;
  let phase = 'waiting';
  let mes = '请用学习通 App 扫一扫';
  if (d.scanned) {
    phase = 'scanned';
    mes = '已扫码，请在手机上点「确认登录」';
  } else if (d.mes && !/未登录/.test(d.mes)) {
    mes = d.mes;
    if (/扫|确认/.test(d.mes)) phase = 'scanned';
  }
  if (q.phase !== phase || q.mes !== mes) {
    q.phase = phase;
    q.mes = mes;
    updateQrDom();
  }
  schedulePoll(1800);
}

function onLoginSuccess(d) {
  clearQrTimers();
  S.loggedIn = true;
  S.user = d.user || S.user;
  S.courses = d.courses || [];
  S.detail = {};
  S.extras = {};
  resetDashboard();
  S.qr = { phase: 'success' };
  renderHeader();
  renderRoute({ scroll: false });
  const n = S.courses.length;
  toast(`登录成功，欢迎 ${(S.user && S.user.name) || '同学'}！已同步 ${n} 门学习通课程`);
}

function goLogin() {
  if (anyLoggedIn()) return;
  if (S.route.name !== 'home' && S.route.name !== 'courses') {
    location.hash = '#/courses';
    setTimeout(() => {
      const el = document.getElementById('loginPanel') || document.getElementById('zhsLoginPanel');
      if (el) el.scrollIntoView({ behavior: 'smooth', block: 'center' });
      if (!S.qr || !S.qr.id || S.qr.phase === 'error') startQr(true);
    }, 280);
    return;
  }
  if (S.route.name === 'courses' && S.filter !== 'all') {
    S.filter = 'all';
    renderRoute({ scroll: false });
  }
  const el = document.getElementById('loginPanel') || document.getElementById('zhsLoginPanel');
  if (el) el.scrollIntoView({ behavior: 'smooth', block: 'center' });
  if (!S.qr || !S.qr.id || S.qr.phase === 'error') startQr(true);
  else if (S.qr.phase === 'expired') startQr(true);
}

async function doLogout() {
  if (!window.confirm('确定退出学习通登录吗？')) return;
  try {
    await api('/api/logout', { method: 'POST' });
  } catch (e) { /* 忽略 */ }
  clearQrTimers();
  S.loggedIn = false;
  S.user = null;
  S.courses = [];
  S.detail = {};
  S.extras = {};
  resetDashboard();
  S.qr = { phase: 'idle' };
  renderHeader();
  await renderRoute({ scroll: false });
  startQr(true);
  toast('已退出学习通登录');
}

async function doRelogin() {
  try {
    await api('/api/logout', { method: 'POST' });
  } catch (e) { /* 忽略 */ }
  clearQrTimers();
  S.loggedIn = false;
  S.user = null;
  S.courses = [];
  S.detail = {};
  S.extras = {};
  resetDashboard();
  S.qr = { phase: 'idle' };
  renderHeader();
  await renderRoute({ scroll: false });
  startQr(true);
}

/* ------------------------------------------------------------------ */
/* 知到（智慧树）扫码登录                                               */
/* ------------------------------------------------------------------ */

function zhsQrInnerHtml() {
  const q = (S.zhs && S.zhs.qr) || {};
  if (q.phase === 'success') {
    return `<div class="qr-box"><div class="qr-success"><span class="ok-ring">${icon('check')}</span><strong>知到已连接</strong><span>正在同步知到课程…</span></div></div>`;
  }
  if (q.phase === 'loading' || (!q.image && q.phase !== 'error')) {
    return `<div class="qr-box"><div class="qr-cap">${icon('qr', 'ic-sm')} 知到扫码登录</div><div class="qr-skeleton"><span class="spinner"></span></div><div class="qr-status">正在生成知到二维码…</div></div>`;
  }
  if (q.phase === 'error') {
    return `<div class="qr-box"><div class="qr-cap">${icon('qr', 'ic-sm')} 知到扫码登录</div><div class="qr-error">${icon('qr', 'ic-lg')}<p>${esc(q.message || '知到二维码加载失败')}</p><button class="btn btn-dark btn-sm" type="button" data-action="zhs-qr-refresh">${icon('refresh', 'ic-sm')} 重新获取</button></div></div>`;
  }
  const expired = q.phase === 'expired';
  return `<div class="qr-box">
    <div class="qr-cap">${icon('qr', 'ic-sm')} 知到扫码登录</div>
    <div class="qr-frame">
      <img class="qr-img" id="zhsQrImg" src="${q.image}" alt="知到登录二维码" onerror="this.parentElement.classList.add('qr-broken')">
      ${expired ? `<div class="qr-mask"><p>二维码已失效<br>正在为你刷新…</p><button class="btn btn-dark btn-sm" type="button" data-action="zhs-qr-refresh">${icon('refresh', 'ic-sm')} 立即刷新</button></div>` : ''}
    </div>
    <div class="qr-status${q.phase === 'scanned' ? ' ok' : ''}">${esc(q.mes || '请用知到 App 扫一扫')}</div>
    <button class="qr-refresh" type="button" data-action="zhs-qr-refresh">${icon('refresh', 'ic-sm')} 刷新二维码</button>
  </div>`;
}

function updateZhsQrDom() {
  const el = document.getElementById('zhsQrArea');
  if (el) el.innerHTML = zhsQrInnerHtml();
}

function clearZhsQrTimers() {
  clearTimeout(S.zhsQrTimer);
  clearTimeout(S.zhsQrAuto);
  S.zhsQrTimer = null;
  S.zhsQrAuto = null;
}

async function startZhsQr(force) {
  if (S.zhs.loggedIn || S.zhsQrStarting) return;
  if (!force && S.zhs.qr && ['loading', 'waiting', 'scanned'].includes(S.zhs.qr.phase)) return;
  S.zhsQrStarting = true;
  clearZhsQrTimers();
  S.zhs.qr = { phase: 'loading', mes: '正在生成知到登录二维码…', id: null, image: '' };
  updateZhsQrDom();
  try {
    const data = await api('/api/zhs/qr/new' + (force ? '?force=1' : ''), { method: 'POST' });
    if (!data || !data.ok) throw new Error((data && data.error) || '获取知到二维码失败');
    S.zhs.qr = { phase: 'waiting', id: data.id, image: data.image, mes: '请用知到 App 扫一扫', errs: 0 };
    updateZhsQrDom();
    scheduleZhsPoll(1600);
  } catch (e) {
    S.zhs.qr = { phase: 'error', message: (e && e.message) || '知到二维码加载失败' };
    updateZhsQrDom();
  } finally {
    S.zhsQrStarting = false;
  }
}

function scheduleZhsPoll(delay) {
  clearTimeout(S.zhsQrTimer);
  S.zhsQrTimer = setTimeout(pollZhsQr, delay || 1800);
}

async function pollZhsQr() {
  if (S.zhs.loggedIn) return;
  const q = S.zhs.qr;
  if (!q || !q.id || !['waiting', 'scanned'].includes(q.phase)) return;
  let d = null;
  try {
    d = await api('/api/zhs/qr/status?id=' + encodeURIComponent(q.id));
  } catch (e) {
    if (S.zhs.qr !== q) return;
    q.errs = (q.errs || 0) + 1;
    if (q.errs >= 4) {
      S.zhs.qr = { phase: 'error', message: '查询知到扫码状态失败：' + ((e && e.message) || '网络错误') };
      updateZhsQrDom();
      return;
    }
    scheduleZhsPoll(3000);
    return;
  }
  if (S.zhs.qr !== q) return;
  if (d.status === 'success') {
    onZhsLoginSuccess(d);
    return;
  }
  if (d.status === 'expired') {
    S.zhs.qr = Object.assign({}, q, { phase: 'expired', mes: d.message || '二维码已失效，正在刷新…' });
    updateZhsQrDom();
    clearTimeout(S.zhsQrAuto);
    S.zhsQrAuto = setTimeout(() => {
      if (!S.zhs.loggedIn && S.zhs.qr && S.zhs.qr.phase === 'expired') startZhsQr(false);
    }, 1600);
    return;
  }
  if (d.status === 'error') {
    S.zhs.qr = Object.assign({}, q, { phase: 'error', message: d.message || '知到登录失败，请刷新重试' });
    updateZhsQrDom();
    return;
  }
  q.errs = 0;
  let phase = 'waiting';
  let mes = d.message || '请用知到 App 扫一扫';
  if (d.status === 'scanned') {
    phase = 'scanned';
    mes = d.message || '已扫码，请在知到 App 上确认登录';
  }
  if (q.phase !== phase || q.mes !== mes) {
    q.phase = phase;
    q.mes = mes;
    updateZhsQrDom();
  }
  scheduleZhsPoll(1800);
}

function onZhsLoginSuccess(d) {
  clearZhsQrTimers();
  S.zhs.loggedIn = true;
  S.zhs.user = d.user || S.zhs.user;
  S.zhs.courses = d.courses || [];
  S.zhs.lastError = d.lastError || '';
  S.zhs.qr = { phase: 'success' };
  S.zhsDetail = {};
  renderHeader();
  renderRoute({ scroll: false });
  const n = S.zhs.courses.length;
  if (S.zhs.lastError) toast('知到已连接，但读取课程失败：' + String(S.zhs.lastError).slice(0, 60));
  else toast(`知到已连接！已同步 ${n} 门知到课程`);
}

function goZhsLogin() {
  if (S.zhs.loggedIn) return;
  if (S.route.name !== 'home' && S.route.name !== 'courses') {
    location.hash = '#/courses';
    setTimeout(() => {
      const el = document.getElementById('zhsLoginPanel');
      if (el) el.scrollIntoView({ behavior: 'smooth', block: 'center' });
      if (!S.zhs.qr || !S.zhs.qr.id || S.zhs.qr.phase === 'error') startZhsQr(true);
    }, 280);
    return;
  }
  if (S.route.name === 'courses' && S.filter === 'cx') {
    S.filter = 'all';
    renderRoute({ scroll: false });
  }
  const el = document.getElementById('zhsLoginPanel');
  if (el) el.scrollIntoView({ behavior: 'smooth', block: 'center' });
  if (!S.zhs.qr || !S.zhs.qr.id || ['error', 'expired'].includes(S.zhs.qr.phase)) startZhsQr(true);
}

async function doZhsLogout() {
  if (!window.confirm('确定退出知到登录吗？')) return;
  try {
    await api('/api/zhs/logout', { method: 'POST' });
  } catch (e) { /* 忽略 */ }
  clearZhsQrTimers();
  S.zhs.loggedIn = false;
  S.zhs.user = null;
  S.zhs.courses = [];
  S.zhs.lastError = '';
  S.zhs.qr = { phase: 'idle' };
  S.zhsDetail = {};
  if (S.route.name === 'zhs-course') location.hash = '#/courses';
  renderHeader();
  await renderRoute({ scroll: false });
  startZhsQr(true);
  toast('已退出知到登录');
}

async function doZhsRelogin() {
  try {
    await api('/api/zhs/logout', { method: 'POST' });
  } catch (e) { /* 忽略 */ }
  clearZhsQrTimers();
  S.zhs.loggedIn = false;
  S.zhs.user = null;
  S.zhs.courses = [];
  S.zhs.lastError = '';
  S.zhs.qr = { phase: 'idle' };
  S.zhsDetail = {};
  renderHeader();
  await renderRoute({ scroll: false });
  startZhsQr(true);
}

/* ------------------------------------------------------------------ */
/* 首页                                                                */
/* ------------------------------------------------------------------ */

function heroHtml() {
  const hour = new Date().getHours();
  const hello = hour < 6 ? '夜深了' : hour < 11 ? '早上好' : hour < 14 ? '中午好' : hour < 18 ? '下午好' : '晚上好';
  const dateStr = cnDate();
  let side;
  if (anyLoggedIn()) {
    const pu = primaryUser() || { name: '同学' };
    const cnt = connectedPlatforms();
    side = `<div class="hero-card">
      <div class="hc-top"><span>${esc(dateStr)}</span><span class="live">${cnt >= 2 ? '学习通 · 知到 已连接' : (S.loggedIn ? '已连接学习通' : '已连接知到')}</span></div>
      <div class="hc-greet">${hello}，${esc(pu.name)}</div>
      <div class="hc-user">${avatarHtml(pu, 44)}<div><strong>${esc(pu.name)}</strong><small>湖南科技大学 · 已连接 ${cnt} 个学习平台</small></div></div>
      <div class="hc-stats">
        <div><b>${allCourses().length}</b><span>门在学课程</span></div>
        <div><b>${cnt}</b><span>个平台已连接</span></div>
      </div>
      <div class="hc-note">${icon('calendar', 'ic-sm')} ${esc(S.semester)}</div>
      <a class="hc-link" href="#/courses">查看我的全部课程 ${icon('arrow', 'ic-sm')}</a>
    </div>`;
  } else {
    side = `<div class="hero-card">
      <div class="hc-top"><span>${esc(dateStr)}</span><span class="live">学习通 · 知到 未登录</span></div>
      <div class="hc-greet">${hello}，同学</div>
      <p class="hc-hint">扫码登录学习通和知到，把这学期的在学课程、学习进度和章节目录一起收进来。</p>
      <button class="btn btn-gold btn-block" type="button" data-action="login">登录学习通 / 知到 ${icon('arrow', 'ic-sm')}</button>
      <div class="hc-note">${icon('lock', 'ic-sm')} 登录态仅保存在本机</div>
    </div>`;
  }
  return `<section class="hero">
    <div class="hero-bg"></div>
    <div class="hero-shade"></div>
    <div class="wrap hero-inner">
      <div class="hero-copy">
        <div class="hero-kicker"><span class="dot"></span> 湖南科技大学 · 学生一站式学习门户</div>
        <h1>一个页面，<br><em>装下湖科大的课堂。</em></h1>
        <p class="hero-sub">湖南科技大学校园资讯、教务入口、学习通 / 知到课程，以及图书馆 · 知网 · 北大资料 / 校历 · 真题，都在这里。</p>
        <div class="hero-actions">
          <a class="btn btn-gold" href="#/courses">进入我的课程 ${icon('arrow', 'ic-sm')}</a>
          <a class="btn btn-ghost" href="#/hnust">浏览湖科大官网 ${icon('pin', 'ic-sm')}</a>
        </div>
      </div>
      <div class="hero-side">${side}</div>
    </div>
  </section>`;
}

function sectionHead(eyebrow, title, sub, more) {
  let moreHtml = '';
  if (more) {
    const ext = more.external ? ' target="_blank" rel="noopener"' : '';
    moreHtml = `<a class="link-more" href="${esc(more.href)}"${ext}>${esc(more.text)} ${icon(more.external ? 'external' : 'arrow', 'ic-sm')}</a>`;
  }
  return `<div class="sec-head">
    <div>
      <div class="eyebrow">${esc(eyebrow)}</div>
      <h2>${esc(title)}</h2>
      ${sub ? `<p class="sec-sub">${esc(sub)}</p>` : ''}
    </div>
    ${moreHtml}
  </div>`;
}

function progressHtml(p) {
  if (!p) return '';
  const rate = clampPct(p.rate);
  const hasCounts = p.finish != null && p.count != null && Number(p.count) > 0;
  return `<div class="course-progress"><div class="bar"><i style="width:${rate}%"></i></div><b>${rate}%</b>${hasCounts ? `<span class="pts">${Number(p.finish) || 0}/${Number(p.count) || 0}</span>` : ''}</div>`;
}

function courseCardHtml(c) {
  const isZ = c.platform === 'zhs';
  const href = isZ
    ? `#/zhs/course/${encodeURIComponent(c.id)}`
    : `#/course/${encodeURIComponent(c.courseId)}/${encodeURIComponent(c.clazzId)}`;
  const initial = esc(((c.name || '课').trim() || '课').slice(0, 1));
  const src = coverSrc(c);
  const teacher = esc(c.teacher || '—');
  const school = esc(c.school || (isZ ? '知到 · 智慧树' : '学习通'));
  const badge = isZ ? '知到' : '学习通';
  return `<a class="course-card" href="${href}" aria-label="${esc(c.name)}">
    <div class="course-cover${isZ ? ' zhs' : ''}">
      <span class="cover-initial">${initial}</span>
      ${src ? `<img src="${esc(src)}" alt="" loading="lazy" onerror="this.remove()">` : ''}
      <span class="course-badge${isZ ? ' badge-zhs' : ''}">${badge}</span>
      <span class="cover-cta">${isZ ? '查看目录' : '查看章节'} ${icon('arrow', 'ic-sm')}</span>
    </div>
    <div class="course-body">
      <h3 class="course-title" title="${esc(c.name)}">${esc(c.name)}</h3>
      <div class="course-meta">${icon('user', 'ic-sm')}<span>${teacher}</span><span class="sep">·</span><span>${school}</span></div>
      <div class="course-foot">${progressHtml(c.progress) || `<div class="course-foot-note">${icon('book', 'ic-sm')} 查看${isZ ? '知到' : ''}课程${isZ ? '目录' : '章节'}</div>`}</div>
    </div>
  </a>`;
}

function courseGridHtml(list) {
  if (!list.length) {
    return `<div class="filter-empty">这里还没有课程。登录学习通 / 知到后，你的在学课程会出现在这里。</div>`;
  }
  return `<div class="course-grid">${list.map(courseCardHtml).join('')}</div>`;
}

function loginPanelHtml(platform) {
  const isZ = platform === 'zhs';
  const panelId = isZ ? 'zhsLoginPanel' : 'loginPanel';
  const qrId = isZ ? 'zhsQrArea' : 'qrArea';
  const qrHtml = isZ ? zhsQrInnerHtml() : qrInnerHtml();
  if (isZ) {
    return `<div class="login-panel login-panel-zhs" id="${panelId}">
      <div class="login-copy">
        <span class="login-tag">${icon('qr', 'ic-sm')} 知到 · 智慧树 扫码登录</span>
        <h3>扫一下，把知到课程也收进来。</h3>
        <p>用手机知到 App 扫码确认后，自动同步你的知到在学课程、学习进度与章节目录。</p>
        <ol class="login-steps">
          <li><b>1</b> 打开手机知到 App，点右上角「扫一扫」</li>
          <li><b>2</b> 扫描右侧二维码，在手机上确认登录</li>
          <li><b>3</b> 登录成功后，知到课程会和你的学习通课程放在一起</li>
        </ol>
        <p class="login-privacy">${icon('lock', 'ic-sm')} 登录状态只保存在这台电脑本地，不上传、不共享。</p>
      </div>
      <div class="login-qr"><div class="qr-area" id="${qrId}">${qrHtml}</div></div>
    </div>`;
  }
  return `<div class="login-panel" id="${panelId}">
    <div class="login-copy">
      <span class="login-tag">${icon('qr', 'ic-sm')} 学习通 · 扫码登录</span>
      <h3>扫一下，把学习通课程搬进来。</h3>
      <p>用手机学习通 App 扫码确认后，自动同步你的在学课程、任务点进度与章节目录。</p>
      <ol class="login-steps">
        <li><b>1</b> 打开手机学习通，点右上角「扫一扫」</li>
        <li><b>2</b> 扫描右侧二维码，在手机上点「确认登录」</li>
        <li><b>3</b> 登录成功后，你的课程会自动出现在这里</li>
      </ol>
      <p class="login-privacy">${icon('lock', 'ic-sm')} 登录状态只保存在这台电脑本地，不上传、不共享。</p>
    </div>
    <div class="login-qr"><div class="qr-area" id="${qrId}">${qrHtml}</div></div>
  </div>`;
}

function newsItemHtml(it) {
  return `<li><span class="news-date">${esc(it.date || '·')}</span><a class="news-link" href="${esc(safeUrl(it.url))}" target="_blank" rel="noopener">${esc(it.title)}</a></li>`;
}

function portalGridHtml(links) {
  if (!links || !links.length) return '<div class="empty-note">暂无入口。</div>';
  return `<div class="portal-grid">${links.map((l) => `<a class="portal-tile" href="${esc(safeUrl(l.url))}" target="_blank" rel="noopener">
      <div class="pt-top"><span class="pt-tag">${esc(l.tag || '入口')}</span>${icon('external', 'pt-arrow')}</div>
      <strong>${esc(l.title)}</strong>
      <small>${esc(l.desc || '')}</small>
    </a>`).join('')}</div>`;
}

function mottoBandHtml() {
  const h = S.hnust || {};
  const intro = h.intro || DEFAULT_INTRO;
  return `<div class="motto-band">
    <div class="motto-copy">
      <div class="eyebrow light">湖南科技大学 · HNUST</div>
      <h2>唯实惟新，至诚致志。</h2>
      <p>${esc(intro)}</p>
      <a class="btn btn-ghost" href="#/hnust">走进湖科大 ${icon('arrow', 'ic-sm')}</a>
    </div>
    <div class="motto-facts">
      <div><b>1949</b><span>建校 · 湘北建设学院</span></div>
      <div><b>21</b><span>个教学院</span></div>
      <div><b>7</b><span>个学科 ESI 全球前 1%</span></div>
      <div><b>3003.88</b><span>亩 · 校园占地</span></div>
    </div>
  </div>`;
}

function hnustHomeHtml() {
  const h = S.hnust;
  let body;
  if (!h) {
    body = S.hnustLoading ? `<div class="panel"><div class="loading-inline"><span class="spinner"></span> 正在加载湖南科技大学官网资讯…</div></div>` : '<p class="dash-warning">暂时无法读取校园资讯，请稍后重试。</p>';
  } else {
    const news = h.news || [];
    const notices = h.notices || [];
    body = `<div class="hnust-grid">
      <div class="panel">
        <div class="panel-head"><div class="panel-title">${icon('spark')} 科大要闻</div><a class="tiny-link" href="https://news.hnust.edu.cn/" target="_blank" rel="noopener">新闻网 ${icon('external', 'ic-sm')}</a></div>
        ${news.length ? `<ul class="news-list">${news.map(newsItemHtml).join('')}</ul>` : '<div class="news-empty">暂时没有读到要闻，稍后再试。</div>'}
      </div>
      <div class="panel">
        <div class="panel-head"><div class="panel-title">${icon('message')} 通知公告</div><a class="tiny-link" href="${esc((h.sources && h.sources.www) || 'https://www.hnust.edu.cn/')}" target="_blank" rel="noopener">官网 ${icon('external', 'ic-sm')}</a></div>
        ${notices.length ? `<ul class="news-list notices">${notices.map(newsItemHtml).join('')}</ul>` : '<div class="news-empty">暂时还没有通知。</div>'}
      </div>
    </div>
    <div class="portal-block">
      <div class="portal-head"><h3>湖南科技大学 · 常用入口</h3><a class="link-more" href="#/hnust">全部入口 ${icon('arrow', 'ic-sm')}</a></div>
      ${portalGridHtml((h.links || []).slice(0, 8))}
    </div>`;
  }
  return `<section class="section wrap" id="hnustHome">
    ${sectionHead('湖南科技大学 · HNUST', '湖科大 · 校园资讯', '学校官网与本科生院的最新动态，点击标题可跳到官方原文。', { href: '#/hnust', text: '更多湖科大资讯' })}
    ${campusFreshnessHtml(h)}
    ${body}
    ${mottoBandHtml()}
  </section>`;
}

function quickAccessHtml() {
  const items = QUICK_LINKS.map((l) => `<a class="qa-item${l.hot ? ' hot' : ''}" href="${esc(safeUrl(l.url))}" target="_blank" rel="noopener">
    <span class="qa-ic">${esc(l.ch)}</span>
    <span class="qa-txt"><strong>${esc(l.label)}</strong><small>${esc(l.sub)}</small></span>
  </a>`).join('');
  return `<section class="quick-access wrap" id="quickAccess">
    <div class="qa-panel">
      <div class="qa-head">
        <div class="qa-title-wrap">
          <span class="qa-eyebrow">QUICK ACCESS</span>
          <h2 class="qa-title">快捷跳转</h2>
          <span class="qa-sub">请假、占教室、成绩、课表、考试、评教…… 点一下直达官方系统</span>
        </div>
        <a class="link-more" href="#/hnust">全部校内服务 ${icon('arrow', 'ic-sm')}</a>
      </div>
      <div class="qa-grid">${items}</div>
    </div>
  </section>`;
}

function homeHtml() {
  const all = allCourses();
  const any = anyLoggedIn();
  const sub = any
    ? `已同步 ${all.length} 门在学课程${connectedPlatforms() >= 2 ? '（学习通 + 知到）' : ''} · ${S.semester}`
    : '扫码登录学习通 / 知到，同步你的在学课程、任务点进度与章节目录。';
  const blocks = [];
  if (S.zhs.lastError) blocks.push(zhsErrorHtml());
  if (any) blocks.push(courseGridHtml(all));
  if (!S.loggedIn) blocks.push(loginPanelHtml('cx'));
  if (!S.zhs.loggedIn) blocks.push(loginPanelHtml('zhs'));
  const dashboardFirst = any || S.ykt.loggedIn;
  return `${dashboardFirst ? dashboardHtml() : heroHtml()}
  ${dashboardFirst && !S.demo ? '<section class="wrap personal-wrap">' + personalHtml() + '</section>' : ''}
  ${quickAccessHtml()}
  ${examStripHtml()}
  ${!dashboardFirst && !S.demo ? '<section class="wrap personal-wrap">' + personalHtml() + '</section>' : ''}
  <section class="section wrap" id="coursesSec">
    ${sectionHead('学习通 × 知到 · MY COURSES', '我的课程', sub, { href: '#/courses', text: '全部课程' })}
    <div class="course-stack">${blocks.join('')}</div>
  </section>
  ${dashboardFirst ? heroHtml() : ''}
  ${hnustHomeHtml()}`;
}

/* ------------------------------------------------------------------ */
/* 我的课程页（学习通 + 知到）                                         */
/* ------------------------------------------------------------------ */

function courseAreasHtml() {
  const kw = String(S.courseSearch || '').trim().toLowerCase();
  const f = S.filter || 'all';
  const pool = allCourses().filter((c) => f === 'all' || c.platform === f);
  const list = pool.filter((c) => {
    if (!kw) return true;
    return [c.name, c.teacher, c.school, c.lessonName].some((x) => String(x || '').toLowerCase().includes(kw));
  });
  const showCx = f === 'all' || f === 'cx';
  const showZhs = f === 'all' || f === 'zhs';
  const hasLoggedPlatform = (showCx && S.loggedIn) || (showZhs && S.zhs.loggedIn);
  const parts = [];
  if (S.zhs.lastError) parts.push(zhsErrorHtml());
  if (list.length) {
    const note = kw ? `「${S.courseSearch.trim()}」筛选出 ${list.length} 门课程` : `共 ${list.length} 门课程`;
    parts.push(`<div class="result-note">${esc(note)}</div>${courseGridHtml(list)}`);
  } else if (hasLoggedPlatform) {
    parts.push(kw
      ? '<div class="filter-empty">没有找到匹配的课程，换个关键词试试。</div>'
      : '<div class="filter-empty">这里还没有课程。登录对应平台后，在 App 里加入的课会出现在这里。</div>');
  }
  if (showCx && !S.loggedIn) parts.push(loginPanelHtml('cx'));
  if (showZhs && !S.zhs.loggedIn) parts.push(loginPanelHtml('zhs'));
  return parts.join('');
}

function renderCourseArea() {
  const area = document.getElementById('courseListArea');
  if (area) area.innerHTML = courseAreasHtml();
}

function coursesHtml() {
  const all = allCourses();
  const any = anyLoggedIn();
  const zhsCount = (S.zhs.courses || []).length;
  const sub = any
    ? `${esc(S.semester)} · 已连接 ${connectedPlatforms()} 个平台，共 ${all.length} 门在学课程。`
    : '用学习通 / 知到扫码登录后，同步两个平台的在学课程与章节目录。';
  const tabDefs = [['all', '全部', all.length], ['cx', '学习通', S.loggedIn ? S.courses.length : 0], ['zhs', '知到', S.zhs.loggedIn ? zhsCount : 0]];
  const tabs = any ? `<div class="plat-tabs" role="tablist">${tabDefs.map(([k, label, n]) => `<button class="plat-tab${S.filter === k ? ' active' : ''}" type="button" data-action="course-filter" data-filter="${k}">${label}<span>${n}</span></button>`).join('')}</div>` : '';
  return `<section class="sub-header">
    <div class="wrap">
      ${crumbsHtml([['首页', '#/'], ['我的课程']])}
      <div class="sub-head-row">
        <div>
          <div class="eyebrow">MY COURSES · 学习通 × 知到</div>
          <h1>我的课程</h1>
          <p class="sec-sub">${sub}</p>
        </div>
        ${any ? `<div class="search-box">${icon('search', 'ic-sm')}<input id="courseSearch" type="search" value="${esc(S.courseSearch || '')}" placeholder="搜索课程或老师…" autocomplete="off"></div>` : ''}
      </div>
      ${tabs}
    </div>
  </section>
  <section class="section wrap" style="padding-top:26px">
    <div id="courseListArea">${courseAreasHtml()}</div>
  </section>`;
}

/* ------------------------------------------------------------------ */
/* 课程详情                                                            */
/* ------------------------------------------------------------------ */

function chapterRowHtml(ch, i, openUrl) {
  const lvl = Math.max(0, Math.min(3, Number(ch.level) || 0));
  let cls = ' top';
  if (lvl > 0) cls = ' sub' + (lvl > 1 ? ' lv' + Math.min(lvl, 3) : '');
  const href = safeUrl(ch.url || openUrl, openUrl);
  let side = `<span class="chapter-side">${icon('chevron', 'ic-sm')}</span>`;
  if (ch.done) side = `<span class="chapter-side done">${icon('check', 'ic-sm')} 已完成</span>`;
  else if (ch.locked) side = `<span class="chapter-side locked">${icon('lock', 'ic-sm')} 未解锁</span>`;
  else if (Number(ch.pending) > 0) side = `<span class="chapter-side pending">${Number(ch.pending)} 个待完成</span>`;
  return `<a class="chapter-row${cls}" href="${esc(href)}" target="_blank" rel="noopener">
    <span class="chapter-idx">${pad2(i + 1)}</span>
    <span class="chapter-title">${esc(ch.title || '未命名章节')}</span>
    ${side}
  </a>`;
}

function detailChaptersHtml(d, openUrlFallback) {
  if (d.loading) {
    let rows = '';
    for (let i = 0; i < 6; i++) {
      rows += `<div class="sk-row"><span class="sk sk-sq"></span><span class="sk sk-line" style="max-width:${[78, 64, 82, 56, 70, 62][i]}%"></span><span class="sk sk-line short"></span></div>`;
    }
    return `<div class="chapter-skeleton">${rows}</div>`;
  }
  if (d.error) {
    const promiseUrl = safeUrl(d.openUrl || openUrlFallback || '', 'https://i.chaoxing.com/base');
    let action;
    let small;
    if (d.needLogin) {
      action = `<button class="btn btn-dark btn-sm" type="button" data-action="relogin">${icon('refresh', 'ic-sm')} 重新扫码登录</button>`;
      small = '<small>登录态已过期，重新扫码后会回到这门课。</small>';
    } else if (d.needPromise) {
      action = `<a class="btn btn-dark btn-sm" href="${esc(promiseUrl)}" target="_blank" rel="noopener">去学习通签承诺书 ${icon('external', 'ic-sm')}</a><button class="btn btn-outline btn-sm" type="button" data-action="retry-detail">${icon('refresh', 'ic-sm')} 我签好了，重试</button>`;
      small = '<small>签完「在线学习诚信承诺书」并点「开始学习」后，再回来点「我签好了，重试」。</small>';
    } else {
      action = `<button class="btn btn-outline btn-sm" type="button" data-action="retry-detail">${icon('refresh', 'ic-sm')} 重试</button>`;
      small = '<small>若多次重试仍失败，也可能是学习通学生端页面改版了。</small>';
    }
    return `<div class="error-box">${icon('book', 'ic-lg')}<p>${esc(d.error)}</p><div class="error-actions">${action}</div>${small}</div>`;
  }
  const data = d.data;
  if (!data || !data.chapters || !data.chapters.length) {
    return `<div class="chapter-empty">这门课暂时没有解析到章节，可能老师还没有发布内容。可以直接去学习通课程页看看。</div>`;
  }
  const openUrl = data.openUrl || '';
  let leafIdx = 0;
  const rows = data.chapters.map((ch) => {
    if (ch.group) {
      return `<div class="chapter-group"><span class="cg-title">${esc(ch.title)}</span><span class="cg-line"></span></div>`;
    }
    const row = chapterRowHtml(ch, leafIdx, openUrl);
    leafIdx += 1;
    return row;
  }).join('');
  return `<div class="chapter-list">${rows}</div>
    <div class="chapter-note">目录来自学习通学生端。点击任意章节会在新标签页打开学习通官方页面，视频进度、任务点与测验仍以学习通为准。</div>`;
}

/* -------------------- 课程扩展：资料 / 作业 / 考试 / 通知 -------------------- */

const EXTRA_TTL = 120000;
const COURSE_TABS = [['chapters', '章节'], ['materials', '资料'], ['works', '作业'], ['exams', '考试'], ['notices', '通知']];

function extraState(courseId, clazzId) {
  const k = String(courseId) + '_' + String(clazzId);
  if (!S.extras[k]) {
    S.extras[k] = {
      tab: 'chapters',
      materials: { loading: false, requested: false, data: null, error: '', needLogin: false, stack: [] },
      works: { loading: false, requested: false, data: null, error: '', needLogin: false },
      exams: { loading: false, requested: false, data: null, error: '', needLogin: false },
      notices: { loading: false, requested: false, data: null, error: '', needLogin: false },
    };
  }
  return S.extras[k];
}

function extraChipInner(d, ex) {
  if (ex.tab === 'chapters') {
    if (d.loading) return '<span class="spinner" style="width:12px;height:12px;border-width:2px"></span> 读取中';
    const leafCount = d.data && d.data.chapters ? d.data.chapters.filter((x) => !x.group).length : 0;
    return d.data && d.data.ok ? `共 ${leafCount} 个章节` : '';
  }
  const st = ex[ex.tab];
  if (!st) return '';
  if (st.loading) return '<span class="spinner" style="width:12px;height:12px;border-width:2px"></span> 读取中';
  if (!st.data) return '';
  if (ex.tab === 'materials') return `共 ${(st.data.items || []).length} 项`;
  if (ex.tab === 'works') return `已完成 ${Number(st.data.done) || 0} / 共 ${Number(st.data.total) || (st.data.items || []).length}`;
  if (ex.tab === 'exams') return `共 ${(st.data.items || []).length} 场`;
  if (ex.tab === 'notices') return `本课程 ${(st.data.items || []).length} 条`;
  return '';
}

function detailTabsHtml(basic, ex) {
  return `<div class="detail-tabs" role="tablist">${COURSE_TABS.map(([k, label]) => `<button class="detail-tab${ex.tab === k ? ' active' : ''}" type="button" role="tab" data-action="detail-tab" data-tab="${k}" data-cid="${esc(basic.courseId)}" data-clz="${esc(basic.clazzId)}">${label}</button>`).join('')}</div>`;
}

function extraSkeletonHtml() {
  let s = '<div class="extra-skeleton">';
  for (let i = 0; i < 5; i++) {
    s += `<div class="sk-row"><span class="sk sk-sq"></span><span class="sk sk-line" style="max-width:${[64, 76, 58, 70, 62][i]}%"></span><span class="sk sk-line short"></span></div>`;
  }
  return s + '</div>';
}

function extraErrorHtml(st, tab, basic) {
  let act = `<button class="btn btn-outline btn-sm" type="button" data-action="detail-tab-retry" data-tab="${tab}" data-cid="${esc(basic.courseId)}" data-clz="${esc(basic.clazzId)}">${icon('refresh', 'ic-sm')} 重试</button>`;
  if (st.needLogin) act = `<button class="btn btn-dark btn-sm" type="button" data-action="relogin">${icon('refresh', 'ic-sm')} 重新扫码登录</button>`;
  return `<div class="error-box extra-error">${icon('book', 'ic-lg')}<p>${esc(st.error || '读取失败')}</p><div class="error-actions">${act}</div>${st.needPromise ? '<small>这门课需要先在官方页面签《在线学习诚信承诺书》。</small>' : ''}</div>`;
}

function extraIcon(kind) {
  const map = { folder: ['夹', 'folder'], file: ['文', 'file'], link: ['链', 'link'], book: ['书', 'book'], video: ['视', 'video'], todo: ['!', 'todo'], done: ['✓', 'done'], notice: ['通', 'notice'] };
  const m = map[kind] || ['文', 'file'];
  return `<span class="extra-ic ${m[1]}">${m[0]}</span>`;
}

function extraTabHtml(tab, ex, basic, openUrl) {
  const st = ex[tab];
  if (!st) return '';
  if (st.loading || !st.requested) return extraSkeletonHtml();
  if (st.error) return extraErrorHtml(st, tab, basic);
  const data = st.data || {};
  const cid = esc(basic.courseId);
  const clz = esc(basic.clazzId);
  const items = data.items || [];
  if (tab === 'materials') {
    const stack = st.stack || [];
    const crumb = ['资料根目录', ...stack.map((s) => s.title)].map((x, i) => i === stack.length ? `<b>${esc(x)}</b>` : esc(x)).join(' / ');
    const rows = items.map((it) => {
      const meta = [it.size, it.creator, it.time].filter((x) => x && x !== '-').map(esc).join(' · ');
      let ops = '';
      if (it.isFolder) {
        ops = `<button class="mini-btn" type="button" data-action="material-folder" data-cid="${cid}" data-clz="${clz}" data-id="${esc(it.id)}" data-title="${esc(it.title)}">打开 ${icon('chevron', 'ic-sm')}</button>`;
      } else if (it.kind === 'link' && it.externalUrl) {
        ops = `<a class="mini-btn" href="${esc(safeUrl(it.externalUrl))}" target="_blank" rel="noopener">打开链接 ${icon('external', 'ic-sm')}</a>`;
      } else if (it.kind === 'book' && it.openUrl) {
        ops = `<a class="mini-btn" href="${esc(safeUrl(it.openUrl))}" target="_blank" rel="noopener">打开 ${icon('external', 'ic-sm')}</a>`;
      } else if (it.downloadUrl) {
        ops = `<a class="mini-btn" href="${esc(safeUrl(it.downloadUrl))}" target="_blank" rel="noopener">下载 ${icon('external', 'ic-sm')}</a>`;
      } else if (it.kind === 'video') {
        ops = '<span class="mini-muted">去章节看</span>';
      }
      return `<div class="extra-row">${extraIcon(it.kind)}<div class="extra-main"><div class="extra-title">${esc(it.title)}</div><div class="extra-meta">${meta || '&nbsp;'}</div></div><div class="extra-ops">${ops}</div></div>`;
    }).join('');
    return `<div class="extra-toolbar"><div class="extra-crumb">${icon('doc', 'ic-sm')} ${crumb}</div>${stack.length ? `<button class="btn btn-outline btn-xs" type="button" data-action="material-back" data-cid="${cid}" data-clz="${clz}">${icon('arrow-left', 'ic-sm')} 返回上一级</button>` : ''}</div>
      <div class="extra-list">${rows || `<div class="extra-empty">${stack.length ? '这个文件夹是空的。' : '这门课暂时没有课程资料。'}</div>`}</div>
      <div class="extra-note">资料列表来自学习通学生端；文件夹可点开，文件点「下载」走学习通官方下载。本页只读。</div>`;
  }
  if (tab === 'works') {
    const total = Number(data.total) || items.length;
    const done = Number(data.done) || 0;
    const pending = Math.max(0, total - done);
    const rows = items.map((it) => {
      const isDone = it.statusCode === 'done';
      const meta = isDone ? '已完成' : (it.countdown ? `剩余 ${esc(it.countdown)}` : (it.status || '未交'));
      return `<a class="extra-row extra-row-link" href="${esc(safeUrl(it.url, openUrl))}" target="_blank" rel="noopener">
        ${extraIcon(isDone ? 'done' : 'todo')}
        <div class="extra-main"><div class="extra-title">${esc(it.title)}</div><div class="extra-meta">${meta}</div></div>
        <div class="extra-ops"><span class="mini-status ${isDone ? 'ok' : 'warn'}">${esc(it.status || (isDone ? '已完成' : '未交'))}</span>${icon('chevron', 'ic-sm')}</div>
      </a>`;
    }).join('');
    return `<div class="extra-summary"><span>共 <b>${total}</b> 条</span><span class="mini-status ok">已完成 ${done}</span><span class="mini-status warn">未交 ${pending}</span></div>
      <div class="extra-list">${rows || '<div class="extra-empty">这门课暂时没有作业。</div>'}</div>
      <div class="extra-note">列表来自学习通；点条目打开官方作业页（查看作答时间 / 成绩 / 提交）。本页只读，不提交作业。</div>`;
  }
  if (tab === 'exams') {
    const rows = items.map((it) => {
      const meta = [it.status, it.endTime ? `结束 ${it.endTime}` : '', it.durationMin ? `时长 ${it.durationMin} 分钟` : '', it.countdown ? `剩余 ${it.countdown}` : ''].filter(Boolean).map(esc).join(' · ');
      let ops = `<a class="mini-btn" href="${esc(safeUrl(it.url, openUrl))}" target="_blank" rel="noopener">考试列表 ${icon('external', 'ic-sm')}</a>`;
      if (it.answerUrl) ops = `<a class="mini-btn" href="${esc(safeUrl(it.answerUrl, openUrl))}" target="_blank" rel="noopener">看答卷 ${icon('external', 'ic-sm')}</a>` + ops;
      return `<div class="extra-row">${extraIcon(it.statusCode === 'done' ? 'done' : 'file')}<div class="extra-main"><div class="extra-title">${esc(it.title)}</div><div class="extra-meta">${meta || '&nbsp;'}</div>${it.tip ? `<div class="extra-sub">${esc(it.tip)}</div>` : ''}</div><div class="extra-ops">${ops}</div></div>`;
    }).join('');
    return `<div class="extra-list">${rows || '<div class="extra-empty">这门课暂时没有考试。</div>'}</div>
      <div class="extra-note">考试列表来自学习通；进入考试请点官方链接并自行确认，本页不会自动开始考试。考试仍在官方页面进行。</div>`;
  }
  if (tab === 'notices') {
    const cn = data.courseNotice || {};
    let cnHtml = '';
    if (cn.ok) {
      if ((cn.items || []).length) {
        cnHtml = `<div class="extra-rule"><div class="extra-rule-head">${icon('flag', 'ic-sm')} 课程须知</div><div class="extra-rule-list">${cn.items.map((x) => `<div><span>${esc(x.label || '')}</span><p>${esc(x.text || '')}</p></div>`).join('')}</div></div>`;
      } else if (cn.text) {
        cnHtml = `<div class="extra-rule"><div class="extra-rule-head">${icon('flag', 'ic-sm')} 课程须知</div><p class="extra-rule-text">${esc(cn.text)}</p></div>`;
      }
    }
    const center = data.noticeCenterUrl || 'https://notice.chaoxing.com/pc/notice/myNotice';
    const rows = items.map((it) => `<a class="extra-row extra-row-link" href="${esc(safeUrl(it.url, center))}" target="_blank" rel="noopener">
      ${extraIcon('notice')}
      <div class="extra-main"><div class="extra-title">${it.isRead === false ? '<span class="unread-dot"></span>' : ''}${esc(it.title)}</div><div class="extra-meta">${esc(it.sendTime || '')}${it.sender ? ' · ' + esc(it.sender) : ''}</div>${it.summary ? `<div class="extra-sub">${esc(it.summary)}</div>` : ''}</div>
      <div class="extra-ops">${icon('chevron', 'ic-sm')}</div>
    </a>`).join('');
    return `${cnHtml}
      <div class="extra-list">${rows || `<div class="extra-empty">最近通知中心里没有这门课的消息。<a href="${esc(center)}" target="_blank" rel="noopener">打开通知中心 ↗</a></div>`}</div>
      <div class="extra-note">通知来自学习通通知中心（最近 ${Number(data.globalCount) || 0} 条里筛选出本课程的 ${items.length} 条）+ 课程须知。<a href="${esc(center)}" target="_blank" rel="noopener">打开通知中心 ↗</a></div>`;
  }
  return '';
}

function detailTabBodyHtml(basic, d, ex, openUrl) {
  if (ex.tab === 'chapters') return detailChaptersHtml(d, openUrl);
  return extraTabHtml(ex.tab, ex, basic, openUrl);
}

async function loadExtra(courseId, clazzId, tab, force = false) {
  const ex = extraState(courseId, clazzId);
  const st = ex[tab];
  if (!st || st.loading) return;
  if (S.demo) { st.requested = true; st.error = '演示模式不含此页签的真实数据。'; renderDetailTabArea(courseId, clazzId); return; }
  st.loading = true;
  st.requested = true;
  st.error = '';
  st.needLogin = false;
  st.needPromise = false;
  renderDetailTabArea(courseId, clazzId);
  const cid = encodeURIComponent(courseId);
  const clz = encodeURIComponent(clazzId);
  let url = `/api/course/${cid}/${clz}/${tab}`;
  if (tab === 'materials') {
    const stack = st.stack || [];
    const top = stack.length ? stack[stack.length - 1] : null;
    if (top) url += '?folder=' + encodeURIComponent(top.id);
  } else if (tab === 'works' && force) {
    url += '?force=true';
  }
  try {
    const r = await api(url);
    if (S.extras[String(courseId) + "_" + String(clazzId)] !== ex) return;
    st.data = r || null;
    if (r && r.ok) st.updatedAt = Date.now();
    if (!r || !r.ok) {
      st.error = (r && r.error) || '读取失败';
      st.needLogin = !!(r && r.needLogin);
      st.needPromise = !!(r && r.needPromise);
    }
  } catch (e) {
    st.error = '网络错误：' + ((e && e.message) || e);
    st.needLogin = !!(e && e.data && e.data.needLogin);
  }
  st.loading = false;
  if (S.extras[String(courseId) + "_" + String(clazzId)] !== ex) return;
  if (S.route.name === 'course' && String(S.route.courseId) === String(courseId) && String(S.route.clazzId) === String(clazzId)) {
    renderDetailTabArea(courseId, clazzId);
  }
}

function renderDetailTabArea(courseId, clazzId) {
  const basic = S.courses.find((c) => String(c.courseId) === String(courseId) && String(c.clazzId) === String(clazzId));
  const key = String(courseId) + '_' + String(clazzId);
  const d = S.detail[key];
  if (!basic || !d) return;
  const ex = extraState(courseId, clazzId);
  const data = d.data || null;
  const c = data && data.course ? Object.assign({}, basic, data.course) : basic;
  const openUrl = safeUrl((data && data.openUrl) || c.href || '', 'https://i.chaoxing.com/base');
  const body = document.getElementById('detailTabBody');
  if (body) body.innerHTML = detailTabBodyHtml(basic, d, ex, openUrl);
  document.querySelectorAll('.detail-tab').forEach((b) => b.classList.toggle('active', b.getAttribute('data-tab') === ex.tab));
  const updated = document.getElementById("extraUpdated");
  const selected = ex.tab === "chapters" ? d : ex[ex.tab];
  if (updated) updated.textContent = selected.loading ? "读取中…" : selected.error ? "读取失败，请重试" : selected.updatedAt ? "更新于 " + new Date(selected.updatedAt).toLocaleTimeString("zh-CN") : "";
  const refresh = document.querySelector('[data-action="detail-refresh"]');
  if (refresh) refresh.disabled = !!selected.loading || !!S.demo;
  const chip = document.getElementById('detailChip');
  if (chip) {
    const inner = extraChipInner(d, ex);
    chip.innerHTML = inner;
    chip.style.display = inner ? '' : 'none';
  }
}

function courseDetailHtml(basic, d) {
  const data = d.data || null;
  const c = data && data.course ? Object.assign({}, basic, data.course) : basic;
  const openUrl = safeUrl((data && data.openUrl) || c.href || '', 'https://i.chaoxing.com/base');
  const p = c.progress;
  const src = coverSrc(c);
  const initial = esc(((c.name || '课').trim() || '课').slice(0, 1));
  const rate = p ? clampPct(p.rate) : 0;
  const ex = extraState(basic.courseId, basic.clazzId);
  const chipInner = extraChipInner(d, ex);
  return `<div class="wrap detail-wrap">
    ${crumbsHtml([['首页', '#/'], ['我的课程', '#/courses'], [c.name]])}
    <div class="detail-hero" style="margin-top:14px">
      <div class="detail-cover">
        <span class="cover-initial">${initial}</span>
        ${src ? `<img src="${esc(src)}" alt="" onerror="this.remove()">` : ''}
      </div>
      <div class="detail-info">
        <div class="detail-badges">
          <span class="pill pill-green">学习通 · 在学课程</span>
          ${p ? `<span class="pill pill-gold">任务点 ${Number(p.finish) || 0}/${Number(p.count) || 0}</span>` : ''}
        </div>
        <h1>${esc(c.name)}</h1>
        <div class="detail-meta">
          <span>${icon('user', 'ic-sm')}${esc(c.teacher || '—')}</span>
          <span>${icon('cap', 'ic-sm')}${esc(c.school || '学习通')}</span>
          ${c.date ? `<span>${icon('calendar', 'ic-sm')}${esc(formatDateRange(c.date))}</span>` : ''}
        </div>
        <div class="detail-actions">
          <a class="btn btn-dark" href="${esc(openUrl)}" target="_blank" rel="noopener">在学习通打开 ${icon('external', 'ic-sm')}</a>
          <a class="btn btn-outline" href="#/courses">${icon('arrow-left', 'ic-sm')} 返回课程列表</a>
        </div>
        ${p ? `<div class="detail-progress"><div class="dp-top"><span>学习通任务点进度</span><b>${rate}% · ${Number(p.finish) || 0}/${Number(p.count) || 0}</b></div><div class="bar"><i style="width:${rate}%"></i></div></div>` : ''}
      </div>
    </div>
    <div class="detail-grid">
      <div class="panel chapter-panel">
        <div class="chapter-head">
          <div class="panel-title">${icon('book')} 课程内容</div>
          <span class="chapter-count" id="detailChip"${chipInner ? '' : ' style="display:none"'}>${chipInner}</span>
        </div>
        ${detailTabsHtml(basic, ex)}
        <div class="extra-refresh"><span id="extraUpdated"></span><button class="btn btn-outline btn-xs" type="button" data-action="detail-refresh">${icon('refresh','ic-sm')} 刷新当前页签</button></div>
        <div class="detail-tab-body" id="detailTabBody">${detailTabBodyHtml(basic, d, ex, openUrl)}</div>
      </div>
      <aside>
        <div class="side-card panel">
          <h3>${icon('cap')} 课程信息</h3>
          <div class="info-list">
            <div><span class="k">授课教师</span><span class="v">${esc(c.teacher || '—')}</span></div>
            <div><span class="k">开课学校</span><span class="v">${esc(c.school || '学习通')}</span></div>
            <div><span class="k">开课时间</span><span class="v">${esc(formatDateRange(c.date) || '以学习通为准')}</span></div>
            <div><span class="k">任务点进度</span><span class="v">${p ? `${Number(p.finish) || 0} / ${Number(p.count) || 0}（${rate}%）` : '暂无'}</span></div>
          </div>
        </div>
        <div class="side-card panel">
          <h3>${icon('external')} 学习通原页面</h3>
          <a class="side-link" href="${esc(safeUrl(c.href || openUrl, openUrl))}" target="_blank" rel="noopener"><span>打开课程主页</span>${icon('external', 'ic-sm')}</a>
          <a class="side-link" href="https://i.chaoxing.com/base" target="_blank" rel="noopener"><span>学习通个人空间</span>${icon('external', 'ic-sm')}</a>
        </div>
        <div class="side-card panel">
          <h3>${icon('book')} 小提示</h3>
          <p class="side-tip">章节、资料、作业、考试、通知都在左侧页签里；<strong>视频、课件下载、作业提交、考试</strong>请点对应链接进入学习通官方页面，以官方为准。</p>
        </div>
      </aside>
    </div>
  </div>`;
}

async function renderCoursePage(courseId, clazzId, force = false) {
  const view = document.getElementById('view');
  if (!S.loggedIn) {
    view.innerHTML = `<section class="sub-header"><div class="wrap">
        ${crumbsHtml([['首页', '#/'], ['我的课程', '#/courses'], ['课程详情']])}
        <div class="sub-head-row"><div><div class="eyebrow">学习通 · CHAOXING</div><h1>课程详情</h1><p class="sec-sub">登录学习通后即可查看这门课程的章节目录。</p></div></div>
      </div></section>
      <section class="section wrap">${loginPanelHtml()}</section>`;
    afterRender();
    return;
  }
  const basic = S.courses.find((c) => String(c.courseId) === String(courseId) && String(c.clazzId) === String(clazzId));
  if (!basic) {
    view.innerHTML = `<div class="wrap detail-wrap">
      ${crumbsHtml([['首页', '#/'], ['我的课程', '#/courses'], ['课程详情']])}
      <div class="panel error-box" style="margin-top:16px">${icon('book', 'ic-lg')}<p>没有找到这门课程，可能已经退课或课程列表更新了。</p><a class="btn btn-dark btn-sm" href="#/courses">返回课程列表</a></div>
    </div>`;
    return;
  }
  const key = String(courseId) + '_' + String(clazzId);
  if (S.demo) {
    const dd = (S.demo.details || {})[key] || null;
    const dv = { loading: false, data: dd, error: dd ? '' : '演示模式只收录了一门课的章节样例；扫码登录后可查看真实目录。', needLogin: false, requested: true };
    S.detail[key] = dv;
    view.innerHTML = courseDetailHtml(basic, dv);
    renderDetailTabArea(courseId, clazzId);
    return;
  }
  let d = S.detail[key];
  if (force || (d && !d.loading && d.updatedAt && Date.now() - d.updatedAt >= 300000)) d = null;
  if (!d) {
    d = S.detail[key] = { loading: true, data: null, error: '', needLogin: false, requested: false };
  }
  view.innerHTML = courseDetailHtml(basic, d);
  renderDetailTabArea(courseId, clazzId);
  if (d.loading && !d.requested) {
    d.requested = true;
    try {
      const r = await api(`/api/course/${encodeURIComponent(courseId)}/${encodeURIComponent(clazzId)}${force ? "?force=true" : ""}`);
      if (S.detail[key] !== d) return;
      if (r && r.ok) {
        d.data = r;
        d.updatedAt = Date.now();
        d.loading = false;
        d.error = '';
      } else {
        d.loading = false;
        d.error = (r && r.error) || '读取章节失败';
        d.needLogin = !!(r && r.needLogin);
        d.needPromise = !!(r && r.needPromise);
        d.openUrl = (r && r.openUrl) || '';
      }
    } catch (e) {
      d.loading = false;
      d.error = '网络错误：' + ((e && e.message) || e);
    }
    if (S.detail[key] === d && S.route.name === 'course' && String(S.route.courseId) === String(courseId) && String(S.route.clazzId) === String(clazzId)) {
      view.innerHTML = courseDetailHtml(basic, d);
      afterRender();
      renderDetailTabArea(courseId, clazzId);
    }
  }
  const ex = extraState(courseId, clazzId);
  if (S.route.name === 'course' && String(S.route.courseId) === String(courseId) && String(S.route.clazzId) === String(clazzId) &&
      ex.tab !== 'chapters' && (!ex[ex.tab].requested || Date.now() - (ex[ex.tab].updatedAt || 0) >= EXTRA_TTL)) {
    await loadExtra(courseId, clazzId, ex.tab);
  }
}

/* ------------------------------------------------------------------ */
/* 知到课程详情                                                        */
/* ------------------------------------------------------------------ */

function zhsRowHtml(ch, i, openUrl) {
  const href = safeUrl(openUrl, 'https://www.zhihuishu.com/');
  let side = `<span class="chapter-side">${esc(fmtDur(ch.duration))}</span>`;
  if (ch.done) side = `<span class="chapter-side done">${icon('check', 'ic-sm')} 已完成</span>`;
  else if (ch.partial) side = `<span class="chapter-side pending">已学 ${esc(fmtDur(ch.studyTime))}</span>`;
  return `<a class="chapter-row top" href="${esc(href)}" target="_blank" rel="noopener">
    <span class="chapter-idx">${pad2(i + 1)}</span>
    <span class="chapter-title">${esc(ch.title || '未命名视频')}</span>
    ${side}
  </a>`;
}

function zhsDetailChaptersHtml(d, openUrlFallback) {
  if (d.loading) {
    let rows = '';
    for (let i = 0; i < 5; i++) {
      rows += `<div class="sk-row"><span class="sk sk-sq"></span><span class="sk sk-line" style="max-width:${[72, 62, 80, 58, 68][i]}%"></span><span class="sk sk-line short"></span></div>`;
    }
    return `<div class="chapter-skeleton">${rows}</div>`;
  }
  if (d.error) {
    const action = d.needLogin
      ? `<button class="btn btn-dark btn-sm" type="button" data-action="zhs-relogin">${icon('refresh', 'ic-sm')} 重新扫码连接知到</button>`
      : `<button class="btn btn-outline btn-sm" type="button" data-action="retry-detail">${icon('refresh', 'ic-sm')} 重试</button>`;
    return `<div class="error-box">${icon('book', 'ic-lg')}<p>${esc(d.error)}</p><div class="error-actions">${action}</div><small>如果知到页面改版，可能会暂时读不到目录；可以先点「在知到打开」。</small></div>`;
  }
  const data = d.data;
  if (!data) {
    return `<div class="chapter-empty">还没有读取到知到目录。</div>`;
  }
  if (!data.chapters || !data.chapters.length) {
    return `<div class="chapter-empty">${esc(data.note || '这门知到课暂时没有读到视频目录，可能老师还没有发布内容。可以直接打开知到学习页查看。')}</div>`;
  }
  let leafIdx = 0;
  const rows = data.chapters.map((ch) => {
    if (ch.group) {
      return `<div class="chapter-group"><span class="cg-title">${esc(ch.title)}</span><span class="cg-line"></span></div>`;
    }
    const row = zhsRowHtml(ch, leafIdx, (data && data.openUrl) || openUrlFallback);
    leafIdx += 1;
    return row;
  }).join('');
  return `<div class="chapter-list">${rows}</div>
    <div class="chapter-note">目录来自知到（智慧树）学生端。点任意视频会打开知到官方学习页，观看与进度以知到为准。</div>`;
}

function zhsCourseDetailHtml(basic, d) {
  const data = d.data || null;
  const c = data && data.course ? Object.assign({}, basic, data.course) : basic;
  const openUrl = safeUrl((data && data.openUrl) || c.href || '', 'https://onlineweb.zhihuishu.com/onlinestuh5');
  const p = c.progress;
  const rate = p ? clampPct(p.rate) : 0;
  const initial = esc(((c.name || '课').trim() || '课').slice(0, 1));
  const src = coverSrc(c);
  const leafCount = data && data.chapters ? data.chapters.filter((x) => !x.group).length : 0;
  const countChip = data && data.ok ? `<span class="chapter-count">共 ${leafCount} 个视频${data.doneCount != null ? ` · 已完成 ${data.doneCount}` : ''}</span>` : '';
  const kindLabel = (c.kind === 'ai') ? '知到 AI 智慧课程' : '知到 · 共享课';
  return `<div class="wrap detail-wrap">
    ${crumbsHtml([['首页', '#/'], ['我的课程', '#/courses'], [c.name]])}
    <div class="detail-hero" style="margin-top:14px">
      <div class="detail-cover zhs-cover">
        <span class="cover-initial">${initial}</span>
        ${src ? `<img src="${esc(src)}" alt="" onerror="this.remove()">` : ''}
        <span class="zhs-cover-mark">知到<small>智慧树</small></span>
      </div>
      <div class="detail-info">
        <div class="detail-badges">
          <span class="pill pill-zhs">知到 · 智慧树</span>
          ${c.kind === 'ai' ? '<span class="pill pill-gold">AI 智慧课程</span>' : ''}
          ${p ? `<span class="pill pill-gold">学习进度 ${rate}%</span>` : ''}
        </div>
        <h1>${esc(c.name)}</h1>
        <div class="detail-meta">
          <span>${icon('user', 'ic-sm')}${esc(c.teacher || '—')}</span>
          <span>${icon('cap', 'ic-sm')}${esc(c.school || '知到 · 智慧树')}</span>
          ${c.className ? `<span>${icon('book', 'ic-sm')}${esc(c.className)}</span>` : ''}
        </div>
        <div class="detail-actions">
          <a class="btn btn-dark" href="${esc(openUrl)}" target="_blank" rel="noopener">在知到打开 ${icon('external', 'ic-sm')}</a>
          <a class="btn btn-outline" href="#/courses">${icon('arrow-left', 'ic-sm')} 返回我的课程</a>
        </div>
        ${p ? `<div class="detail-progress"><div class="dp-top"><span>知到学习进度</span><b>${rate}%</b></div><div class="bar"><i style="width:${rate}%"></i></div></div>` : ''}
      </div>
    </div>
    <div class="detail-grid">
      <div class="panel chapter-panel">
        <div class="chapter-head">
          <div class="panel-title">${icon('book')} 课程目录</div>
          ${d.loading ? `<span class="chapter-count"><span class="spinner" style="width:12px;height:12px;border-width:2px"></span> 读取中</span>` : countChip}
        </div>
        ${zhsDetailChaptersHtml(d, openUrl)}
      </div>
      <aside>
        <div class="side-card panel">
          <h3>${icon('cap')} 课程信息</h3>
          <div class="info-list">
            <div><span class="k">授课教师</span><span class="v">${esc(c.teacher || '—')}</span></div>
            <div><span class="k">开课学校</span><span class="v">${esc(c.school || '知到 · 智慧树')}</span></div>
            <div><span class="k">课程类型</span><span class="v">${kindLabel}</span></div>
            <div><span class="k">学习进度</span><span class="v">${p ? rate + '%' : '暂无'}</span></div>
            ${c.mastery != null ? `<div><span class="k">掌握度</span><span class="v">${clampPct(c.mastery)}%</span></div>` : ''}
          </div>
        </div>
        <div class="side-card panel">
          <h3>${icon('external')} 知到原页面</h3>
          <a class="side-link" href="${esc(openUrl)}" target="_blank" rel="noopener"><span>打开知到学习页</span>${icon('external', 'ic-sm')}</a>
          <a class="side-link" href="https://onlineweb.zhihuishu.com/onlinestuh5" target="_blank" rel="noopener"><span>知到 · 我的学堂</span>${icon('external', 'ic-sm')}</a>
          <button class="side-link" type="button" data-action="zhs-logout" style="width:100%;border:0;cursor:pointer;font-family:inherit"><span>退出知到登录</span>${icon('logout', 'ic-sm')}</button>
        </div>
        <div class="side-card panel">
          <h3>${icon('book')} 小提示</h3>
          <p class="side-tip">课程目录和学习进度来自知到学生端；<strong>视频、见面课、作业、考试</strong>请点「在知到打开」，以知到官方页面为准。本页只读展示。</p>
        </div>
      </aside>
    </div>
  </div>`;
}

async function renderZhsCoursePage(zhsId) {
  const view = document.getElementById('view');
  if (!S.zhs.loggedIn) {
    view.innerHTML = `<section class="sub-header"><div class="wrap">
        ${crumbsHtml([['首页', '#/'], ['我的课程', '#/courses'], ['知到课程']])}
        <div class="sub-head-row"><div><div class="eyebrow">知到 · 智慧树</div><h1>课程详情</h1><p class="sec-sub">连接知到后即可查看这门知到课程的目录与进度。</p></div></div>
      </div></section>
      <section class="section wrap">${loginPanelHtml('zhs')}</section>`;
    afterRender();
    return;
  }
  const basic = (S.zhs.courses || []).find((c) => String(c.id) === String(zhsId));
  if (!basic) {
    view.innerHTML = `<div class="wrap detail-wrap">
      ${crumbsHtml([['首页', '#/'], ['我的课程', '#/courses'], ['知到课程']])}
      <div class="panel error-box" style="margin-top:16px">${icon('book', 'ic-lg')}<p>没有找到这门知到课程，可能已经退课或课程列表更新了。</p><a class="btn btn-dark btn-sm" href="#/courses">返回我的课程</a></div>
    </div>`;
    return;
  }
  const key = String(zhsId);
  let d = S.zhsDetail[key];
  if (!d) {
    d = S.zhsDetail[key] = { loading: true, data: null, error: '', needLogin: false, requested: false };
  }
  view.innerHTML = zhsCourseDetailHtml(basic, d);
  if (d.loading && !d.requested) {
    d.requested = true;
    try {
      const r = await api(`/api/zhs/course/${encodeURIComponent(zhsId)}`);
      if (r && r.ok) {
        d.data = r;
        d.loading = false;
        d.error = '';
      } else {
        d.loading = false;
        d.error = (r && r.error) || '读取知到目录失败';
        d.needLogin = !!(r && r.needLogin);
        d.openUrl = (r && r.openUrl) || basic.href || '';
      }
    } catch (e) {
      d.loading = false;
      d.error = '网络错误：' + ((e && e.message) || e);
    }
    if (S.route.name === 'zhs-course' && String(S.route.zhsId) === String(zhsId)) {
      view.innerHTML = zhsCourseDetailHtml(basic, d);
      afterRender();
    }
  }
}

/* ------------------------------------------------------------------ */
/* 湖科大官网页面                                                      */
/* ------------------------------------------------------------------ */

let officialTimeout = null;

function initOfficialFrame(reload) {
  const iframe = document.getElementById('officialFrame');
  if (!iframe) return;
  const loading = document.getElementById('officialLoading');
  if (!loading) return;
  clearTimeout(officialTimeout);
  loading.classList.remove('hidden', 'slow');
  loading.innerHTML = '<span class="spinner dark"></span><span>正在加载湖南科技大学官网…</span>';
  const onLoad = () => {
    clearTimeout(officialTimeout);
    loading.classList.add('hidden');
    iframe.removeEventListener('load', onLoad);
  };
  iframe.addEventListener('load', onLoad);
  iframe.src = reload ? 'https://www.hnust.edu.cn/?fresh=' + Date.now() : 'https://www.hnust.edu.cn/';
  officialTimeout = setTimeout(() => {
    if (loading && !loading.classList.contains('hidden')) {
      loading.classList.add('slow');
      loading.innerHTML = '<div>官网加载较慢，或不允许被嵌入。<br>可点击下方链接在新标签页打开官网。</div>';
    }
  }, 9000);
}

function jwcNoticesHtml(list) {
  if (!list || !list.length) return '<div class="news-empty">暂时没有读到本科生院通知。</div>';
  return `<ul class="jwc-list">${list.map((n) => `<li>
    <span class="jwc-date">${esc((n.date || '').slice(5) || '·')}</span>
    <a class="jwc-link" href="${esc(safeUrl(n.url))}" target="_blank" rel="noopener">${esc(n.title)}${n.audience ? `<span class="aud-tag">${esc(n.audience)}</span>` : ''}</a>
  </li>`).join('')}</ul>`;
}

function lectureListHtml(list) {
  if (!list || !list.length) return '<div class="news-empty">暂时没有读到讲座信息。</div>';
  return `<ul class="lecture-list">${list.map((l) => `<li><a class="lecture-link" href="${esc(safeUrl(l.url))}" target="_blank" rel="noopener">${icon('flag', 'ic-sm')}<span>${esc(l.title)}</span></a></li>`).join('')}</ul>`;
}

/* -------------------- 湖科大校内系统：统一认证会话连接 -------------------- */

function hnustPortalHtml(p) {
  const today = Array.isArray(p.today) ? p.today : [];
  const todo = Array.isArray(p.todo) ? p.todo : [];
  const stats = [];
  if (p.unread != null) stats.push(`<span class="hc-stat"><b>${Number(p.unread) || 0}</b> 条未读消息</span>`);
  if (today.length) stats.push(`<span class="hc-stat"><b>${today.length}</b> 项今日 / 近期日程</span>`);
  if (todo.length) stats.push(`<span class="hc-stat"><b>${todo.length}</b> 条待办</span>`);
  const rows = (today.length ? today : todo).slice(0, 6).map((it) => `<div class="hc-sched-row">
      <span class="hc-sched-time">${esc(String(it.start || '').slice(0, 16) || '待办')}</span>
      <span class="hc-sched-title">${esc(it.title || '')}</span>
      ${it.place ? `<small>${esc(it.place)}</small>` : ''}
    </div>`).join('');
  return `<div class="hc-portal">
    ${stats.length ? `<div class="hc-stats">${stats.join('')}</div>` : ''}
    ${rows ? `<div class="hc-sched">${rows}</div>` : ''}
    ${!stats.length && !rows ? '<p class="hnust-conn-note">已连上融合门户。个人日程 / 消息字段会在首次登录后自动适配；可以先点「刷新数据」或直接打开下面的系统。</p>' : ''}
    <div class="hc-portal-links">
      <a href="https://i.hnust.edu.cn/main.html" target="_blank" rel="noopener">打开融合门户 ${icon('external', 'ic-sm')}</a>
      <a href="https://kdjw.hnust.edu.cn/jsxsd/sso.jsp?jumpUrl=/kscj/cjcx_frm" target="_blank" rel="noopener">成绩查询（同会话 SSO）${icon('external', 'ic-sm')}</a>
      <a href="https://xgxt.hnust.edu.cn/" target="_blank" rel="noopener">智慧学工（同会话 SSO）${icon('external', 'ic-sm')}</a>
    </div>
  </div>`;
}

function hnustConnectHtml() {
  const c = S.hnustConn || {};
  const st = c.status || {};
  const state = String(st.state || '');
  if (state === 'running') {
    return `<div class="hnust-conn running"><span class="spinner dark"></span><div class="hc-copy"><strong>登录窗口已打开…</strong><p>请在弹出的「湖科大统一身份认证」Edge 窗口里<strong>自己完成登录</strong>（账号密码 / 手机动态码 / 企业微信 / 扫码都可以）。登录成功后窗口会自动关闭；不用把密码发给学习台。</p></div></div>`;
  }
  if (st.connected || state === 'connected') {
    const p = c.portal || {};
    let body = '';
    if (p && p.ok) body = hnustPortalHtml(p);
    else if (p && (p.expired || p.error)) body = `<p class="hnust-conn-warn">${esc(p.error || '会话可能已过期，请重新连接')}</p>`;
    return `<div class="hnust-conn connected">
      <div class="hc-head">
        <span class="hc-dot"></span>
        <div class="hc-copy"><strong>校内已连接${p && p.name ? ' · ' + esc(p.name) : ''}</strong><p>统一身份认证会话已保存在本机（应用专用 Edge profile，不碰你的日常 Edge）；融合门户 / 教务 / 学工可复用同一登录态。</p></div>
        <div class="hc-actions">
          <button class="btn btn-outline btn-xs" type="button" data-action="hnust-refresh">${icon('refresh', 'ic-sm')} 刷新数据</button>
          <button class="btn btn-outline btn-xs" type="button" data-action="hnust-disconnect">断开</button>
        </div>
      </div>
      ${body}
    </div>`;
  }
  if (state === 'error') {
    return `<div class="hnust-conn error">
      <div class="hc-copy"><strong>连接没完成</strong><p>${esc(st.message || '登录超时或窗口被关闭')}</p></div>
      <button class="btn btn-dark btn-sm" type="button" data-action="hnust-connect">${icon('refresh', 'ic-sm')} 重新连接（打开 Edge 登录）</button>
    </div>`;
  }
  return `<div class="hnust-conn idle">
    <div class="hc-copy"><strong>${icon('lock', 'ic-sm')} 连接校内系统（统一身份认证）</strong><p>点一下会打开一个<strong>独立的 Edge 登录窗口</strong>：你自己登录一次（账号密码 / 手机动态码 / 企业微信 / 扫码都行），学习台只保存登录后的会话，<strong>不保存密码</strong>。登录后可以读取融合门户的日程 / 消息，并为教务、学工铺路。</p></div>
    <button class="btn btn-dark btn-sm" type="button" data-action="hnust-connect">${icon('external', 'ic-sm')} 连接校内（打开 Edge 登录）</button>
  </div>`;
}

async function hnustRefreshConnect() {
  clearTimeout(S.hnustConn.timer);
  S.hnustConn.timer = null;
  let st = null;
  try {
    st = await api('/api/hnust/connect/status');
  } catch (e) {
    st = { state: 'error', message: '查询连接状态失败：' + ((e && e.message) || e) };
  }
  S.hnustConn.status = st;
  if (st && st.connected) {
    try {
      S.hnustConn.portal = await api('/api/hnust/portal');
    } catch (e) {
      S.hnustConn.portal = { ok: false, error: '读取门户数据失败：' + ((e && e.message) || e) };
    }
  } else {
    S.hnustConn.portal = null;
  }
  if (S.route.name === 'hnust') {
    const area = document.getElementById('hnustConnectArea');
    if (area) area.innerHTML = hnustConnectHtml();
  }
  if (st && st.state === 'running') {
    S.hnustConn.timer = setTimeout(() => hnustRefreshConnect(), 1800);
  }
}

async function hnustInitConnect() {
  if (S.route.name !== 'hnust') return;
  await hnustRefreshConnect();
}

async function hnustStartConnect() {
  if (S.hnustConn.status && S.hnustConn.status.state === 'running') return;
  S.hnustConn.status = { state: 'running', message: '正在打开独立 Edge 登录窗口…' };
  S.hnustConn.portal = null;
  const area = document.getElementById('hnustConnectArea');
  if (area) area.innerHTML = hnustConnectHtml();
  try {
    const r = await api('/api/hnust/connect', { method: 'POST' });
    if (r && r.ok) {
      S.hnustConn.status = r;
      toast('已打开独立 Edge 登录窗口，请完成登录');
    } else {
      S.hnustConn.status = { state: 'error', message: (r && (r.message || r.error)) || '启动登录窗口失败' };
    }
  } catch (e) {
    S.hnustConn.status = { state: 'error', message: '启动登录窗口失败：' + ((e && e.message) || e) };
  }
  if (S.route.name === 'hnust') {
    const area2 = document.getElementById('hnustConnectArea');
    if (area2) area2.innerHTML = hnustConnectHtml();
  }
  if (S.hnustConn.status.state === 'running') {
    clearTimeout(S.hnustConn.timer);
    S.hnustConn.timer = setTimeout(() => hnustRefreshConnect(), 1500);
  }
}

async function hnustDisconnect() {
  if (!window.confirm('确定断开校内连接吗？会删除本机保存的校内会话（独立 Edge profile 的登录记录保留）。')) return;
  try { await api('/api/hnust/disconnect', { method: 'POST' }); } catch (e) { /* ignore */ }
  clearTimeout(S.hnustConn.timer);
  S.hnustConn = { status: { state: 'idle', connected: false }, portal: null, timer: null };
  if (S.route.name === 'hnust') {
    const area = document.getElementById('hnustConnectArea');
    if (area) area.innerHTML = hnustConnectHtml();
  }
  toast('已断开校内连接');
}

function campusFreshnessHtml(h) {
  const stale = h && h.stale;
  const labels = {www: '学校官网', jwc: '本科生院'};
  const sources = stale ? (h.staleSources || []).map(x => labels[x] || x).join('、') : '';
  return `<div class="campus-freshness"><span>${stale ? '部分来源暂不可用：' + esc(sources) + '（保留上次缓存）' :
     h && h.updatedAt ? '最近更新：' + esc(h.updatedAt) : '资讯尚未同步'}</span><button class="btn btn-outline btn-xs" type="button" data-action="campus-refresh" ${S.hnustLoading ? 'disabled' : ''}>${icon('refresh','ic-sm')} 刷新校园资讯</button></div>`;
}

function hnustHtml() {
  const h = S.hnust || {};
  const news = h.news || [];
  const notices = h.notices || [];
  const lectures = h.lectures || [];
  const jwcNotices = h.jwcNotices || [];
  const services = h.services || [];
  const links = h.links || [];
  const updated = h.updatedAt ? `信息抓取于 ${h.updatedAt}` : '';
  return `<section class="page-hero">
    <div class="page-hero-bg" style="background-image:url('/static/img/hnust-hero.jpg')"></div>
    <div class="page-hero-shade"></div>
    <div class="wrap page-hero-inner">
      ${crumbsHtml([['首页', '#/'], ['湖科大官网']], true)}
      <div class="eyebrow light" style="margin-top:26px">HUNAN UNIVERSITY OF SCIENCE AND TECHNOLOGY</div>
      <h1>湖南科技大学</h1>
      <p class="page-hero-motto">唯实惟新 · 至诚致志</p>
      <p class="page-hero-sub">${esc(h.intro || DEFAULT_INTRO)}</p>
      <div class="hero-actions">
        <a class="btn btn-gold" href="https://www.hnust.edu.cn/" target="_blank" rel="noopener">访问学校官网 ${icon('external', 'ic-sm')}</a>
        <button class="btn btn-ghost" type="button" data-action="scroll-official">浏览官网原页 ↓</button>
      </div>
    </div>
  </section>
  <div class="wrap hnust-body">
    <div class="facts-strip">
      <div class="fact"><b>1949</b><span>建校 · 湘北建设学院</span></div>
      <div class="fact"><b>21</b><span>个教学院</span></div>
      <div class="fact"><b>7<small>个</small></b><span>学科 ESI 全球前 1%</span></div>
      <div class="fact"><b>3003.88<small>亩</small></b><span>校园占地</span></div>
    </div>
    <section class="h-section">
      ${sectionHead('CAMPUS NEWS', '校园资讯', updated ? updated + ' · 点击标题查看官方原文' : '来自学校官网与本科生院的最新动态。', { href: 'https://news.hnust.edu.cn/', text: '新闻网', external: true })}
      ${campusFreshnessHtml(h)}
      <div class="hnust-grid">
        <div class="panel">
          <div class="panel-head"><div class="panel-title">${icon('spark')} 科大要闻</div><a class="tiny-link" href="https://news.hnust.edu.cn/" target="_blank" rel="noopener">新闻网 ${icon('external', 'ic-sm')}</a></div>
          ${news.length ? `<ul class="news-list">${news.map(newsItemHtml).join('')}</ul>` : '<div class="news-empty">暂时没有读到要闻，稍后再试。</div>'}
        </div>
        <div class="panel">
          <div class="panel-head"><div class="panel-title">${icon('message')} 通知公告</div><a class="tiny-link" href="${esc((h.sources && h.sources.www) || 'https://www.hnust.edu.cn/')}" target="_blank" rel="noopener">官网 ${icon('external', 'ic-sm')}</a></div>
          ${notices.length ? `<ul class="news-list notices">${notices.map(newsItemHtml).join('')}</ul>` : '<div class="news-empty">暂时还没有通知。</div>'}
        </div>
      </div>
    </section>
    <section class="h-section">
      <div class="hnust-two-col" style="margin-top:0">
        <div class="panel">
          <div class="panel-head"><div class="panel-title">${icon('doc')} 本科生院通知</div><a class="tiny-link" href="https://jwc.hnust.edu.cn/" target="_blank" rel="noopener">本科生院 ${icon('external', 'ic-sm')}</a></div>
          ${jwcNoticesHtml(jwcNotices)}
        </div>
        <div class="panel">
          <div class="panel-head"><div class="panel-title">${icon('flag')} 学术讲座</div><span class="panel-note">湘江高端学术论坛</span></div>
          ${lectureListHtml(lectures)}
        </div>
      </div>
    </section>
    <section class="h-section">
      <div class="portal-head"><h3>教务服务</h3><span class="tiny-link">以下入口需登录教务系统后使用</span></div>
      ${services.length ? `<div class="service-grid">${services.map((s) => `<a class="service-tile" href="${esc(safeUrl(s.url))}" target="_blank" rel="noopener"><span>${esc(s.title)}</span>${icon('external', 'ic-sm')}</a>`).join('')}</div>` : '<div class="empty-note">暂无教务服务入口。</div>'}
    </section>
    <section class="h-section">
      <div class="portal-head"><h3>湖科大 · 校内系统</h3><span class="tiny-link">统一身份认证 cas-i.hnust.edu.cn · 一次登录</span></div>
      <div id="hnustConnectArea">${hnustConnectHtml()}</div>
      <div class="system-grid">
        <a class="system-tile" href="https://i.hnust.edu.cn/portal" target="_blank" rel="noopener"><span class="st-icon">${icon('cap')}</span><div><strong>融合门户</strong><small>统一身份认证 · 课表 / 成绩 / 学工入口</small></div>${icon('external', 'ic-sm')}</a>
        <a class="system-tile" href="https://xgxt.hnust.edu.cn/xsfw/sys/xggzptapp/*default/syindex.do" target="_blank" rel="noopener"><span class="st-icon">${icon('user')}</span><div><strong>智慧学工</strong><small>学工系统 · 通知 / 事务 / 服务</small></div>${icon('external', 'ic-sm')}</a>
        <a class="system-tile" href="https://webvpn.hnust.edu.cn/login" target="_blank" rel="noopener"><span class="st-icon">${icon('lock')}</span><div><strong>WebVPN</strong><small>校外访问校内资源</small></div>${icon('external', 'ic-sm')}</a>
        <a class="system-tile" href="https://kdjw.hnust.edu.cn/" target="_blank" rel="noopener"><span class="st-icon">${icon('book')}</span><div><strong>教务系统</strong><small>成绩 / 课表 / 考试安排</small></div>${icon('external', 'ic-sm')}</a>
      </div>
      <p class="system-note">${icon('lock', 'ic-sm')} 这四个系统都走湖科大统一身份认证（CAS），登录页禁止被嵌入。点上面的「连接校内」：会在<strong>独立 Edge 窗口</strong>里让你本人登录一次（不保存密码），之后融合门户的数据、以及同一浏览器 profile 下的教务 / 学工 SSO 都可复用。四个官方入口仍可新标签直接打开。</p>
    </section>
    <section class="h-section">
      <div class="portal-head"><h3>湖南科技大学 · 常用入口</h3></div>
      ${portalGridHtml(links)}
    </section>
    <section class="official-sec">
      ${sectionHead('OFFICIAL WEBSITE', '官网原页 · 站内浏览', '下方直接加载湖南科技大学官网首页；如遇空白或加载缓慢，可点击“新窗口打开官网”。', { href: 'https://www.hnust.edu.cn/', text: '新窗口打开官网', external: true })}
      <div class="official-card">
        <div class="official-bar">
          <span class="dot-row"><i></i><i></i><i></i></span>
          <span class="official-url">https://www.hnust.edu.cn/</span>
          <button class="btn btn-outline btn-xs" type="button" data-action="reload-official">${icon('refresh', 'ic-sm')} 刷新</button>
        </div>
        <div class="official-frame-wrap">
          <div class="official-loading" id="officialLoading"><span class="spinner dark"></span><span>正在加载湖南科技大学官网…</span></div>
          <iframe id="officialFrame" title="湖南科技大学官网"></iframe>
        </div>
        <div class="official-foot">若上方显示空白或加载失败，说明官网限制了 iframe 嵌入 —— <a href="https://www.hnust.edu.cn/" target="_blank" rel="noopener">点此在新标签页打开官网 ↗</a></div>
      </div>
    </section>
  </div>`;
}

/* ------------------------------------------------------------------ */
/* 刷课助手 / AI 学习助手                                              */
/* ------------------------------------------------------------------ */

function courseContextText() {
  const list = allCourses();
  if (!list.length) return '（还没有同步到课程；学生可能尚未登录学习通 / 知到）';
  return list.map((c) => {
    const plat = c.platform === 'zhs' ? '知到' : '学习通';
    const rate = c.progress && c.progress.rate != null ? Math.round(Number(c.progress.rate)) + '%' : '进度未知';
    const extra = c.progress && c.progress.finish != null ? `（任务点 ${c.progress.finish}/${c.progress.count}）` : '';
    return `- ${plat}｜${c.name}｜${c.teacher || '教师未知'}｜${rate}${extra}`;
  }).join('\n');
}

function studyChatHtml() {
  if (!S.ai.chat.length) {
    return `<div class="ai-empty">${icon('spark', 'ic-lg')}<p>配置好模型 API 后，可以在这里问：课程重点、复习计划、知识点解释…</p><p class="ai-empty-sub">默认会把你的课程名 / 进度一起带上，回答更贴合你现在的学习情况。</p></div>`;
  }
  return S.ai.chat.map((m) => `<div class="ai-msg ${m.role}${m.error ? ' err' : ''}">
    <span class="ai-role">${m.role === 'user' ? '你' : 'AI'}</span>
    <div class="ai-bubble">${esc(m.content)}</div>
  </div>`).join('');
}

function studyHtml() {
  const cfg = S.ai.config || {};
  const cur = AI_PROVIDERS.find((p) => p.id === (cfg.provider || 'deepseek')) || AI_PROVIDERS[0];
  const base = cfg.baseUrl || cur.baseUrl || '';
  const model = cfg.model || cur.model || '';
  const keyPlaceholder = cfg.hasKey ? `已保存 ${cfg.keyHint || ''}（留空不改）` : '粘贴 API Key（只保存在本机）';
  const opts = AI_PROVIDERS.map((p) => `<option value="${p.id}"${p.id === cur.id ? ' selected' : ''}>${esc(p.name)}</option>`).join('');
  const status = S.ai.status ? `<span class="ai-status ${S.ai.status.type}">${esc(S.ai.status.msg)}</span>` : '';
  const quick = ['总结我当前的课程进度', '帮我做一份期末复习计划', '按我现在的课程，列一份今晚的学习清单'];
  return `<section class="sub-header">
    <div class="wrap">
      ${crumbsHtml([['首页', '#/'], ['刷课助手']])}
      <div class="sub-head-row">
        <div>
          <div class="eyebrow">STUDY HELPER · 自动播放 × AI</div>
          <h1>刷课助手</h1>
          <p class="sec-sub">自动播放学习通章节视频的小脚本 + 用你自己的大模型 API 做学习助手。</p>
        </div>
      </div>
    </div>
  </section>
  <section class="section wrap" style="padding-top:26px;padding-bottom:76px">
    <div class="study-warn">${icon('flag')}<div><strong>先把话说在前面：</strong>这个脚本只替你点「视频 → 播放 → 下一节」，<b>不伪造进度、不自动提交答案、不碰考试</b>；平台规则禁止刷课，自动化操作有被风控 / 封号的风险，用不用、怎么用请自己判断。遇到弹题，脚本会暂停并让 AI 给「提示」，<b>选哪个、交不交还是你自己点</b>；验证码 / 章节测验请手动处理。</div></div>
    <div class="study-grid">
      <div class="panel study-card">
        <div class="study-card-head"><div class="panel-title">${icon('play')} 自动播放脚本</div><span class="pill pill-green">学习通 · v0.2（开发）</span></div>
        <ol class="study-steps">
          <li><b>1</b><span>给 Edge 安装 <a href="https://microsoftedge.microsoft.com/addons/detail/tampermonkey/iikmkjmpaadaobahmlepeloendndfphd" target="_blank" rel="noopener">篡改猴（Tampermonkey）</a> 扩展；已经有油猴 / 脚本管理器也行。</span></li>
          <li><b>2</b><span>点下面「下载脚本」；在篡改猴管理面板 →「添加新脚本」→ 粘贴脚本 → 保存。也可以点「复制脚本」再粘贴。</span></li>
          <li><b>3</b><span>打开学习通任意课程的章节页（<code>mooc1.chaoxing.com/…/studentstudy…</code>），右下角会出现「湖科大 · 自动播放」小面板。</span></li>
          <li><b>4</b><span>打开面板里的开关：它会识别正常与跨域嵌入播放器，自动开始真实播放；只有确认官方任务点完成才尝试下一节，其他情况提示手动处理。倍速以播放器实际允许的档位为准。</span></li>
          <li><b>5</b><span><b>弹题 AI 提示</b>：检测到弹题会暂停视频，把题目发给「模型 API 设置」里的模型，显示「建议答案 + 解析」；<b>不会自动选择/提交</b>，你确认后自己点。面板里可关「弹题AI」，也支持「手动粘贴题目问 AI」。</span></li>
        </ol>
        <div class="study-actions">
          <a class="btn btn-dark btn-sm" href="/static/hnust-study-autoplay.user.js" download="hnust-study-autoplay.user.js">${icon('arrow', 'ic-sm')} 下载脚本</a>
          <button class="btn btn-outline btn-sm" type="button" data-action="copy-userscript">${icon('copy', 'ic-sm')} 复制脚本</button>
          <span class="study-tip-inline">只操作学习通章节页 · 不发送任何密码</span>
        </div>
        <p class="study-tip">${icon('refresh', 'ic-sm')} <b>脚本不生效？</b> 先确认已更新为 v0.2、脚本管理器已授予学习通网站权限，并停用旧版和其他重复脚本；在官方章节视频页刷新。看到「嵌入播放器」表示已识别跨域视频。验证码、权限限制或不支持的播放器仍需手动处理。当前开发版尚未使用真实账号验证。</p>
        <p class="study-tip">${icon('book', 'ic-sm')} 知到的视频目录与完成度已经接在「知到课程」里了；自动播放脚本目前只针对学习通，知到暂不自动播放。</p>
      </div>
      <div class="panel study-card">
        <div class="study-card-head"><div class="panel-title">${icon('spark')} 模型 API 设置</div><span class="pill pill-gold">用户自备 Key</span></div>
        <div class="field-grid">
          <label class="field"><span>服务商</span><select id="aiProvider">${opts}</select></label>
          <label class="field"><span>Base URL</span><input id="aiBase" type="text" value="${esc(base)}" placeholder="https://api.deepseek.com/v1" autocomplete="off" spellcheck="false"></label>
          <label class="field"><span>模型名</span><input id="aiModel" type="text" value="${esc(model)}" placeholder="deepseek-chat" autocomplete="off" spellcheck="false"></label>
          <label class="field"><span>API Key</span><input id="aiKey" type="password" value="" placeholder="${esc(keyPlaceholder)}" autocomplete="new-password" spellcheck="false"></label>
        </div>
        <p class="field-note" id="aiProviderNote">${esc(cur.note || '')} · 兼容所有 OpenAI 格式的 <code>/chat/completions</code> 接口（DeepSeek / 豆包 / 千问 / 智谱 / Kimi / 硅基流动 / OpenAI / Ollama / 自定义）。Key 只保存在本机 <code>data/ai_config.json</code>。</p>
        <div class="ai-actions">
          <button class="btn btn-dark btn-sm" type="button" data-action="ai-save">${icon('check', 'ic-sm')} 保存设置</button>
          <button class="btn btn-outline btn-sm" type="button" data-action="ai-test">${icon('refresh', 'ic-sm')} 测试连接</button>
          ${status}
        </div>
      </div>
    </div>
    <div class="panel study-card ai-card">
      <div class="study-card-head"><div class="panel-title">${icon('message')} AI 学习助手</div><span class="panel-note">由你配置的模型驱动 · 会带上你的课程 / 进度上下文</span></div>
      <div class="ai-chat" id="aiChat">${studyChatHtml()}</div>
      <div class="ai-quick">${quick.map((q) => `<button type="button" class="ai-quick-btn" data-action="ai-quick" data-prompt="${esc(q)}">${esc(q)}</button>`).join('')}</div>
      <div class="ai-input-row">
        <textarea id="aiQuestion" rows="2" placeholder="问点什么，比如：帮我总结这学期要复习的重点…（Ctrl+Enter 发送）"></textarea>
        <button class="btn btn-dark" type="button" data-action="ai-send"${S.ai.busy ? ' disabled' : ''}>${S.ai.busy ? '思考中…' : '发送'}</button>
      </div>
    </div>
  </section>`;
}

function bindStudyPage() {
  const sel = document.getElementById('aiProvider');
  if (sel) {
    sel.addEventListener('change', () => {
      const p = AI_PROVIDERS.find((x) => x.id === sel.value);
      const base = document.getElementById('aiBase');
      const model = document.getElementById('aiModel');
      const note = document.getElementById('aiProviderNote');
      if (p) {
        if (base) base.value = p.baseUrl || '';
        if (model) model.value = p.model || '';
        if (note) note.textContent = (p.note || '') + ' · Key 只保存在本机 data/ai_config.json。';
      }
    });
  }
  const ta = document.getElementById('aiQuestion');
  if (ta) {
    ta.addEventListener('keydown', (ev) => {
      if ((ev.ctrlKey || ev.metaKey) && ev.key === 'Enter') {
        ev.preventDefault();
        sendAiMessage();
      }
    });
  }
  const chat = document.getElementById('aiChat');
  if (chat) chat.scrollTop = chat.scrollHeight;
}

async function renderStudyPage() {
  if (!S.ai.loaded) {
    try {
      const r = await api('/api/ai/config');
      if (r && r.ok) S.ai.config = r;
    } catch (e) { S.ai.config = S.ai.config || {}; }
    S.ai.loaded = true;
  }
  const view = document.getElementById('view');
  view.innerHTML = studyHtml();
  bindStudyPage();
}

function readAiForm() {
  const g = (id) => {
    const el = document.getElementById(id);
    return el ? String(el.value || '').trim() : '';
  };
  return { provider: g('aiProvider') || 'custom', baseUrl: g('aiBase'), model: g('aiModel'), apiKey: g('aiKey') };
}

async function saveAiConfig(silent) {
  const p = readAiForm();
  if (!p.baseUrl || !p.model) {
    S.ai.status = { type: 'err', msg: 'Base URL 和模型名不能为空' };
    return false;
  }
  try {
    const r = await api('/api/ai/config', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
      body: JSON.stringify(p),
    });
    if (!r || !r.ok) {
      S.ai.status = { type: 'err', msg: (r && r.error) || '保存失败' };
      return false;
    }
    S.ai.config = r;
    if (!silent) S.ai.status = { type: 'ok', msg: '已保存到本机 data/ai_config.json' };
    return true;
  } catch (e) {
    S.ai.status = { type: 'err', msg: '保存失败：' + ((e && e.message) || e) };
    return false;
  }
}

async function testAiConnection() {
  const ok = await saveAiConfig(true);
  if (!ok) {
    await renderStudyPage();
    return;
  }
  S.ai.status = { type: 'wait', msg: '正在测试连接…' };
  await renderStudyPage();
  try {
    const r = await api('/api/ai/test', { method: 'POST' });
    if (r && r.ok) {
      S.ai.status = { type: 'ok', msg: `连接成功（${r.model || ''} · ${r.ms}ms）：${r.reply || ''}` };
    } else {
      S.ai.status = { type: 'err', msg: (r && r.error) || '测试失败' };
    }
  } catch (e) {
    S.ai.status = { type: 'err', msg: '测试失败：' + ((e && e.message) || e) };
  }
  await renderStudyPage();
}

async function sendAiMessage() {
  if (S.ai.busy) return;
  const ta = document.getElementById('aiQuestion');
  const text = ta ? ta.value.trim() : '';
  if (!text) {
    toast('先输入问题');
    return;
  }
  S.ai.chat.push({ role: 'user', content: text });
  S.ai.busy = true;
  await renderStudyPage();
  const messages = [
    {
      role: 'system',
      content: '你是湖南科技大学学生的 AI 学习助手。回答要简洁、具体、可执行，优先用中文。你可以看到学生同步到的课程列表与学习进度，请结合这些信息回答。\n\n当前课程：\n' + courseContextText(),
    },
    ...S.ai.chat.slice(-12).map((m) => ({ role: m.role, content: m.content })),
  ];
  try {
    const r = await api('/api/ai/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
      body: JSON.stringify({ messages }),
    });
    if (r && r.ok) S.ai.chat.push({ role: 'assistant', content: r.content || '（空回复）' });
    else S.ai.chat.push({ role: 'assistant', content: '调用失败：' + ((r && r.error) || '未知错误'), error: true });
  } catch (e) {
    S.ai.chat.push({ role: 'assistant', content: '调用失败：' + ((e && e.message) || e), error: true });
  }
  S.ai.busy = false;
  await renderStudyPage();
}

async function copyUserscript() {
  try {
    const r = await fetch('/static/hnust-study-autoplay.user.js', { cache: 'no-store' });
    if (!r.ok) throw new Error('HTTP ' + r.status);
    const text = await r.text();
    let ok = false;
    try {
      await navigator.clipboard.writeText(text);
      ok = true;
    } catch (e) { /* 下部兜底 */ }
    if (!ok) {
      const ta = document.createElement('textarea');
      ta.value = text;
      ta.style.position = 'fixed';
      ta.style.opacity = '0';
      document.body.appendChild(ta);
      ta.select();
      try { ok = document.execCommand('copy'); } catch (e) { ok = false; }
      ta.remove();
    }
    toast(ok ? '脚本已复制：到篡改猴「添加新脚本」里粘贴保存' : '复制失败，请直接点「下载脚本」');
  } catch (e) {
    toast('复制失败，请直接点「下载脚本」');
  }
}

/* ------------------------------------------------------------------ */
/* 联系我（GitHub + 邮箱 + 快速留言）                                  */
/* ------------------------------------------------------------------ */

function githubInfo() {
  const g = S.contact.github || {};
  return {
    login: g.login || CONTACT.githubUser,
    name: g.name || 'Ronglin_Are',
    avatar: g.avatar || 'https://avatars.githubusercontent.com/u/311273700?v=4',
    html_url: g.html_url || CONTACT.github,
    public_repos: g.public_repos != null ? g.public_repos : 4,
    followers: g.followers != null ? g.followers : 0,
    created_at: g.created_at || '2026-07-31T04:34:11Z',
  };
}

function githubCardHtml() {
  const g = githubInfo();
  const year = (g.created_at || '').slice(0, 4) || '2026';
  const repoUrl = (g.html_url || CONTACT.github) + '?tab=repositories';
  return `<div class="contact-card-head">
      <div class="panel-title">${icon('github')} 我的 GitHub</div>
      <span class="pill pill-green">@${esc(g.login)}</span>
    </div>
    <div class="gh-profile">
      <div class="gh-avatar-wrap"><span>${esc((g.name || 'Ronglin_Are').slice(0, 1))}</span><img src="${esc(g.avatar)}" alt="${esc(g.name)} 的 GitHub 头像" loading="lazy" onerror="this.remove()"></div>
      <div class="gh-who">
        <strong>${esc(g.name)} <span>@${esc(g.login)}</span></strong>
        <small>${g.public_repos} 个公开仓库 · ${esc(year)} 年加入 GitHub</small>
      </div>
    </div>
    <p class="contact-lead">写点代码，也做点小工具。想看我的仓库，直接点下面这个入口就行。</p>
    <a class="gh-star" href="${esc(repoUrl)}" target="_blank" rel="noopener">⭐ 觉得这个学习台有用？去 GitHub 点个 <strong>Star</strong> 支持一下 ${icon('arrow', 'ic-sm')}</a>
    <a class="gh-guide" href="${esc(repoUrl)}" target="_blank" rel="noopener">
      <span class="gh-guide-ic">${icon('book')}</span>
      <span class="gh-guide-txt"><strong>我的 GitHub 仓库</strong><small>github.com/${esc(g.login)} · ${g.public_repos} 个公开仓库</small></span>
      <span class="gh-guide-go">去仓库 ${icon('arrow', 'ic-sm')}</span>
    </a>
    <div class="contact-actions">
      <a class="btn btn-dark btn-sm" href="${esc(repoUrl)}" target="_blank" rel="noopener">查看我的仓库 ${icon('external', 'ic-sm')}</a>
      <a class="btn btn-outline btn-sm" href="${esc(safeUrl(g.html_url, CONTACT.github))}" target="_blank" rel="noopener">GitHub 主页</a>
      <button class="btn btn-outline btn-sm" type="button" data-action="copy-text" data-copy="${esc(g.html_url)}" data-label="GitHub 主页链接">${icon('copy', 'ic-sm')} 复制链接</button>
    </div>
    ${S.contact.error ? `<p class="contact-mini-err">${esc(S.contact.error)}（已显示缓存资料）</p>` : ''}`;
}

function emailRowHtml(e) {
  return `<div class="email-row">
    <span class="email-ic ${e.tone}">${esc(e.icon)}</span>
    <div class="email-txt"><div class="email-label">${esc(e.label)}${e.primary ? ' <em>优先</em>' : ''}</div><strong>${esc(e.addr)}</strong></div>
    <div class="email-btns">
      <button class="btn btn-outline btn-xs" type="button" data-action="copy-text" data-copy="${esc(e.addr)}" data-label="${esc(e.label)}">${icon('copy', 'ic-sm')} 复制</button>
      <a class="btn btn-dark btn-xs" href="mailto:${esc(e.addr)}?subject=${encodeURIComponent('湖科大学习台 · 联系')}">写邮件 ${icon('arrow', 'ic-sm')}</a>
    </div>
  </div>`;
}

function contactHtml() {
  const emailRows = CONTACT.emails.map(emailRowHtml).join('');
  const toOpts = CONTACT.emails.map((e) => `<option value="${esc(e.addr)}">${esc(e.label)} · ${esc(e.addr)}</option>`).join('');
  const topics = Object.entries(CONTACT_TOPICS).map(([k, t]) => `<button type="button" class="topic-chip" data-action="contact-topic" data-topic="${esc(k)}">${esc(t.label)}</button>`).join('');
  return `<section class="sub-header contact-sub">
    <div class="wrap">
      ${crumbsHtml([['首页', '#/'], ['联系我']])}
      <div class="sub-head-row">
        <div>
          <div class="eyebrow">CONTACT · 关于作者</div>
          <h1>联系我</h1>
          <p class="sec-sub">我是 Ronglin_Are，湖南科技大学的一名学生。这个学习台是我自己写的小工具——发现 bug、想加功能、或者单纯想交流，随时找我。</p>
          <div class="contact-origin">
            <span class="co-badge">北京大学 All in One 改</span>
            <span class="co-text">这个学习台是在开源项目 <a href="https://github.com/Suiseiseki-2016/PKU-All-in-One" target="_blank" rel="noopener">北京大学 All in One（PKU All in One）</a> 的基础上改的湖科大版：保留纯本地、自备 API Key 的思路，把北大的教学网 / IAAA 换成了湖科大官网、教务、学习通与知到，界面和功能按湖科大重做。原项目为 MIT 协议。</span>
          </div>
        </div>
      </div>
    </div>
  </section>
  <section class="section wrap contact-wrap" style="padding-top:26px;padding-bottom:76px">
    <div class="contact-grid">
      <div class="panel contact-card" id="githubCardArea">${githubCardHtml()}</div>
      <div class="panel contact-card email-card">
        <div class="contact-card-head"><div class="panel-title">${icon('message')} 我的邮箱</div><span class="pill pill-gold">两个都能到</span></div>
        <p class="contact-lead">学习台的问题、建议、合作或随便聊聊，直接发邮件给我。优先 Gmail，QQ 邮箱也收得到。</p>
        <div class="email-list">${emailRows}</div>
        <div class="qq-row">
          <span class="email-ic qq">Q</span>
          <div class="email-txt"><div class="email-label">QQ</div><strong>${esc(CONTACT.qq)}</strong></div>
          <div class="email-btns"><button class="btn btn-outline btn-xs" type="button" data-action="copy-text" data-copy="${esc(CONTACT.qq)}" data-label="QQ 号">${icon('copy', 'ic-sm')} 复制 QQ</button></div>
        </div>
        <p class="contact-note">${icon('clock', 'ic-sm')} 看到就会回；如果比较急，QQ 邮箱或备注「急」会更快。</p>
      </div>
    </div>
    <div class="panel contact-card compose-card" id="contactCompose">
      <div class="contact-card-head"><div class="panel-title">${icon('doc')} 快速留言</div><span class="panel-note">填好点按钮自动打开邮件 · 不经过本工具服务器</span></div>
      <div class="contact-topics"><span>快捷模板：</span>${topics}</div>
      <div class="field-grid contact-fields">
        <label class="field"><span>你的称呼（可选）</span><input id="contactName" type="text" placeholder="比如：同班同学小王" autocomplete="off"></label>
        <label class="field"><span>发给</span><select id="contactTo">${toOpts}</select></label>
        <label class="field contact-full"><span>主题</span><input id="contactSubject" type="text" value="湖科大学习台 · 联系" autocomplete="off"></label>
      </div>
      <textarea id="contactBody" placeholder="想说的话…（比如：在哪个页面发现了什么 bug / 想加什么功能）"></textarea>
      <div class="compose-actions">
        <button class="btn btn-dark" type="button" data-action="contact-mailto">${icon('message')} 用邮件客户端发送</button>
        <button class="btn btn-outline" type="button" data-action="contact-gmail">Gmail 网页写</button>
        <button class="btn btn-outline" type="button" data-action="contact-qqmail">QQ 邮箱网页写</button>
        <button class="btn btn-outline" type="button" data-action="contact-copy-message">${icon('copy')} 复制邮件内容</button>
      </div>
      <p class="compose-hint">「用邮件客户端」调用系统默认邮件（Outlook / QQ 邮箱客户端等）；「Gmail 网页写」直接打开 Gmail 写信页；「QQ 邮箱网页写」会先复制内容并打开 QQ 邮箱，登录后粘贴发送。</p>
    </div>
    <div class="contact-footnote">${icon('lock', 'ic-sm')} 留言内容只在你的浏览器里拼成邮件，不会上传到本工具服务器；GitHub 资料来自 GitHub 公开 API（缓存 1 小时）。</div>
  </section>`;
}

async function renderContactPage() {
  const view = document.getElementById('view');
  view.innerHTML = contactHtml();
  if (!S.contact.github && !S.contact.loading) {
    S.contact.loading = true;
    try {
      const g = await api('/api/github');
      if (g && g.ok) {
        S.contact.github = g;
        S.contact.error = '';
      }
    } catch (e) {
      S.contact.error = 'GitHub 资料没拉到：' + ((e && e.message) || e);
    }
    S.contact.loading = false;
    if (S.route.name === 'contact') {
      const area = document.getElementById('githubCardArea');
      if (area) area.innerHTML = githubCardHtml();
    }
  }
}

async function copyToClipboard(text) {
  try {
    await navigator.clipboard.writeText(text);
    return true;
  } catch (e) { /* fallback */ }
  try {
    const ta = document.createElement('textarea');
    ta.value = text;
    ta.style.position = 'fixed';
    ta.style.opacity = '0';
    document.body.appendChild(ta);
    ta.select();
    const ok = document.execCommand('copy');
    ta.remove();
    return ok;
  } catch (e) {
    return false;
  }
}

function contactComposeParts() {
  const g = (id) => {
    const el = document.getElementById(id);
    return el ? String(el.value || '').trim() : '';
  };
  const to = g('contactTo') || CONTACT.emails[0].addr;
  const subject = g('contactSubject') || '湖科大学习台 · 联系';
  let body = g('contactBody');
  if (!body) {
    toast('先写点想说的话～');
    return null;
  }
  const name = g('contactName');
  if (name) body += '\n\n—— ' + name;
  return { to, subject, body };
}

function contactMailBody(p) {
  return `收件人：${p.to}\n主题：${p.subject}\n\n${p.body}`;
}

async function contactMailto() {
  const p = contactComposeParts();
  if (!p) return;
  window.location.href = `mailto:${p.to}?subject=${encodeURIComponent(p.subject)}&body=${encodeURIComponent(p.body)}`;
  toast('正在打开邮件客户端…');
}

function contactGmail() {
  const p = contactComposeParts();
  if (!p) return;
  const url = 'https://mail.google.com/mail/?view=cm&fs=1&to=' + encodeURIComponent(p.to) + '&su=' + encodeURIComponent(p.subject) + '&body=' + encodeURIComponent(p.body);
  window.open(url, '_blank', 'noopener');
  toast('已打开 Gmail 写信页');
}

async function contactQqmail() {
  const p = contactComposeParts();
  if (!p) return;
  const ok = await copyToClipboard(contactMailBody(p));
  window.open('https://mail.qq.com/', '_blank', 'noopener');
  toast(ok ? '已复制邮件内容并打开 QQ 邮箱，登录后粘贴发送' : '已打开 QQ 邮箱；复制失败，请手动复制内容');
}

async function contactCopyMessage() {
  const p = contactComposeParts();
  if (!p) return;
  const ok = await copyToClipboard(contactMailBody(p));
  toast(ok ? '已复制收件人、主题和正文' : '复制失败，请手动选择复制');
}

/* ------------------------------------------------------------------ */
/* AI 笔记：录播/录屏 → 本地转写 → 笔记 & 思维导图                     */
/* ------------------------------------------------------------------ */

function inlineMd(s) {
  return esc(s)
    .replace(/`([^`]+)`/g, '<code>$1</code>')
    .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
    .replace(/(^|[^*])\*([^*\n]+)\*/g, '$1<em>$2</em>')
    .replace(/\[([^\]]+)\]\((https?:\/\/[^)\s]+)\)/g, '<a href="$2" target="_blank" rel="noopener">$1</a>');
}

function renderMarkdownMd(md) {
  const lines = String(md || '').replace(/\r/g, '').split('\n');
  let html = '';
  let list = null;
  let inCode = false;
  let codeBuf = [];
  let para = [];
  const flushPara = () => {
    if (para.length) {
      html += `<p>${para.map(inlineMd).join('<br>')}</p>`;
      para = [];
    }
  };
  const closeList = () => {
    if (list) { html += `</${list}>`; list = null; }
  };
  for (const line of lines) {
    const t = line.trim();
    if (/^```/.test(t)) {
      flushPara(); closeList();
      if (inCode) {
        html += `<pre class="md-code"><code>${esc(codeBuf.join('\n'))}</code></pre>`;
        codeBuf = []; inCode = false;
      } else { inCode = true; }
      continue;
    }
    if (inCode) { codeBuf.push(line); continue; }
    if (!t) { flushPara(); closeList(); continue; }
    const hm = t.match(/^(#{1,4})\s+(.*)$/);
    if (hm) {
      flushPara(); closeList();
      const lvl = Math.min(4, hm[1].length);
      html += `<h${lvl}>${inlineMd(hm[2])}</h${lvl}>`;
      continue;
    }
    if (/^[-*]\s+/.test(t)) {
      flushPara();
      if (list !== 'ul') { closeList(); html += '<ul>'; list = 'ul'; }
      html += `<li>${inlineMd(t.replace(/^[-*]\s+/, ''))}</li>`;
      continue;
    }
    if (/^\d+[.、)]\s*/.test(t)) {
      flushPara();
      if (list !== 'ol') { closeList(); html += '<ol>'; list = 'ol'; }
      html += `<li>${inlineMd(t.replace(/^\d+[.、)]\s*/, ''))}</li>`;
      continue;
    }
    if (/^>\s?/.test(t)) {
      flushPara(); closeList();
      html += `<blockquote>${inlineMd(t.replace(/^>\s?/, ''))}</blockquote>`;
      continue;
    }
    if (/^\|.*\|$/.test(t)) {
      flushPara(); closeList();
      html += `<div class="md-row">${inlineMd(t)}</div>`;
      continue;
    }
    para.push(t);
  }
  flushPara(); closeList();
  if (inCode) html += `<pre class="md-code"><code>${esc(codeBuf.join('\n'))}</code></pre>`;
  return html || '<p>（空）</p>';
}

function parseMindmapText(text) {
  const raw = String(text || '').replace(/\r/g, '').split('\n');
  const nodes = [];
  for (const line of raw) {
    const t = line.trim();
    if (!t || /^```/.test(t) || /^mindmap$/i.test(t)) continue;
    let label = t;
    let m = label.match(/^root\s*\(\((.*)\)\)\s*$/);
    if (m) label = m[1];
    else {
      m = label.match(/^[A-Za-z0-9_-]+\s*(?:\[\(?|\(\(|\{|\[)(.*?)(?:\)\]?|\]\)|\}\)|\])\s*$/);
      if (m) label = m[1];
      m = label.match(/^\(\((.*)\)\)$/);
      if (m) label = m[1];
    }
    label = label.replace(/<br\s*\/?>/gi, ' · ').replace(/^["']|["']$/g, '').trim();
    const indent = (line.match(/^\s*/) || [''])[0].length;
    nodes.push({ indent, label });
  }
  if (!nodes.length) return null;
  const root = { label: '', children: [] };
  const stack = [{ indent: -1, node: root }];
  for (const { indent, label } of nodes) {
    while (stack.length > 1 && indent <= stack[stack.length - 1].indent) stack.pop();
    const node = { label, children: [] };
    stack[stack.length - 1].node.children.push(node);
    stack.push({ indent, node });
  }
  if (!root.children.length) return null;
  return root.children.length === 1 ? root.children[0] : root;
}

function renderMindmapTree(mmText) {
  const root = parseMindmapText(mmText);
  if (!root) return `<pre class="notes-code">${esc(mmText || '')}</pre>`;
  const nodeHtml = (node, depth) => {
    if (!node) return '';
    const kids = (node.children || []).map((c) => nodeHtml(c, depth + 1)).join('');
    const label = node.label ? `<span class="mm-label">${esc(node.label)}</span>` : '';
    return `<div class="mm-node mm-d${Math.min(depth, 3)}">${label}${kids ? `<div class="mm-children">${kids}</div>` : ''}</div>`;
  };
  return `<div class="mm-tree">${nodeHtml(root, 0)}</div>`;
}

function notesStatusChipsHtml() {
  const st = S.notes.status || {};
  const asr = st.faster_whisper_installed;
  const model = st.recommendedModel || 'base';
  const ai = st.aiConfigured;
  return `<div class="notes-chips">
    <span class="pill ${asr ? 'pill-green' : 'pill-gold'}">${asr ? `本地转写就绪 · faster-whisper ${esc(model)}` : '本地转写未安装（可选）'}</span>
    <span class="pill ${ai ? 'pill-green' : 'pill-gold'}">${ai ? `模型 ${esc(st.aiModel || '')}` : '模型 API 未配置'}</span>
    <a class="notes-chip-link" href="#/study">换模型 API →</a>
  </div>`;
}

function notesResultHtml() {
  const n = S.notes;
  if (n.generating) {
    return `<div class="notes-empty"><span class="spinner dark"></span><p>AI 正在整理笔记与思维导图…<br><small>通常 5–20 秒；转写原文较长时会分段处理。</small></p></div>`;
  }
  if (n.error) {
    return `<div class="error-box extra-error">${icon('book', 'ic-lg')}<p>${esc(n.error)}</p><div class="error-actions"><button class="btn btn-outline btn-sm" type="button" data-action="notes-generate">${icon('refresh', 'ic-sm')} 再试一次</button></div></div>`;
  }
  const out = n.notes;
  if (!out) {
    return `<div class="notes-empty">${icon('spark', 'ic-lg')}<p><strong>生成后，这里会出现</strong><br>课程概要 · 分节要点 · 易错点 / 考点自测 · 思维导图</p><p class="notes-empty-sub">上传老师发的录播 / 录屏，或直接在左边粘贴文稿。</p></div>`;
  }
  const mi = out.mindmap_info || {};
  const tab = n.resultTab || 'notes';
  let body = '';
  if (tab === 'notes') body = `<div class="notes-md">${renderMarkdownMd(out.markdown || '')}</div>`;
  else if (tab === 'mindmap') body = `<div class="mm-wrap">${renderMindmapTree(out.mindmap || '')}</div>`;
  else body = `<pre class="notes-code">${esc(out.mindmap || '')}</pre>`;
  return `<div class="notes-result-head">
      <div><div class="notes-result-title">${esc(out.title || n.title || '课程笔记')}</div>
      <div class="notes-result-meta">${out.model ? `模型 ${esc(out.model)}` : ''}${out.elapsed_ms ? ` · ${Math.round(out.elapsed_ms / 1000)}s` : ''}${mi.branches ? ` · ${mi.branches} 个分支` : ''}${out.truncated ? ' · 原文较长已抽样' : ''}</div></div>
      <div class="notes-result-ops">
        <button class="btn btn-outline btn-xs" type="button" data-action="notes-copy-md">${icon('copy', 'ic-sm')} 复制 Markdown</button>
        <button class="btn btn-outline btn-xs" type="button" data-action="notes-download-md">${icon('doc', 'ic-sm')} 下载 .md</button>
        ${out.mindmap ? `<button class="btn btn-outline btn-xs" type="button" data-action="notes-copy-mermaid">${icon('copy', 'ic-sm')} 复制 Mermaid</button>` : ''}
      </div>
    </div>
    <div class="notes-rtabs">
      <button class="notes-rtab${tab === 'notes' ? ' active' : ''}" type="button" data-action="notes-result-tab" data-tab="notes">📝 笔记</button>
      <button class="notes-rtab${tab === 'mindmap' ? ' active' : ''}" type="button" data-action="notes-result-tab" data-tab="mindmap">🌳 思维导图</button>
      <button class="notes-rtab${tab === 'source' ? ' active' : ''}" type="button" data-action="notes-result-tab" data-tab="source">Mermaid 源码</button>
    </div>
    <div class="notes-result-body">${body}</div>`;
}

function notesHtml() {
  const n = S.notes;
  const st = n.status || {};
  const courses = allCourses();
  const courseOpts = '<option value="">不指定课程（可选）</option>' + courses.map((c) => `<option value="${esc(c.name)}"${n.course === c.name ? ' selected' : ''}>${esc(c.name)}（${c.platform === 'zhs' ? '知到' : '学习通'}）</option>`).join('');
  const fileLabel = n.fileName || '支持 mp4 / mp3 / m4a / wav / webm / ogg / flac（≤320MB）';
  return `<section class="sub-header">
    <div class="wrap">
      ${crumbsHtml([['首页', '#/'], ['AI 笔记']])}
      <div class="sub-head-row">
        <div>
          <div class="eyebrow">LECTURE NOTES · 录播 / 录屏 → 笔记</div>
          <h1>AI 笔记</h1>
          <p class="sec-sub">上传老师发的录播 / 录屏（或粘贴文稿）→ 本机 faster-whisper 转写 → 你配置的模型整理成结构化笔记 + 思维导图。音频不上传，只在本机转写。</p>
          ${notesStatusChipsHtml()}
        </div>
      </div>
    </div>
  </section>
  <section class="section wrap notes-wrap">
    ${st.faster_whisper_installed === false ? `<div class="study-warn">${icon('flag')}<div><strong>本地语音转写未安装（可选）：</strong>默认安装为了快，只装基础依赖、不含 faster-whisper。想上传录音 / 录屏转写：双击项目文件夹里的 <strong>「安装AI笔记依赖.bat」</strong>（约 1–3 分钟，下载约 100–200MB）；不装也可以直接在下面粘贴文稿，让 AI 整理笔记和思维导图。</div></div>` : ''}
    <div class="notes-workspace">
      <div class="panel notes-card notes-left">
        <div class="notes-step">STEP 1 · 上传录播 / 录屏</div>
        <div class="notes-drop">
          <input type="file" id="notesFile" accept="audio/*,video/*,.mp4,.webm,.m4a,.mp3,.wav,.ogg,.flac,.mov,.mkv" style="display:none">
          <button class="btn btn-dark btn-sm" type="button" data-action="notes-pick">${icon('doc', 'ic-sm')} 选择音频 / 视频文件</button>
          <span class="notes-filelabel" id="notesFileLabel">${esc(fileLabel)}</span>
        </div>
        <p class="notes-hint">${icon('lock', 'ic-sm')} ${st.faster_whisper_installed === false ? '本地语音转写未安装：可先双击「安装AI笔记依赖.bat」，或直接粘贴文稿到下面。' : `转写在本地完成（faster-whisper ${esc(st.recommendedModel || 'small')}，首次加载模型约几秒）；生成的笔记会发给你在「刷课助手」配置的模型。`}</p>
        <div class="field-grid notes-fields">
          <label class="field"><span>课程（可选）</span><select id="notesCourse">${courseOpts}</select></label>
          <label class="field"><span>标题（可选）</span><input id="notesTitle" type="text" value="${esc(n.title || '')}" placeholder="例如：高等数学 · 函数的极限" autocomplete="off"></label>
        </div>
        <div class="notes-actions">
          <button class="btn btn-dark btn-sm" type="button" data-action="notes-transcribe"${n.busy === 'transcribe' ? ' disabled' : ''}>${n.busy === 'transcribe' ? '<span class="spinner" style="width:12px;height:12px;border-width:2px"></span> 正在转写…' : `${icon('play', 'ic-sm')} 上传并转写`}</button>
          <span class="notes-trstatus" id="notesTrStatus">${esc(n.trStatus || '')}</span>
        </div>
        ${n.trInfo && n.trInfo.duration ? `<div class="notes-tr-meta">音频 ${Math.round(Number(n.trInfo.duration) || 0)}s · 转写 ${Math.round((Number(n.trInfo.elapsed_ms) || 0) / 1000)}s · ${(n.trInfo.text || '').length} 字</div>` : ''}
        <div class="notes-divider"><span>或直接粘贴文稿 / 字幕</span></div>
        <textarea id="notesTranscript" class="notes-transcript" placeholder="把课程文稿、字幕、或转写后的文字粘贴到这里…">${esc(n.transcript || '')}</textarea>
        <div class="notes-actions">
          <button class="btn btn-gold" type="button" data-action="notes-generate"${n.busy === 'generate' ? ' disabled' : ''}>${n.busy === 'generate' ? 'AI 正在整理笔记…' : '用这份文稿生成笔记 & 思维导图'}</button>
          <button class="btn btn-outline btn-sm" type="button" data-action="notes-clear">清空</button>
        </div>
        <p class="notes-hint notes-hint-bottom">模型：${esc(st.aiModel || '未配置')}${st.aiConfigured ? '' : '（去「刷课助手」填 API）'} · 文稿较长时会自动分段概括，保留转写原文可对照。</p>
      </div>
      <div class="panel notes-card notes-right">
        <div class="notes-step">STEP 2 · 笔记 & 思维导图</div>
        ${notesResultHtml()}
      </div>
    </div>
  </section>`;
}

function syncNotesForm() {
  const g = (id) => { const el = document.getElementById(id); return el ? String(el.value || '') : ''; };
  S.notes.title = g('notesTitle').trim();
  S.notes.course = g('notesCourse');
  S.notes.transcript = g('notesTranscript');
}

function bindNotesPage() {
  const fi = document.getElementById('notesFile');
  if (fi) {
    fi.addEventListener('change', () => {
      const f = fi.files && fi.files[0] ? fi.files[0] : null;
      S.notes.file = f;
      S.notes.fileName = f ? f.name : '';
      S.notes.trStatus = '';
      const lbl = document.getElementById('notesFileLabel');
      if (lbl) lbl.textContent = f ? `${f.name} · ${Math.max(0.1, f.size / 1024 / 1024).toFixed(1)} MB` : '支持 mp4 / mp3 / m4a / wav / webm / ogg / flac（≤320MB）';
      if (f) {
        const ti = document.getElementById('notesTitle');
        if (ti && !ti.value.trim()) {
          const base = f.name.replace(/\.[^.]+$/, '').replace(/[_-]+/g, ' ');
          ti.value = base;
          S.notes.title = base;
        }
      }
    });
  }
}

async function renderNotesPage() {
  if (!S.notes.status) {
    try {
      const st = await api('/api/notes/status');
      if (st && st.ok) S.notes.status = st;
    } catch (e) {
      S.notes.status = { faster_whisper_installed: false, aiConfigured: false };
    }
  }
  document.getElementById('view').innerHTML = notesHtml();
  bindNotesPage();
}

async function notesTranscribe() {
  syncNotesForm();
  if (S.notes.busy) return;
  if (!S.notes.file) { toast('先点「选择音频 / 视频文件」'); return; }
  S.notes.busy = 'transcribe';
  S.notes.trStatus = '';
  S.notes.error = '';
  await renderNotesPage();
  const f = S.notes.file;
  const qs = new URLSearchParams({ filename: f.name, title: S.notes.title || '', course: S.notes.course || '' });
  try {
    const res = await fetch('/api/notes/transcribe?' + qs.toString(), {
      method: 'POST',
      headers: { 'Content-Type': 'application/octet-stream', Accept: 'application/json' },
      body: f,
    });
    let r = null;
    try { r = await res.json(); } catch (e) { r = null; }
    if (!r || !r.ok) throw new Error((r && r.error) || ('HTTP ' + res.status));
    S.notes.transcript = r.text || '';
    S.notes.trInfo = r;
    S.notes.trStatus = `转写完成 · ${r.engine || r.model || 'faster-whisper'}${r.elapsed_ms ? ' · ' + Math.round(r.elapsed_ms / 1000) + 's' : ''} · ${(r.text || '').length} 字`;
    if (!S.notes.title && r.title) S.notes.title = r.title;
    S.notes.notes = null;
    S.notes.resultTab = 'notes';
    toast('转写完成，检查一下文稿再生成笔记吧');
  } catch (e) {
    S.notes.trStatus = '转写失败：' + ((e && e.message) || e);
    toast('转写失败：' + ((e && e.message) || e));
  }
  S.notes.busy = '';
  await renderNotesPage();
}

async function notesGenerate() {
  syncNotesForm();
  if (S.notes.busy) return;
  const txt = String(S.notes.transcript || '').trim();
  if (txt.length < 10) { toast('文稿太短了：先点「上传并转写」，或粘贴一段课程文稿'); return; }
  S.notes.busy = 'generate';
  S.notes.generating = true;
  S.notes.error = '';
  await renderNotesPage();
  try {
    const r = await api('/api/notes/generate', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
      body: JSON.stringify({ transcript: txt, title: S.notes.title || '', course: S.notes.course || '' }),
    });
    if (!r || !r.ok) throw new Error((r && r.error) || '生成失败');
    S.notes.notes = r;
    S.notes.resultTab = 'notes';
    S.notes.generating = false;
    S.notes.busy = '';
    await renderNotesPage();
    toast('笔记和思维导图生成好了');
    const right = document.querySelector('.notes-right');
    if (right) right.scrollIntoView({ behavior: 'smooth', block: 'start' });
    return;
  } catch (e) {
    S.notes.error = '生成失败：' + ((e && e.message) || e);
  }
  S.notes.generating = false;
  S.notes.busy = '';
  await renderNotesPage();
}

async function notesClear() {
  S.notes.file = null;
  S.notes.fileName = '';
  S.notes.transcript = '';
  S.notes.trInfo = null;
  S.notes.trStatus = '';
  S.notes.notes = null;
  S.notes.error = '';
  S.notes.resultTab = 'notes';
  await renderNotesPage();
}

async function notesCopyMd() {
  const md = (S.notes.notes && S.notes.notes.markdown) || '';
  if (!md) return;
  const ok = await copyToClipboard(md);
  toast(ok ? '已复制 Markdown 笔记' : '复制失败，请手动复制');
}

function notesDownloadMd() {
  const out = S.notes.notes || {};
  const md = out.markdown || '';
  if (!md) return;
  const blob = new Blob([md], { type: 'text/markdown;charset=utf-8' });
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = (out.title || S.notes.title || '课程笔记').replace(/[\\/:*?"<>|]+/g, '_').slice(0, 60) + '.md';
  document.body.appendChild(a);
  a.click();
  setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 1000);
  toast('已下载 Markdown 文件');
}

async function notesCopyMermaid() {
  const mm = (S.notes.notes && S.notes.notes.mindmap) || '';
  if (!mm) return;
  const ok = await copyToClipboard(mm);
  toast(ok ? '已复制 Mermaid 思维导图源码' : '复制失败，请手动复制');
}

/* ------------------------------------------------------------------ */
/* 雨课堂（App 扫码登录 + 课程列表）                                   */
/* ------------------------------------------------------------------ */

function yktQrInnerHtml() {
  const q = (S.ykt && S.ykt.qr) || {};
  if (q.phase === 'success') {
    return `<div class="qr-box"><div class="qr-success"><span class="ok-ring">${icon('check')}</span><strong>雨课堂已连接</strong><span>正在同步课程…</span></div></div>`;
  }
  if (q.phase === 'loading' || (!q.image && q.phase !== 'error')) {
    return `<div class="qr-box"><div class="qr-cap">${icon('qr', 'ic-sm')} 雨课堂扫码登录</div><div class="qr-skeleton"><span class="spinner"></span></div><div class="qr-status">正在生成雨课堂二维码…</div></div>`;
  }
  if (q.phase === 'error') {
    const totp = q.totp ? `<p style="font-size:11.5px;color:var(--muted);line-height:1.7">雨课堂要求动态码验证 / 绑定设备，请直接到 <a href="https://hnust.yuketang.cn/web" target="_blank" rel="noopener">雨课堂官方网页</a> 完成一次登录，再回来扫码。</p>` : '';
    return `<div class="qr-box"><div class="qr-cap">${icon('qr', 'ic-sm')} 雨课堂扫码登录</div><div class="qr-error">${icon('qr', 'ic-lg')}<p>${esc(q.message || '雨课堂二维码加载失败')}</p>${totp}<button class="btn btn-dark btn-sm" type="button" data-action="ykt-qr-refresh">${icon('refresh', 'ic-sm')} 重新获取</button></div></div>`;
  }
  const expired = q.phase === 'expired';
  return `<div class="qr-box">
    <div class="qr-cap">${icon('qr', 'ic-sm')} 雨课堂扫码登录</div>
    <div class="qr-frame">
      <img class="qr-img" id="yktQrImg" src="${q.image}" alt="雨课堂登录二维码" onerror="this.parentElement.classList.add('qr-broken')">
      ${expired ? `<div class="qr-mask"><p>二维码已失效<br>正在为你刷新…</p><button class="btn btn-dark btn-sm" type="button" data-action="ykt-qr-refresh">${icon('refresh', 'ic-sm')} 立即刷新</button></div>` : ''}
    </div>
    <div class="qr-status${q.phase === 'scanned' ? ' ok' : ''}">${esc(q.mes || '请用雨课堂 App 扫一扫')}</div>
    <button class="qr-refresh" type="button" data-action="ykt-qr-refresh">${icon('refresh', 'ic-sm')} 刷新二维码</button>
  </div>`;
}

function updateYktQrDom() {
  const el = document.getElementById('yktQrArea');
  if (el) el.innerHTML = yktQrInnerHtml();
}

function clearYktTimers() {
  clearTimeout(S.ykt.timer);
  clearTimeout(S.ykt.auto);
  S.ykt.timer = null;
  S.ykt.auto = null;
}

async function startYktQr(force) {
  if (S.ykt.loggedIn || S.ykt.qrStarting) return;
  if (!force && S.ykt.qr && ['loading', 'waiting', 'scanned'].includes(S.ykt.qr.phase)) return;
  S.ykt.qrStarting = true;
  clearYktTimers();
  S.ykt.qr = { phase: 'loading', mes: '正在生成雨课堂二维码…' };
  updateYktQrDom();
  try {
    const data = await api('/api/ykt/qr/new' + (force ? '?force=1' : ''), { method: 'POST' });
    if (!data || !data.ok) throw new Error((data && data.error) || '获取雨课堂二维码失败');
    S.ykt.qr = { phase: 'waiting', id: data.id, image: data.image, mes: '请用雨课堂 App 扫一扫', errs: 0 };
    updateYktQrDom();
    scheduleYktPoll(900);
  } catch (e) {
    S.ykt.qr = { phase: 'error', message: (e && e.message) || '雨课堂二维码加载失败' };
    updateYktQrDom();
  } finally {
    S.ykt.qrStarting = false;
  }
}

function scheduleYktPoll(delay) {
  clearTimeout(S.ykt.timer);
  S.ykt.timer = setTimeout(pollYktQr, delay || 900);
}

async function pollYktQr() {
  if (S.ykt.loggedIn) return;
  const q = S.ykt.qr;
  if (!q || !q.id || !['waiting', 'scanned'].includes(q.phase)) return;
  let d = null;
  try {
    d = await api('/api/ykt/qr/status?id=' + encodeURIComponent(q.id));
  } catch (e) {
    if (S.ykt.qr !== q) return;
    q.errs = (q.errs || 0) + 1;
    if (q.errs >= 4) {
      S.ykt.qr = { phase: 'error', message: '查询雨课堂扫码状态失败：' + ((e && e.message) || '网络错误') };
      updateYktQrDom();
      return;
    }
    scheduleYktPoll(2200);
    return;
  }
  if (S.ykt.qr !== q) return;
  if (d.status === 'success') { onYktLoginSuccess(d); return; }
  if (d.status === 'expired') {
    S.ykt.qr = Object.assign({}, q, { phase: 'expired', mes: d.message || '二维码已过期，正在刷新…' });
    updateYktQrDom();
    clearTimeout(S.ykt.auto);
    S.ykt.auto = setTimeout(() => { if (!S.ykt.loggedIn && S.ykt.qr && S.ykt.qr.phase === 'expired') startYktQr(false); }, 1200);
    return;
  }
  if (d.status === 'totp') {
    S.ykt.qr = Object.assign({}, q, { phase: 'error', message: d.message || '雨课堂要求动态码验证', totp: true });
    updateYktQrDom();
    return;
  }
  if (d.status === 'error') {
    S.ykt.qr = Object.assign({}, q, { phase: 'error', message: d.message || '雨课堂登录失败，请刷新重试' });
    updateYktQrDom();
    return;
  }
  q.errs = 0;
  const phase = d.status === 'scanned' ? 'scanned' : 'waiting';
  const mes = d.message || (phase === 'scanned' ? '已扫码，请在雨课堂 App 上确认登录' : '请用雨课堂 App 扫一扫');
  if (q.phase !== phase || q.mes !== mes) { q.phase = phase; q.mes = mes; updateYktQrDom(); }
  scheduleYktPoll(phase === 'scanned' ? 500 : 400);
}

function onYktLoginSuccess(d) {
  clearYktTimers();
  S.ykt.loggedIn = true;
  S.ykt.user = d.user || S.ykt.user || { name: '雨课堂用户' };
  S.ykt.courses = d.courses || [];
  S.ykt.host = d.host || S.ykt.host || 'hnust.yuketang.cn';
  S.ykt.lastError = d.lastError || '';
  S.ykt.qr = { phase: 'success' };
  renderRoute({ scroll: false });
  const n = S.ykt.courses.length;
  if (S.ykt.lastError) toast('雨课堂已连接，但读取课程失败：' + String(S.ykt.lastError).slice(0, 60));
  else toast(`雨课堂已连接！已同步 ${n} 门雨课堂课程`);
}

async function doYktLogout() {
  if (!window.confirm('确定退出雨课堂登录吗？')) return;
  try { await api('/api/ykt/logout', { method: 'POST' }); } catch (e) { /* ignore */ }
  clearYktTimers();
  S.ykt.loggedIn = false;
  S.ykt.user = null;
  S.ykt.courses = [];
  S.ykt.host = '';
  S.ykt.lastError = '';
  S.ykt.qr = { phase: 'idle' };
  await renderRoute({ scroll: false });
  startYktQr(true);
  toast('已退出雨课堂登录');
}

async function yktRefresh() {
  try {
    const r = await api('/api/ykt/refresh', { method: 'POST' });
    if (r) {
      S.ykt.loggedIn = r.loggedIn !== false;
      S.ykt.courses = r.courses || [];
      S.ykt.lastError = r.lastError || '';
      S.ykt.host = r.host || S.ykt.host;
      if (r.user) S.ykt.user = r.user;
    }
  } catch (e) {
    S.ykt.lastError = '刷新失败：' + ((e && e.message) || e);
  }
  await renderRoute({ scroll: false });
}

function yktCourseCardHtml(c) {
  const host = S.ykt.host || 'hnust.yuketang.cn';
  const href = `https://${host}/v2/web/index`;
  const initial = esc(((c.name || '雨').trim() || '雨').slice(0, 1));
  const src = coverSrc(c);
  const meta = [c.teacher, c.school].filter(Boolean).map(esc).join(' · ') || '雨课堂课程';
  return `<a class="ykt-course" href="${esc(href)}" target="_blank" rel="noopener" title="在雨课堂官方页打开">
    <div class="ykt-cover">${src ? `<img src="${esc(src)}" alt="" loading="lazy" onerror="this.remove()">` : ''}<span class="cover-initial">${initial}</span><span class="ykt-badge">雨课堂</span></div>
    <div class="ykt-body"><h3>${esc(c.name || '未命名课程')}</h3>
      <div class="ykt-meta">${icon('user', 'ic-sm')}${meta}</div>
      ${c.className ? `<div class="ykt-class">${esc(c.className)}</div>` : ''}
      <div class="ykt-open">在雨课堂打开 ${icon('external', 'ic-sm')}</div>
    </div>
  </a>`;
}

function yktHeaderHtml() {
  return `<section class="sub-header">
    <div class="wrap">
      ${crumbsHtml([['首页', '#/'], ['雨课堂']])}
      <div class="sub-head-row">
        <div>
          <div class="eyebrow">YUKETANG · 雨课堂</div>
          <h1>雨课堂</h1>
          <p class="sec-sub">湖科大专业版 · 用雨课堂 App 扫码登录，同步你的雨课堂课程列表；回放、作业、公告请点课程卡片去雨课堂官方页。</p>
        </div>
        ${S.ykt.loggedIn ? `<div class="ykt-head-actions"><button class="btn btn-outline btn-sm" type="button" data-action="ykt-refresh">${icon('refresh', 'ic-sm')} 刷新课程</button><button class="btn btn-outline btn-sm" type="button" data-action="ykt-logout">${icon('logout', 'ic-sm')} 退出雨课堂</button></div>` : ''}
      </div>
    </div>
  </section>`;
}

function yktHtml() {
  const header = yktHeaderHtml();
  if (!S.ykt.loggedIn) {
    return `${header}
    <section class="section wrap" style="padding-top:26px;padding-bottom:76px">
      ${S.ykt.lastError ? `<div class="zhs-errorbar">${icon('message', 'ic-sm')}<span>${esc(S.ykt.lastError)}</span></div>` : ''}
      <div class="login-panel login-panel-ykt" id="yktLoginPanel">
        <div class="login-copy">
          <span class="login-tag">${icon('qr', 'ic-sm')} 雨课堂 · App 扫码登录</span>
          <h3>扫一下，把雨课堂课程也收进来。</h3>
          <p>用手机<strong>雨课堂 App</strong>扫码确认后，同步你的雨课堂在学课程列表（只读）。</p>
          <ol class="login-steps">
            <li><b>1</b> 打开手机雨课堂 App，点右上角「扫一扫」</li>
            <li><b>2</b> 扫描右侧二维码，在手机上确认登录</li>
            <li><b>3</b> 登录成功后，雨课堂课程会出现在这里</li>
          </ol>
          <p class="login-privacy">${icon('lock', 'ic-sm')} 登录态只保存在这台电脑本地（data/ykt_session.json）；如果首次扫码提示动态码验证，请先到 <a href="https://hnust.yuketang.cn/web" target="_blank" rel="noopener">雨课堂官方网页</a> 完成一次登录。</p>
        </div>
        <div class="login-qr"><div class="qr-area" id="yktQrArea">${yktQrInnerHtml()}</div></div>
      </div>
      <div class="ykt-note">${icon('book', 'ic-sm')} 雨课堂目前只接课程列表；课程回放、作业、公告等仍在雨课堂官方页面查看。雨课堂不是学校统一认证，需要单独用雨课堂 App 扫码。</div>
    </section>`;
  }
  const courses = S.ykt.courses || [];
  return `${header}
  <section class="section wrap" style="padding-top:26px;padding-bottom:76px">
    ${S.ykt.lastError ? `<div class="zhs-errorbar">${icon('message', 'ic-sm')}<span>雨课堂已连接，但课程列表没读出来：${esc(S.ykt.lastError)}</span><button class="btn btn-outline btn-xs" type="button" data-action="ykt-refresh">${icon('refresh', 'ic-sm')} 重试</button></div>` : ''}
    <div class="ykt-summary"><span class="ykt-user">${avatarHtml(S.ykt.user || { name: '雨课堂用户' }, 34)}<span><strong>${esc((S.ykt.user && S.ykt.user.name) || '雨课堂用户')}</strong><small>已连接雨课堂 · ${esc(S.ykt.host || 'hnust.yuketang.cn')} · ${courses.length} 门课程</small></span></span><span class="ykt-sum-hint">只读课程列表；学习内容请到雨课堂官方页</span></div>
    ${courses.length ? `<div class="ykt-grid">${courses.map(yktCourseCardHtml).join('')}</div>` : `<div class="filter-empty">雨课堂账号里暂时没有课程。<br>如果刚开学还没同步，可以点右上角「刷新课程」。</div>`}
    <div class="ykt-note">${icon('book', 'ic-sm')} 雨课堂目前只接课程列表；回放、作业、公告等仍在雨课堂官方页面查看。点课程卡片会在新标签打开雨课堂网页版。</div>
  </section>`;
}

async function renderYktPage() {
  const view = document.getElementById('view');
  view.innerHTML = yktHtml();
  if (!S.ykt.loggedIn) {
    if (!S.ykt.qr || !S.ykt.qr.id || ['idle', 'error', 'expired'].includes(S.ykt.qr.phase)) startYktQr(false);
  }
}

/* ------------------------------------------------------------------ */
/* 校历 · 考试倒计时 · 真题 / 练习题 / 图书馆 · 知网                    */
/* ------------------------------------------------------------------ */

const CAL_WEEKDAYS = ['周日', '周一', '周二', '周三', '周四', '周五', '周六'];
const CAL_WEEK_CN = ['', '一', '二', '三', '四', '五', '六', '七', '八', '九', '十', '十一', '十二', '十三', '十四', '十五', '十六', '十七', '十八', '十九', '二十'];

function calDate(iso) {
  const p = String(iso || '').split('-').map((x) => Number(x));
  return new Date(p[0] || 1970, (p[1] || 1) - 1, p[2] || 1);
}
function calToday() {
  const n = new Date();
  return new Date(n.getFullYear(), n.getMonth(), n.getDate());
}
function calISO(d) {
  return `${d.getFullYear()}-${pad2(d.getMonth() + 1)}-${pad2(d.getDate())}`;
}
function calAddDays(d, n) {
  return new Date(d.getFullYear(), d.getMonth(), d.getDate() + n);
}
function calDaysUntil(iso) {
  return Math.round((calDate(iso) - calToday()) / 86400000);
}
function calWeekday(iso) {
  return CAL_WEEKDAYS[calDate(iso).getDay()];
}
function calShort(iso) {
  const d = calDate(iso);
  return `${d.getMonth() + 1}月${d.getDate()}日`;
}

/* 当前处在哪个学期 / 第几周 / 是否考试周 / 假期 */
function academicStatus() {
  const today = calToday();
  const tIso = calISO(today);
  const dow = CAL_WEEKDAYS[today.getDay()];
  const sems = ACADEMIC_CALENDAR.semesters;
  for (const s of sems) {
    const pre = calDate(s.preSunday);
    const w1 = calDate(s.week1Sunday);
    const end = calAddDays(w1, s.weeks * 7 - 1);
    if (today >= w1 && today <= end) {
      const week = Math.floor((today - w1) / 604800000) + 1;
      const examOngoing = today >= calDate(s.examStart) && today <= calDate(s.examEnd);
      return {
        sem: s, phase: examOngoing ? 'exam' : 'in', week, tod: today, todayISO: tIso, dow,
        examOngoing,
        label: `第${week}周 · ${dow}`,
        text: `${s.short} · 第${week}周 ${dow}`,
      };
    }
    if (today >= pre && today < w1) {
      return {
        sem: s, phase: 'pre', week: 0, tod: today, todayISO: tIso, dow,
        label: `预备周 · ${dow}`,
        text: `${s.short} · 预备周（${calShort(s.startDate)} 开始上课）`,
      };
    }
  }
  const fall = sems[0];
  const spring = sems[1];
  const fallEnd = calAddDays(calDate(fall.week1Sunday), fall.weeks * 7 - 1);
  const fallStart = calDate(fall.startDate);
  const springPre = calDate(spring.preSunday);
  const springEnd = calAddDays(calDate(spring.week1Sunday), spring.weeks * 7 - 1);
  if (today < fallStart) {
    return {
      sem: null, phase: 'before', tod: today, todayISO: tIso, dow,
      label: '开学前', text: `距离开学还有 ${calDaysUntil(fall.startDate)} 天（${calShort(fall.startDate)} 开始上课）`,
    };
  }
  if (today > fallEnd && today < springPre) {
    return {
      sem: fall, phase: 'vacation', tod: today, todayISO: tIso, dow,
      label: fall.vacationName,
      text: `${fall.vacationName}中 · 距第二学期开学还有 ${calDaysUntil(spring.startDate)} 天`,
    };
  }
  if (today > springEnd) {
    return {
      sem: spring, phase: 'vacation', tod: today, todayISO: tIso, dow,
      label: spring.vacationName, text: `${spring.vacationName}中 · 2026–2027 学年已结束`,
    };
  }
  return { sem: null, phase: 'unknown', tod: today, todayISO: tIso, dow, label: '', text: ACADEMIC_CALENDAR.year };
}

function calendarCountdown() {
  const status = academicStatus();
  const items = EXAM_MILESTONES.map((m) => {
    const days = calDaysUntil(m.date);
    return Object.assign({}, m, { days, weekday: calWeekday(m.date), md: calShort(m.date), past: days < 0 });
  });
  const upcoming = items.filter((x) => x.days >= 0);
  const nextExam = upcoming.find((x) => x.type === 'exam') || null;
  let focus = null;
  if (status.phase === 'exam' && status.sem) {
    const s = status.sem;
    const endDays = Math.max(0, Math.round((calDate(s.examEnd) - calToday()) / 86400000));
    focus = {
      name: '期末考试周', ongoing: true, type: 'exam', emoji: '📝', days: endDays,
      date: s.examEnd, weekday: calWeekday(s.examEnd),
      note: `${s.examLabel} · ${s.vacationStart} ${s.vacationName}开始`,
    };
  } else if (nextExam && nextExam.days <= 120) {
    focus = nextExam;
  } else if (upcoming.length) {
    focus = upcoming[0];
  }
  return { status, items, upcoming, nextExam, focus, todayISO: calISO(calToday()) };
}

/* 大号倒计时文字：距离 X 还有 N 天 / 考试周进行中 N 天后结束 */
function examFocusHtml(focus) {
  if (!focus) return '<span class="ef-pre">2026–2027 学年校历节点已结束</span>';
  if (focus.ongoing) {
    return `<span class="ef-pre">期末考试周进行中 · 还剩</span><span class="ef-num">${focus.days}</span><span class="ef-unit">天结束</span><span class="ef-date">${esc(focus.date)} ${esc(focus.weekday || '')}</span>`;
  }
  return `<span class="ef-pre">距离 <strong>${esc(focus.name)}</strong> 还有</span><span class="ef-num">${focus.days}</span><span class="ef-unit">天</span><span class="ef-date">${esc(focus.date)} ${esc(focus.weekday || '')}</span>`;
}

function examMilestoneTileHtml(m) {
  return `<a class="exam-tile${m.type === 'exam' ? ' is-exam' : ''}" href="#/exam">
    <span class="et-emoji">${m.emoji}</span>
    <span class="et-info"><strong>${esc(m.name)}</strong><small>${esc(m.md)} ${esc(m.weekday)}</small></span>
    <span class="et-days">${m.days === 0 ? '<b>今天</b>' : `<b>${m.days}</b><i>天</i>`}</span>
  </a>`;
}

/* 首页的考试倒计时条 */
function examStripHtml() {
  const cd = calendarCountdown();
  if (!cd.focus) return '';
  const st = cd.status;
  const tiles = cd.upcoming.slice(0, 3).map(examMilestoneTileHtml).join('');
  return `<section class="wrap exam-strip" id="examStrip">
    <div class="exam-panel">
      <div class="exam-copy">
        <div class="eyebrow">EXAM COUNTDOWN · ${esc(ACADEMIC_CALENDAR.year)}</div>
        <div class="ef-line">${examFocusHtml(cd.focus)}</div>
        <div class="exam-status">${icon('calendar', 'ic-sm')} ${esc(st.text)}</div>
      </div>
      <div class="exam-tiles">${tiles}</div>
      <a class="btn btn-gold btn-sm exam-link" href="#/exam">学习资源 · 北大资料 ${icon('arrow', 'ic-sm')}</a>
    </div>
  </section>`;
}

/* 单周行（周日 → 周六，与原表一致） */
function calendarRowHtml(sem, week, sunday, eventMap, todayISO, activity, lastRowMonth) {
  const rowStartMonth = sunday.getMonth() + 1;
  let cells = '';
  for (let i = 0; i < 7; i++) {
    const d = calAddDays(sunday, i);
    const iso = calISO(d);
    const evs = eventMap[iso] || [];
    const dow = d.getDay();
    const showMon = d.getDate() === 1 || (i === 0 && lastRowMonth !== rowStartMonth);
    const cls = ['cal-cell', dow === 0 ? 'sun' : '', dow === 6 ? 'sat' : '', iso === todayISO ? 'today' : '', week === 0 ? 'pre' : ''].filter(Boolean).join(' ');
    cells += `<td class="${cls}" title="${iso} ${calWeekday(iso)}">
      <div class="cal-daynum">${d.getDate()}${showMon ? `<small>${d.getMonth() + 1}月</small>` : ''}</div>
      ${evs.map((e) => `<span class="cal-ev ev-${e.type}">${esc(e.name)}</span>`).join('')}
    </td>`;
  }
  const wkLabel = week === 0 ? '—' : `第${CAL_WEEK_CN[week] || week}周`;
  const act = activity ? `<span class="cal-act-tag${activity === '考试周' ? ' exam' : ' teach'}">${esc(activity)}</span>` : '';
  const isCur = week > 0 && todayISO >= calISO(sunday) && todayISO <= calISO(calAddDays(sunday, 6));
  return `<tr class="${week === 0 ? 'cal-pre-row' : ''}${isCur ? ' is-cur' : ''}">
    <th class="cal-wk" scope="row">${wkLabel}</th>
    <td class="cal-act">${act}</td>${cells}
  </tr>`;
}

function calendarSemesterHtml(sem) {
  const eventMap = {};
  (sem.events || []).forEach((e) => { (eventMap[e.date] = eventMap[e.date] || []).push(e); });
  const todayISO = calISO(calToday());
  const w1 = calDate(sem.week1Sunday);
  const pre = calDate(sem.preSunday);
  let lastRowMonth = 0;
  let rows = calendarRowHtml(sem, 0, pre, eventMap, todayISO, '', lastRowMonth);
  lastRowMonth = pre.getMonth() + 1;
  for (let w = 1; w <= sem.weeks; w++) {
    const sun = calAddDays(w1, (w - 1) * 7);
    rows += calendarRowHtml(sem, w, sun, eventMap, todayISO, (sem.activities || {})[w] || '', lastRowMonth);
    lastRowMonth = sun.getMonth() + 1;
  }
  const headCells = CAL_WEEKDAYS.map((w, i) => `<th class="${i === 0 ? 'sun' : i === 6 ? 'sat' : ''}">星期${w[1]}</th>`).join('');
  return `<div class="cal-scroll"><table class="cal-table">
    <thead><tr><th class="cal-wk">周次</th><th class="cal-act">教学活动</th>${headCells}</tr></thead>
    <tbody>${rows}</tbody>
  </table></div>`;
}

function pkuBytes(n) {
  const v = Number(n) || 0;
  if (v >= 1048576) return `${(v / 1048576).toFixed(v >= 10485760 ? 0 : 1)} MB`;
  if (v >= 1024) return `${Math.round(v / 1024)} KB`;
  return `${v} B`;
}

/* 北大资料：你给的三组 + libpku 精选（本地 resources/pku，文件链接由 /resources 提供） */
function pkuSectionHtml() {
  if (typeof PKU_GROUPS === 'undefined' || !PKU_GROUPS.length) return '';
  const allFiles = PKU_GROUPS.flatMap((g) => g.files || []);
  const totalBytes = allFiles.reduce((s, f) => s + (Number(f.size) || 0), 0);
  const localGroups = PKU_GROUPS.filter((g) => g.source === 'local');
  const libGroups = PKU_GROUPS.filter((g) => g.source !== 'local');
  const cnt = (gs) => gs.reduce((s, g) => s + (g.files || []).length, 0);
  const groups = PKU_GROUPS.map((g) => {
    const files = g.files || [];
    const gb = files.reduce((s, f) => s + (Number(f.size) || 0), 0);
    const secs = [];
    files.forEach((f) => {
      const sn = f.section || '';
      let sec = secs.find((x) => x.name === sn);
      if (!sec) { sec = { name: sn, files: [] }; secs.push(sec); }
      sec.files.push(f);
    });
    const secHtml = secs.map((s) => `${secs.length > 1 && s.name ? `<div class="pku-sec"><span>${esc(s.name)}</span><small>${s.files.length} 份</small></div>` : ''}<div class="pku-files">${s.files.map((f) => `<a class="pku-file resource-unavailable" data-resource-url="${esc(f.url)}" aria-disabled="true" target="_blank" rel="noopener" title="${esc(`${f.name}.${f.ext}`)}">
        <span class="pf-ext pf-${esc(f.ext)}">${esc(String(f.ext || 'file').toUpperCase())}</span>
        <span class="pf-name">${esc(f.name)}</span>
        <span class="pf-size">${esc(pkuBytes(f.size))}</span>
        <span class="pf-state">未检测</span>
      </a>`).join('')}</div>`).join('');
    return `<details class="pku-group"${g.defaultOpen ? ' open' : ''}>
      <summary>
        <span class="pku-gicon${g.source === 'local' ? ' local' : ''}">${g.source === 'local' ? '你' : '北'}</span>
        <span class="pku-gmain"><strong>${esc(g.title)}</strong><small><span class="pku-src">${esc(g.sourceLabel || '')}</span> · ${files.length} 份 · ${esc(pkuBytes(gb))}${g.topic ? ` · ${esc(g.topic)}` : ''}</small></span>
        <span class="pku-gtoggle"><span class="gt-open">展开</span><span class="gt-close">收起</span>${icon('chevron', 'ic-sm')}</span>
      </summary>
      <div class="pku-gbody">
        <p class="pku-gdesc">${esc(g.desc || '')}</p>
        ${secHtml}
      </div>
    </details>`;
  }).join('');
  return `<section class="section wrap exam-pku-sec" id="examPku">
    ${sectionHead('PKU MATERIALS', '北大资料 · 讲义 / 习题 / 真题', '你给的三组本地资料 + 从你 GitHub 收藏的 lib-pku/libpku 里精选下载的 CS 课程资料。点课程展开 → 点文件直接看 / 下载；本机保存，仅供个人学习。', { href: PKU_META.repo, text: 'lib-pku/libpku', external: true })}
    <div class="pku-banner">
      <div class="pku-stats">
        <div><b>${PKU_GROUPS.length}</b><span>组资料</span></div>
        <div><b>${allFiles.length}</b><span>个文件</span></div>
        <div><b>${esc(pkuBytes(totalBytes))}</b><span>目录标注总大小</span></div>
        <div><b>${localGroups.length}<small> + ${libGroups.length}</small></b><span>你给的 + libpku</span></div>
      </div>
      <div class="pku-meta">
        <p>${icon('flag', 'ic-sm')} <span><b>你给的 3 组</b>（${cnt(localGroups)} 份）+ <b>libpku 精选</b> ${libGroups.length} 组（${cnt(libGroups)} 份）。你 Star 的 lib-pku/libpku 全站约 697 MB / 960 个文件，这里只挑了 CS 相关的 14 门课；高数 / 线代 / 通选等没搬。</span></p>
        <div class="pku-links">
          <a href="${esc(PKU_META.repo)}" target="_blank" rel="noopener">lib-pku/libpku ${icon('external', 'ic-sm')}</a>
          <a href="${esc(PKU_META.site)}" target="_blank" rel="noopener">lib-pku 资料站 ${icon('external', 'ic-sm')}</a>
          <button class="pku-tool" type="button" data-action="pku-toggle-all">展开全部</button>
        </div>
      </div>
    </div>
    <div class="pku-note">${icon('lock', 'ic-sm')} 资料存在本机 <code>resources/pku/</code>（不进公开仓库；版权归原作者 / 贡献者，仅供个人学习，请勿二次分发）。PDF / 图片 / 文本直接在线预览，rar / zip / docx 等会下载。换电脑或分享仓库时这些文件不会跟着走。</div>
    <div class="resource-status" role="status"><span id="resourceStatusText">${resourceStatusHtml()}</span><button class="btn btn-outline btn-sm" type="button" data-action="resource-refresh">重新检测</button></div>
    <div class="pku-note">缺失资料请按原目录放入 <code>resources/pku/</code> 再检测；libpku 部分可通过 <a href="${esc(PKU_META.site)}" target="_blank" rel="noopener">原资料站 ↗</a> 查找，或在有权限时自行运行 <code>python tools/fetch_pku_libpku.py</code>。本地三组需自行导入，不会自动下载。</div>
    <div class="pku-groups">${groups}</div>
  </section>`;
}

/* 图书馆 · 知网 · 数据库（页面最前面；前三个是 primary 大卡，其余为小入口） */
function librarySectionHtml() {
  const primary = LIBRARY_LINKS.filter((x) => x.primary);
  const extra = LIBRARY_LINKS.filter((x) => !x.primary);
  const primaryHtml = primary.map((x) => `<a class="lib-feature lib-feature-${esc(x.key || 'item')}" href="${esc(safeUrl(x.url))}" target="_blank" rel="noopener">
      <span class="lf-ico">${esc(x.ch || x.title.slice(0, 1))}</span>
      <span class="lf-body">
        <span class="lf-top"><span class="lf-tag">${esc(x.tag || '')}</span>${icon('external', 'ic-sm')}</span>
        <strong>${esc(x.title)}</strong>
        <small>${esc(x.short || '')}</small>
        <p>${esc(x.desc || '')}</p>
        <span class="lf-cta">${esc(x.cta || '打开')} ${icon('arrow', 'ic-sm')}</span>
      </span>
    </a>`).join('');
  const extraHtml = extra.map((x) => `<a class="lib-mini" href="${esc(safeUrl(x.url))}" target="_blank" rel="noopener" title="${esc(x.desc || '')}">
      <span class="lm-ico">${esc(x.ch || '·')}</span>
      <span class="lm-txt"><strong>${esc(x.title)}</strong><small>${esc(x.tag || '')}</small></span>
      ${icon('external', 'ic-sm')}
    </a>`).join('');
  return `<section class="section wrap exam-lib-sec" id="examLibrary">
    ${sectionHead('LIBRARY & DATABASES', '图书馆 · 知网 · 数据库', '最常用的三个放最前面：图书馆官网、中国知网、数据库导航（学校已购 / 试用数据库总入口）。校内 IP 可直接访问已购数据库；校外用 CARSI（融合门户账号）或 WebVPN。', { href: 'https://lib.hnust.edu.cn/', text: '图书馆官网', external: true })}
    <div class="lib-primary-grid">${primaryHtml}</div>
    <div class="lib-more"><span class="lib-more-label">更多入口</span>${extraHtml}</div>
    <div class="lib-note">${icon('lock', 'ic-sm')} 说明：CARSI 校外访问说明来自图书馆公众号（用融合门户账号登录，20+ 数据库已开通，含知网、万方等）；知网 / 万方全文权限以图书馆当年购买为准；数据库列表与登录方式以图书馆最新通知为准。</div>
  </section>`;
}

function examPageHtml() {
  const cd = calendarCountdown();
  const st = cd.status;
  if (!S.exam.sem) S.exam.sem = st.sem ? st.sem.id : ACADEMIC_CALENDAR.semesters[0].id;
  const sem = ACADEMIC_CALENDAR.semesters.find((s) => s.id === S.exam.sem) || ACADEMIC_CALENDAR.semesters[0];
  const tabs = ACADEMIC_CALENDAR.semesters.map((s) => `<button class="cal-tab${s.id === sem.id ? ' active' : ''}" type="button" data-action="exam-sem" data-sem="${s.id}">${esc(s.short)}${st.sem && st.sem.id === s.id ? '<span>当前</span>' : ''}</button>`).join('');
  const upList = cd.upcoming.slice(0, 5).map((m) => `<a class="eo-up${m.type === 'exam' ? ' is-exam' : ''}" href="#examCalendar">
      <span class="eo-emoji">${m.emoji}</span>
      <span class="eo-upname">${esc(m.name)}</span>
      <span class="eo-update">${esc(m.md)} ${esc(m.weekday)}</span>
      <span class="eo-updays">${m.days === 0 ? '就是今天' : `还有 <b>${m.days}</b> 天`}</span>
    </a>`).join('');

  const tasks = EXAM_2026.tasks.map((t) => `<div class="paper-task">
      <div class="pt-head"><span class="pt-no">第 ${esc(t.no)} 题</span><span class="pt-title">${esc(t.title)}</span><span class="pt-score">${esc(t.score)}</span></div>
      <ul class="pt-ask">${t.ask.map((x) => `<li>${esc(x)}</li>`).join('')}</ul>
      <details class="paper-answer"><summary>${icon('book', 'ic-sm')} 参考结果 / 答题要点</summary><ul>${t.key.map((x) => `<li>${esc(x)}</li>`).join('')}</ul></details>
    </div>`).join('');

  const examLinks = (EXAM_2026.links || []).map((l) => l.url
    ? `<a class="ep-link" href="${esc(safeUrl(l.url))}" target="_blank" rel="noopener"><strong>${esc(l.label)}</strong><small>${esc(l.note || '')}</small>${icon('external', 'ic-sm')}</a>`
    : `<div class="ep-link is-local"><strong>${esc(l.label)}</strong><small>${esc(l.note || '')}</small></div>`).join('');

  const paperLinks = PAPER_LINKS.map((x) => `<a class="res-card tone-${x.tone}" href="${esc(safeUrl(x.url))}" target="_blank" rel="noopener">
      <div class="res-top"><span class="res-tag">${esc(x.tag)}</span>${icon('external', 'ic-sm')}</div>
      <strong>${esc(x.title)}</strong>
      ${x.meta ? `<small class="res-meta">${esc(x.meta)}</small>` : ''}
      <p>${esc(x.desc)}</p>
      <span class="res-open">打开资料 ${icon('arrow', 'ic-sm')}</span>
    </a>`).join('');

  const warnList = WARN_PAPERS.map((x) => `<li><a href="${esc(safeUrl(x.url))}" target="_blank" rel="noopener">${esc(x.title)} ${icon('external', 'ic-sm')}</a><p>${esc(x.desc)}</p></li>`).join('');
  const tips = PAPER_TIPS.map((x) => `<li>${esc(x)}</li>`).join('');
  const practice = EXAM_PRACTICE.map((p, i) => `<details class="quiz-item">
      <summary><span class="quiz-no">${pad2(i + 1)}</span><span class="quiz-tag">${esc(p.tag)}</span><span class="quiz-q">${esc(p.q)}</span><span class="quiz-plus">＋</span></summary>
      <div class="quiz-a"><strong>参考答案</strong><p>${esc(p.a)}</p></div>
    </details>`).join('');
  const pkuCount = (typeof PKU_GROUPS !== 'undefined') ? PKU_GROUPS.reduce((s, g) => s + (g.files || []).length, 0) : 0;

  return `<section class="sub-header exam-sub">
    <div class="wrap">
      ${crumbsHtml([['首页', '#/'], ['学习资源']])}
      <div class="sub-head-row">
        <div>
          <div class="eyebrow">LIBRARY · PKU · CALENDAR · EXAMS</div>
          <h1>学习资源</h1>
          <p class="sec-sub">图书馆 / 知网 / 数据库放在最前面；接着是北大讲义与习题（你给的三组 + libpku 精选）、2026–2027 校历与考试倒计时、GIS 实践考核真题与原创练习题。</p>
          <div class="notes-chips exam-head-chips">
            <span class="pill pill-green">${icon('calendar', 'ic-sm')} ${esc(st.text)}</span>
            <span class="pill pill-gold">图书馆 · 知网 · 数据库 / 北大资料 / 校历 / 真题</span>
          </div>
          <div class="exam-quicknav">
            <a href="#examLibrary"><b>01</b> 图书馆 · 知网 · 数据库</a>
            <a href="#examPku"><b>02</b> 北大资料${pkuCount ? ` <span>${pkuCount}</span>` : ''}</a>
            <a href="#examCalendar"><b>03</b> 校历 · 倒计时</a>
            <a href="#examPapers"><b>04</b> 真题 · 练习</a>
          </div>
        </div>
      </div>
    </div>
  </section>

  ${librarySectionHtml()}

  ${pkuSectionHtml()}

  <section class="wrap exam-overview-sec">
    <div class="exam-overview panel">
      <div class="eo-left">
        <div class="eyebrow">COUNTDOWN · ${esc(ACADEMIC_CALENDAR.year)}</div>
        <div class="eo-status">${esc(st.text)}</div>
        <div class="ef-line">${examFocusHtml(cd.focus)}</div>
        <p class="eo-note">${esc((cd.focus && cd.focus.note) || '校历节点来自学校 2026–2027 学年校历；节假日调休 / 考试安排以学校最新通知为准。')}</p>
      </div>
      <div class="eo-right">
        <div class="eo-up-title">${icon('flag', 'ic-sm')} 接下来的节点</div>
        ${upList ? `<div class="eo-up-list">${upList}</div>` : '<div class="empty-note">2026–2027 学年校历节点已结束。</div>'}
      </div>
    </div>
  </section>

  <section class="section wrap exam-cal-sec" id="examCalendar">
    ${sectionHead('ACADEMIC CALENDAR', '2026–2027 学年校历', '湖南科技大学 2026–2027 学年第一、第二学期校历（按学校发布图片逐格抄录；周次从星期日开始，和原表一致）。', { href: ACADEMIC_CALENDAR.officialUrl, text: '本科生院 · 教学周历', external: true })}
    <div class="cal-tabs" role="tablist">${tabs}</div>
    <div class="cal-card panel">
      <div class="cal-card-head">
        <div><strong>${esc(sem.name)}</strong><small>${esc(sem.note || '')}</small></div>
        <div class="cal-key">
          <span>${icon('calendar', 'ic-sm')} 第1周 ${esc(calShort(sem.week1Sunday))} – ${esc(calShort(calISO(calAddDays(calDate(sem.week1Sunday), 6))))}</span>
          <span>${icon('flag', 'ic-sm')} 考试周 ${esc(sem.examStart)} 起</span>
          <span>${icon('spark', 'ic-sm')} ${esc(sem.vacationName)} ${esc(sem.vacationStart)} 开始</span>
        </div>
      </div>
      ${calendarSemesterHtml(sem)}
      <div class="cal-legend">
        <span><i class="cal-dot d-start"></i>开始上课</span>
        <span><i class="cal-dot d-festival"></i>节假日</span>
        <span><i class="cal-dot d-teach"></i>教学礼拜</span>
        <span><i class="cal-dot d-exam"></i>考试周</span>
        <span><i class="cal-dot d-vacation"></i>假期</span>
        <span class="cal-legend-tip">${icon('calendar', 'ic-sm')} 金色描边 = 今天（${esc(cd.todayISO)}）</span>
      </div>
      <p class="cal-note">${icon('flag', 'ic-sm')} 校历来源：${esc(ACADEMIC_CALENDAR.source)}；学期起止、考试周、假期以学校 / 本科生院最新通知为准；节假日调休、期末考试具体安排请留意教务通知。</p>
    </div>
  </section>

  <section class="section wrap exam-paper-sec" id="examPapers">
    ${sectionHead('PAST PAPERS & PRACTICE', '真题 · 练习题', '先说结论：HNUST GIS 课程的官方原卷网上基本找不到公开版。这里放「本次实践考核回忆版 + 公开能查到的资料线索 + 原创练习题」，并帮你甄别哪些网传试卷别当原题。', { href: 'https://github.com/Arecanronglin/gis-practice-exam', text: 'GIS 实践考试 skill', external: true })}
    <div class="paper-finding">${icon('flag', 'ic-sm')}<div><strong>找题结论：</strong>网上没有找到湖南科技大学《GIS软件与地图制图》的官方历年原卷。能查到的只有：① 第三方文库的<b>复习资料 / 疑似往年测量学参考答案</b>；② 一批标着校名的“期末试卷”，多数看内容和模板像是 <b>AI 生成的模拟卷</b>（不建议花钱）；③ 考研 812 测绘学基础大纲 / 资料。最有用的是：<b>本次 2026-12-25 实践考核</b> + 按考点自己练（下面 12 题）。</div></div>

    <div class="exam-paper-card panel">
      <div class="ep-head">
        <div><span class="ep-badge">${esc(EXAM_2026.badge)}</span><h3>${esc(EXAM_2026.title)}</h3></div>
        <div class="ep-meta">${EXAM_2026.meta.map((x) => `<span>${esc(x)}</span>`).join('')}</div>
      </div>
      <p class="ep-intro">${esc(EXAM_2026.intro)}</p>
      <div class="ep-keynums">
        <span><b>4610 → 4525</b> 2014 投影</span>
        <span><b>18</b> 个入库要素</span>
        <span><b>1692.64 m</b> 最短路径</span>
        <span><b>7.0526 min</b> 时间成本</span>
        <span><b>17 页</b> 答题报告</span>
      </div>
      ${tasks}
      <div class="ep-links">${examLinks}</div>
      <p class="ep-remark">${icon('flag', 'ic-sm')} ${esc(EXAM_2026.remark)}</p>
    </div>

    <div class="paper-sub">
      <h3>${icon('search', 'ic-sm')} 公开能查到的真题 / 复习资料线索</h3>
      <p>都是第三方文库（需登录 / 积分 / VIP）；不是本站资料，真实性、年份、是否对应当前课程请自行核对，别盲目付费。</p>
    </div>
    <div class="res-grid">${paperLinks}</div>

    <div class="paper-warn">
      <div class="pw-head">${icon('flag', 'ic-sm')} 顺便帮你避雷：这些“期末试卷”建议别当原题</div>
      <ul>${warnList}</ul>
      <p class="pw-foot">判断方法：看有没有「出题说明 / 适用专业 / 考试时长」这类统一包装、题目是否像通用选择题拼盘、同一批文档是否模板重复 —— 这类多为 AI 生成的模拟卷；官方原卷一般不会长这样，也不会在文库卖。</p>
    </div>

    <div class="paper-sub">
      <h3>${icon('book', 'ic-sm')} 原创练习题 <small>${EXAM_PRACTICE.length} 题 · 点开看答案</small></h3>
      <p>按本次实践考核和 GIS 基础整理；先自己答，再点开参考答案。</p>
    </div>
    <div class="quiz-list">${practice}</div>

    <div class="paper-tips">
      <h4>${icon('flag', 'ic-sm')} 怎么找更多 / 怎么用这些资料</h4>
      <ol>${tips}</ol>
    </div>
  </section>`;
}

function renderExamPage() {
  const st = academicStatus();
  if (!S.exam.sem) S.exam.sem = st.sem ? st.sem.id : ACADEMIC_CALENDAR.semesters[0].id;
  document.getElementById('view').innerHTML = examPageHtml();
  const nav = document.getElementById('mainNav');
  if (nav) nav.querySelectorAll('a').forEach((a) => a.classList.toggle('active', a.dataset.nav === 'exam'));
  renderResourceStatus();
  loadResourceStatus();
}

/* ------------------------------------------------------------------ */
/* 数据加载 / 事件                                                     */
/* ------------------------------------------------------------------ */

function applyState(st) {
  S.loggedIn = !!(st && st.loggedIn);
  S.user = (st && st.user) || null;
  S.courses = (st && st.courses) || [];
  S.semester = (st && st.semester) || '';
  const z = (st && st.zhs) || {};
  S.zhs = {
    loggedIn: !!z.loggedIn,
    user: z.user || null,
    courses: z.courses || [],
    lastError: z.lastError || '',
    qr: (S.zhs && S.zhs.qr) || { phase: 'idle' },
  };
  const y = (st && st.ykt) || {};
  S.ykt = {
    loggedIn: !!y.loggedIn,
    user: y.user || null,
    courses: y.courses || [],
    host: y.host || '',
    lastError: y.lastError || '',
    qr: (S.ykt && S.ykt.qr) || { phase: 'idle' },
    qrStarting: (S.ykt && S.ykt.qrStarting) || false,
    timer: (S.ykt && S.ykt.timer) || null,
    auto: (S.ykt && S.ykt.auto) || null,
  };
}

function zhsErrorHtml() {
  if (!S.zhs.loggedIn || !S.zhs.lastError) return '';
  return `<div class="zhs-errorbar">${icon('message', 'ic-sm')}<span>知到已连接，但课程列表没读出来：${esc(S.zhs.lastError)}</span><button class="btn btn-outline btn-xs" type="button" data-action="zhs-refresh">${icon('refresh', 'ic-sm')} 重试</button></div>`;
}

async function loadHnust(force = false) {
  S.hnustLoading = true;
  try {
    const d = await api('/api/hnust' + (force ? '?force=1' : ''));
    if (d && d.ok) S.hnust = d;
  } catch (e) {
    /* 保留已有缓存 */
  }
  S.hnustLoading = false;
  if (S.route.name === 'home') {
    const section = document.getElementById('hnustHome');
    if (section) section.outerHTML = hnustHomeHtml();
  } else if (S.route.name === 'hnust') {
    await renderRoute({ scroll: false });
  }
}

document.addEventListener('click', async (ev) => {
  const trg = ev.target && ev.target.closest ? ev.target.closest('[data-action]') : null;
  if (!trg) return;
  const action = trg.getAttribute('data-action');
  if (action === 'campus-refresh') {
    if (S.hnustLoading) return;
    trg.disabled = true;
    await loadHnust(true);
  } else if (action === 'personal-toggle') {
    await mutatePersonal('/api/personal-tasks/' + encodeURIComponent(trg.dataset.id) + '/status', {
      method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({done: trg.dataset.done === 'true'})
    });
  } else if (action === 'personal-delete') {
    if (window.confirm('确定删除这条本机待办吗？')) await mutatePersonal('/api/personal-tasks/' + encodeURIComponent(trg.dataset.id), {method: 'DELETE'});
  } else if (action === 'personal-show-done') {
    Personal.showDone = !Personal.showDone;
    renderPersonal();
  } else if (action === 'personal-retry') {
    await loadPersonal(true);
  } else if (action === 'dash-filter') {
    Dashboard.filter = trg.dataset.filter;
    Dashboard.expanded = false;
    renderDashboard();
  } else if (action === 'dash-more') {
    Dashboard.expanded = !Dashboard.expanded;
    renderDashboard();
  } else if (action === 'dash-refresh') {
    await loadDashboard(true);
  } else if (action === 'resource-refresh') {
    await loadResourceStatus();
  } else if (action === 'login') {
    ev.preventDefault();
    goLogin();
  } else if (action === 'qr-refresh') {
    ev.preventDefault();
    startQr(true);
  } else if (action === 'logout') {
    ev.preventDefault();
    doLogout();
  } else if (action === 'relogin') {
    ev.preventDefault();
    doRelogin();
  } else if (action === 'zhs-qr-refresh') {
    ev.preventDefault();
    startZhsQr(true);
  } else if (action === 'zhs-logout') {
    ev.preventDefault();
    doZhsLogout();
  } else if (action === 'zhs-relogin') {
    ev.preventDefault();
    doZhsRelogin();
  } else if (action === 'zhs-refresh') {
    ev.preventDefault();
    try {
      const r = await api('/api/zhs/refresh', { method: 'POST' });
      if (r) {
        S.zhs.courses = r.courses || [];
        S.zhs.lastError = r.lastError || '';
        S.zhs.loggedIn = r.loggedIn !== false;
      }
    } catch (e) {
      S.zhs.lastError = '重试失败：' + ((e && e.message) || e);
    }
    renderHeader();
    await renderRoute({ scroll: false });
  } else if (action === 'course-filter') {
    ev.preventDefault();
    S.filter = trg.getAttribute('data-filter') || 'all';
    if (S.route.name === 'courses' && (S.route.presetCx || S.route.presetZhs)) {
      S.route = { name: 'courses' };
      try { history.replaceState(null, '', '#/courses'); } catch (e) { /* ignore */ }
    }
    document.querySelectorAll('.plat-tab').forEach((b) => b.classList.toggle('active', b.getAttribute('data-filter') === S.filter));
    renderCourseArea();
    renderHeader();
  } else if (action === 'copy-userscript') {
    ev.preventDefault();
    await copyUserscript();
  } else if (action === 'ai-save') {
    ev.preventDefault();
    await saveAiConfig(false);
    await renderStudyPage();
  } else if (action === 'ai-test') {
    ev.preventDefault();
    await testAiConnection();
  } else if (action === 'ai-send') {
    ev.preventDefault();
    await sendAiMessage();
  } else if (action === 'ai-quick') {
    ev.preventDefault();
    const ta = document.getElementById('aiQuestion');
    if (ta) {
      ta.value = trg.getAttribute('data-prompt') || '';
      ta.focus();
      ta.scrollIntoView({ behavior: 'smooth', block: 'center' });
    }
  } else if (action === 'copy-text') {
    ev.preventDefault();
    const val = trg.getAttribute('data-copy') || '';
    const label = trg.getAttribute('data-label') || '内容';
    const ok = await copyToClipboard(val);
    toast(ok ? `已复制${label}：${val}` : '复制失败，请手动选择复制');
  } else if (action === 'contact-topic') {
    ev.preventDefault();
    const t = CONTACT_TOPICS[trg.getAttribute('data-topic') || ''];
    if (t) {
      const s = document.getElementById('contactSubject');
      const b = document.getElementById('contactBody');
      if (s) s.value = t.subject;
      if (b) {
        b.value = t.body;
        b.focus();
        b.scrollIntoView({ behavior: 'smooth', block: 'center' });
      }
    }
  } else if (action === 'contact-mailto') {
    ev.preventDefault();
    await contactMailto();
  } else if (action === 'contact-gmail') {
    ev.preventDefault();
    contactGmail();
  } else if (action === 'contact-qqmail') {
    ev.preventDefault();
    await contactQqmail();
  } else if (action === 'contact-copy-message') {
    ev.preventDefault();
    await contactCopyMessage();
  } else if (action === 'detail-tab') {
    ev.preventDefault();
    const cid = trg.getAttribute('data-cid') || '';
    const clz = trg.getAttribute('data-clz') || '';
    const tab = trg.getAttribute('data-tab') || 'chapters';
    const ex = extraState(cid, clz);
    ex.tab = tab;
    renderDetailTabArea(cid, clz);
    if (tab !== 'chapters' && (!ex[tab].requested || Date.now() - (ex[tab].updatedAt || 0) >= EXTRA_TTL)) await loadExtra(cid, clz, tab);
  } else if (action === 'detail-tab-retry') {
    ev.preventDefault();
    const cid = trg.getAttribute('data-cid') || '';
    const clz = trg.getAttribute('data-clz') || '';
    const tab = trg.getAttribute('data-tab') || 'chapters';
    const ex = extraState(cid, clz);
    ex.tab = tab;
    ex[tab].requested = false;
    ex[tab].data = null;
    ex[tab].error = '';
    renderDetailTabArea(cid, clz);
    await loadExtra(cid, clz, tab, true);
  } else if (action === 'detail-refresh') {
    ev.preventDefault();
    const r = S.route;
    if (r.name === "course" && !S.demo) {
      const ex = extraState(r.courseId, r.clazzId);
      if (ex.tab === "chapters") await renderCoursePage(r.courseId, r.clazzId, true);
      else await loadExtra(r.courseId, r.clazzId, ex.tab, true);
    }
  } else if (action === 'material-folder') {
    ev.preventDefault();
    const cid = trg.getAttribute('data-cid') || '';
    const clz = trg.getAttribute('data-clz') || '';
    const id = trg.getAttribute('data-id') || '';
    const title = trg.getAttribute('data-title') || '文件夹';
    const ex = extraState(cid, clz);
    const st = ex.materials;
    st.stack = st.stack || [];
    st.stack.push({ id, title });
    st.requested = false;
    st.data = null;
    st.error = '';
    await loadExtra(cid, clz, 'materials');
  } else if (action === 'material-back') {
    ev.preventDefault();
    const cid = trg.getAttribute('data-cid') || '';
    const clz = trg.getAttribute('data-clz') || '';
    const ex = extraState(cid, clz);
    const st = ex.materials;
    if (st.stack && st.stack.length) st.stack.pop();
    st.requested = false;
    st.data = null;
    st.error = '';
    await loadExtra(cid, clz, 'materials');
  } else if (action === 'pku-toggle-all') {
    ev.preventDefault();
    const ds = [...document.querySelectorAll('.pku-group')];
    const anyClosed = ds.some((d) => !d.open);
    ds.forEach((d) => { d.open = anyClosed; });
    trg.textContent = anyClosed ? '收起全部' : '展开全部';
  } else if (action === 'exam-sem') {
    ev.preventDefault();
    S.exam.sem = trg.getAttribute('data-sem') || 'fall';
    renderExamPage();
    const calSec = document.getElementById('examCalendar');
    if (calSec) calSec.scrollIntoView({ behavior: 'smooth', block: 'start' });
  } else if (action === 'ykt-qr-refresh') {
    ev.preventDefault();
    startYktQr(true);
  } else if (action === 'ykt-logout') {
    ev.preventDefault();
    await doYktLogout();
  } else if (action === 'ykt-refresh') {
    ev.preventDefault();
    await yktRefresh();
    toast('已刷新雨课堂课程');
  } else if (action === 'hnust-connect') {
    ev.preventDefault();
    await hnustStartConnect();
  } else if (action === 'hnust-refresh') {
    ev.preventDefault();
    if (S.hnustConn.portal) S.hnustConn.portal = null;
    await hnustRefreshConnect();
    toast('已刷新校内数据');
  } else if (action === 'hnust-disconnect') {
    ev.preventDefault();
    await hnustDisconnect();
  } else if (action === 'notes-pick') {
    ev.preventDefault();
    const fi = document.getElementById('notesFile');
    if (fi) fi.click();
  } else if (action === 'notes-transcribe') {
    ev.preventDefault();
    await notesTranscribe();
  } else if (action === 'notes-generate') {
    ev.preventDefault();
    await notesGenerate();
  } else if (action === 'notes-clear') {
    ev.preventDefault();
    await notesClear();
  } else if (action === 'notes-result-tab') {
    ev.preventDefault();
    syncNotesForm();
    S.notes.resultTab = trg.getAttribute('data-tab') || 'notes';
    await renderNotesPage();
  } else if (action === 'notes-copy-md') {
    ev.preventDefault();
    await notesCopyMd();
  } else if (action === 'notes-download-md') {
    ev.preventDefault();
    notesDownloadMd();
  } else if (action === 'notes-copy-mermaid') {
    ev.preventDefault();
    await notesCopyMermaid();
  } else if (action === 'retry-detail') {
    ev.preventDefault();
    const r = S.route;
    if (r.name === 'course') {
      const key = String(r.courseId) + '_' + String(r.clazzId);
      S.detail[key] = { loading: true, data: null, error: '', needLogin: false, requested: false };
      await renderRoute({ scroll: false });
    } else if (r.name === 'zhs-course') {
      const key = String(r.zhsId);
      S.zhsDetail[key] = { loading: true, data: null, error: '', needLogin: false, requested: false };
      await renderRoute({ scroll: false });
    }
  } else if (action === 'scroll-official') {
    ev.preventDefault();
    const sec = document.querySelector('.official-sec');
    if (sec) {
      const top = sec.getBoundingClientRect().top + window.scrollY - 86;
      window.scrollTo({ top: top, behavior: 'smooth' });
    }
  } else if (action === 'reload-official') {
    ev.preventDefault();
    initOfficialFrame(true);
  }
});

function refreshVisibleData() {
  if (document.visibilityState !== 'visible' || S.demo) return;
  const r = S.route;
  if (r.name === 'home' && Date.now() - Dashboard.at >= 15000) loadDashboard(true);
  if (r.name === 'course' && S.loggedIn) {
    const ex = extraState(r.courseId, r.clazzId);
    const st = ex[ex.tab];
    if (ex.tab !== 'chapters' && !st.loading && Date.now() - (st.updatedAt || 0) >= 15000) {
      loadExtra(r.courseId, r.clazzId, ex.tab, true);
    }
  }
}
document.addEventListener('visibilitychange', refreshVisibleData);
window.addEventListener('focus', refreshVisibleData);

window.addEventListener('hashchange', () => {
  renderRoute({ scroll: true });
});

async function init() {
  let isDemo = false;
  if (new URLSearchParams(location.search).has('demo')) {
    try {
      const dd = await api('/api/demo');
      if (dd && dd.ok) {
        isDemo = true;
        S.demo = dd;
        applyState({ loggedIn: true, user: dd.user, courses: dd.courses, semester: dd.semester });
      }
    } catch (e) { /* 没有演示数据就按正常流程走 */ }
  }
  if (!isDemo) {
    try {
      const st = await api('/api/state');
      applyState(st);
    } catch (e) {
      document.getElementById('view').innerHTML = `<div class="wrap" style="padding:60px 0"><div class="panel error-box">${icon('book', 'ic-lg')}<p>连不上本地服务。请确认「启动.bat」的窗口还开着，然后刷新本页。</p></div></div>`;
      return;
    }
  }
  await renderRoute({ scroll: false });
  if (!S.loggedIn) startQr(false);
  if (!S.zhs.loggedIn) startZhsQr(false);
  loadHnust();
}

init();
