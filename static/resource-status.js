/* One local manifest check per visit, not 155 resource requests. */
'use strict';
let ResourceStatus = { data: null, loading: false, error: '' };

function resourceStatusHtml() {
  const d = ResourceStatus.data;
  if (ResourceStatus.loading) return '正在检测本机资料…';
  if (ResourceStatus.error) return esc(ResourceStatus.error) + '；请重新检测。';
  if (!d) return '尚未检测本机资料。';
  return `本机可用 <b>${d.available} / ${d.total}</b> 份 · 缺失 ${d.missing} 份 · 大小不符 ${d.sizeMismatch} 份 · 可用文件 ${esc(pkuBytes(d.availableBytes))}`;
}

function renderResourceStatus() {
  const label = document.getElementById('resourceStatusText');
  if (label) label.innerHTML = resourceStatusHtml();
  const button = document.querySelector('[data-action="resource-refresh"]');
  if (button) button.disabled = ResourceStatus.loading;
  const d = ResourceStatus.data;
  for (const a of document.querySelectorAll('[data-resource-url]')) {
    const status = d && d.files[a.dataset.resourceUrl];
    const available = status === 'available';
    if (available) {
      a.setAttribute('href', a.dataset.resourceUrl);
      a.removeAttribute('aria-disabled');
    } else {
      a.removeAttribute('href');
      a.setAttribute('aria-disabled', 'true');
    }
    a.classList.toggle('resource-unavailable', !available);
    const state = a.querySelector('.pf-state');
    if (state) state.textContent = available ? '本机可用' : status === 'missing' ? '未导入' :
      status === 'size_mismatch' ? '文件大小不符' : '未检测';
  }
}

async function loadResourceStatus() {
  if (ResourceStatus.loading) return;
  ResourceStatus.loading = true;
  ResourceStatus.error = '';
  ResourceStatus.data = null;
  renderResourceStatus();
  try {
    const data = await api('/api/resources/status');
    if (!data || !data.ok) throw new Error(data && data.error || '资料检测失败');
    ResourceStatus.data = data;
  } catch (e) {
    ResourceStatus.error = e.message || String(e);
  } finally {
    ResourceStatus.loading = false;
    renderResourceStatus();
  }
}
