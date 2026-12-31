/* Local personal plans work without any platform login. No data leaves this machine. */
'use strict';
const Personal = { items: null, loading: false, busy: false, error: '', showDone: false, draft: '', due: '' };

function personalHtml() {
  const all = Personal.items || [];
  const pending = all.filter(it => !it.done).sort((a, b) => (a.due || '9999').localeCompare(b.due || '9999'));
  const done = all.filter(it => it.done);
  const shown = Personal.showDone ? pending.concat(done) : pending;
  return `<div class="panel personal-panel" id="personalPanel">
    <div class="dashboard-head"><div><h2>我的计划</h2><p>随手记录个人待办，考试、复习与生活事项都能用。仅保存在本机。</p></div>
      <span class="personal-count">${Personal.items ? pending.length + ' 项待完成' : '—'}</span></div>
    <form class="personal-form" id="personalForm">
      <label><span>事项</span><input id="personalTitle" type="text" required maxlength="120" value="${esc(Personal.draft)}" placeholder="例如：今晚复习高数第一章"></label>
      <label><span>截止时间（选填）</span><input id="personalDue" type="datetime-local" value="${esc(Personal.due)}"></label>
      <button class="btn btn-dark btn-sm" type="submit" ${Personal.busy || Personal.loading ? 'disabled' : ''}>添加待办</button>
    </form>
    ${Personal.error ? `<p class="dash-warning" role="alert">${esc(Personal.error)} <button type="button" class="dash-filter" data-action="personal-retry">重试</button></p>` : ''}
    ${Personal.loading && !Personal.items ? '<p class="dashboard-empty">正在读取本机计划…</p>' :
      shown.length ? `<div class="personal-list">${shown.map(it => {
        const overdue = !it.done && it.due && new Date(it.due).getTime() < Date.now();
        return `<div class="personal-row${it.done ? ' completed' : ''}">
          <button type="button" class="personal-check" data-action="personal-toggle" data-id="${esc(it.id)}" data-done="${!it.done}" aria-label="${it.done ? '恢复未完成' : '标记完成'}：${esc(it.title)}" ${Personal.busy ? 'disabled' : ''}>${it.done ? icon('check','ic-sm') : ''}</button>
          <div class="personal-title"><strong>${esc(it.title)}</strong>${it.due ? `<small class="${overdue ? 'overdue' : ''}">${overdue ? '已逾期 · ' : '截止 '}${esc(it.due.replace('T',' '))}</small>` : ''}</div>
          <button type="button" class="btn btn-outline btn-xs" data-action="personal-delete" data-id="${esc(it.id)}" aria-label="删除 ${esc(it.title)}" ${Personal.busy ? 'disabled' : ''}>删除</button></div>`;
      }).join('')}</div>` : '<p class="dashboard-empty">还没有未完成的个人待办。</p>'}
      ${done.length ? `<button type="button" class="dash-filter" data-action="personal-show-done">${Personal.showDone ? '隐藏' : '显示'}已完成 (${done.length})</button>` : ''}
    </div>`;
}

function renderPersonal() {
  const el = document.getElementById('personalPanel');
  if (el && S.route.name === 'home') el.outerHTML = personalHtml();
}

async function loadPersonal(force = false) {
  if (S.demo || Personal.loading || (!force && Personal.items)) return;
  Personal.loading = true;
  Personal.error = '';
  renderPersonal();
  try {
    const result = await api('/api/personal-tasks');
    if (!result || !result.ok) throw new Error(result && result.error || '读取本机待办失败');
    Personal.items = result.items || [];
  } catch (e) {
    Personal.error = e.message || String(e);
  } finally {
    Personal.loading = false;
    renderPersonal();
  }
}

async function mutatePersonal(path, opts, clearDraft = false) {
  if (Personal.busy || S.demo) return;
  Personal.busy = true;
  Personal.error = '';
  renderPersonal();
  try {
    const result = await api(path, opts);
    if (!result || !result.ok) throw new Error(result && result.error || '保存失败');
    if (clearDraft) { Personal.draft = ''; Personal.due = ''; }
    await loadPersonal(true);
  } catch (e) {
    Personal.error = e.message || String(e);
  } finally {
    Personal.busy = false;
    renderPersonal();
  }
}

document.addEventListener('input', ev => {
  if (ev.target.id === 'personalTitle') Personal.draft = ev.target.value;
  if (ev.target.id === 'personalDue') Personal.due = ev.target.value;
});
document.addEventListener('submit', ev => {
  if (ev.target.id !== 'personalForm') return;
  ev.preventDefault();
  mutatePersonal('/api/personal-tasks', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({title: Personal.draft, due: Personal.due})}, true);
});
