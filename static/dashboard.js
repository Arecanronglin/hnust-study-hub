/* Read-only study dashboard. Platform coverage is explicit, no fabricated data. */
'use strict';
let Dashboard = { data: null, loading: false, error: '', at: 0, filter: 'all', expanded: false };
const DASHBOARD_TTL = 90000;

function resetDashboard() {
  Dashboard = { data: null, loading: false, error: '', at: 0, filter: 'all', expanded: false };
}

function dashboardInnerHtml() {
  const d = Dashboard.data;
  const counts = d && d.counts || {};
  const kinds = [['work', '待交作业'], ['exam', '待考考试'], ['notice', '近期未读通知']];
  const name = (primaryUser() || {}).name || '同学';
  const hour = new Date().getHours();
  const hello = hour < 6 ? '夜深了' : hour < 11 ? '早上好' : hour < 14 ? '中午好' : hour < 18 ? '下午好' : '晚上好';
  const filtered = (d && d.items || []).filter(x => Dashboard.filter === 'all' || x.kind === Dashboard.filter);
  const items = Dashboard.expanded ? filtered : filtered.slice(0, 10);
  const marks = { work: '作业', exam: '考试', notice: '通知' };
  let content;
  if (!S.loggedIn || S.demo) {
    content = '<p class="dashboard-empty">' + (S.demo ? '当前为演示模式，不读取真实账号待办。' :
      '连接学习通后查看跨课程作业、考试和近期通知。') + '</p>';
  } else if (!d && Dashboard.loading) {
    content = '<p class="dashboard-empty" role="status">正在同步课程待办…</p>';
  } else if (!d && Dashboard.error) {
    content = '<p class="dashboard-empty">读取失败，请刷新重试。</p>';
  } else if (!items.length) {
    content = '<p class="dashboard-empty">' + (d && d.partial ? '已成功读取的部分没有匹配待办，其他数据仍待确认。' :
      '已读取范围内暂无该类待办。') + '</p>';
  } else {
    content = '<div class="dashboard-items">' + items.map(it => {
      const seconds = it.remainingSeconds;
      const urgent = typeof seconds === 'number' && seconds <= 86400;
      const when = it.endTime ? '结束 ' + it.endTime : (it.countdown ? '平台剩余 ' + it.countdown :
        (it.sentAt || (it.kind === 'notice' ? '' : '截止时间未提供')));
      return `<a class="dashboard-item" href="${esc(safeUrl(it.url, 'https://i.chaoxing.com/base'))}" target="_blank" rel="noopener">
        <span class="dash-kind dash-${esc(it.kind)}">${esc(marks[it.kind] || '事项')}</span>
        <span class="dash-title"><strong>${esc(it.title)}</strong><small>${esc(it.course)} · ${esc(it.source)}</small></span>
        <span class="dash-status${urgent ? ' urgent' : ''}"><strong>${esc(it.status)}</strong><small>${esc(when)}</small></span>
        ${icon('external','ic-sm')}
      </a>`;
    }).join('') + '</div>';
  }
  const filters = [['all', '全部'], ...kinds].map(([kind, label]) =>
    `<button type="button" class="dash-filter${Dashboard.filter === kind ? ' active' : ''}" data-action="dash-filter" data-filter="${kind}" aria-pressed="${Dashboard.filter === kind}">${label}</button>`).join('');
  const sourceDetails = d && d.partial ? `<details class="dash-warning"><summary>仅部分待办读取成功，数字不代表完整总数</summary>
    ${(d.errors || []).map(e => `<p>${esc(e.course)} · ${esc(marks[e.kind] || e.kind)}：${esc(e.message)}</p>`).join('')}
    ${d.unknownStatusCount ? `<p>${Number(d.unknownStatusCount)} 条状态暂无法判断，请以官方页面为准。</p>` : ''}
    <p>部分列表可能没有完整分页或未识别到官方页面结构。</p></details>` : '';
  return `<div class="dashboard-welcome"><div><div class="eyebrow">MY STUDY SPACE · 学习工作台</div><h1>${hello}，${esc(name)}</h1><p>${esc(cnDate())} · ${esc(S.semester)}</p></div>
      <a class="btn btn-outline btn-sm" href="#/courses">我的课程 ${icon('arrow','ic-sm')}</a></div>
    <div class="dashboard-metrics">${kinds.map(([kind,label]) => `<button type="button" class="dash-metric" data-action="dash-filter" data-filter="${kind}"><strong>${d ? (d.partial ? '≥' : '') + (counts[kind] ?? 0) : '—'}</strong><span>${label}</span></button>`).join('')}</div>
    <div class="panel dashboard-panel">
      <div class="dashboard-head"><div><h2>统一待办</h2><p>按已知紧急程度排列 · 仅只读同步</p></div>
        <button type="button" class="btn btn-outline btn-sm" data-action="dash-refresh" ${!S.loggedIn || S.demo || Dashboard.loading ? 'disabled' : ''}>${icon('refresh','ic-sm')} ${Dashboard.loading ? '同步中' : '刷新'}</button></div>
      <div class="dashboard-filters">${filters}</div>
      ${Dashboard.error ? `<p class="dash-warning">${esc(Dashboard.error)}${d ? '（保留上次数据）' : ''}</p>` : ''}
      ${sourceDetails}
      ${d && d.needLogin ? '<p class="dash-warning">学习通会话可能已过期，请重新扫码。</p>' : ''}
      ${content}
      ${filtered.length > 10 ? `<button class="btn btn-outline btn-sm dash-more" type="button" data-action="dash-more">${Dashboard.expanded ? '收起' : '查看全部 ' + filtered.length + ' 条'}</button>` : ''}
      <div class="dashboard-foot"><span>${d ? '更新于 ' + esc(new Date(d.updatedAt).toLocaleString('zh-CN')) : '尚未同步'}${d && d.noticeHasMore ? ' · 通知仅最近两页' : ''}</span><span>当前覆盖学习通；<a href="#/zhs">知到</a>、<a href="#/ykt">雨课堂</a>、<a href="#/hnust">校内门户</a> 的待办尚未接入。</span></div>
    </div>`;
}

function dashboardHtml() {
  return '<section class="section wrap dashboard" id="dashboard">' + dashboardInnerHtml() + '</section>';
}

function renderDashboard() {
  const el = document.getElementById('dashboard');
  if (el && S.route.name === 'home') el.innerHTML = dashboardInnerHtml();
}

async function loadDashboard(force = false) {
  const current = Dashboard;
  if (!S.loggedIn || S.demo || current.loading || (!force && current.at && Date.now() - current.at < DASHBOARD_TTL)) return;
  current.loading = true;
  current.error = '';
  renderDashboard();
  try {
    const data = await api('/api/dashboard' + (force ? '?force=true' : ''));
    if (current !== Dashboard) return;
    if (!data || !data.ok) {
      if (data && data.needLogin) current.data = null;
      throw new Error(data && data.error || '待办读取失败');
    }
    current.data = data;
    current.at = Date.now();
  } catch (e) {
    if (current !== Dashboard) return;
    current.error = e.message || String(e);
    current.at = Date.now(); // back off on failures, manual refresh remains available
  } finally {
    if (current === Dashboard) {
      current.loading = false;
      renderDashboard();
    }
  }
}
