const portalBase = new URL('../', document.currentScript.src);
const portalRoles = {
  sales: {label:'Kinh doanh', pages:['sales.html','orders.html']},
  dispatch: {label:'Điều phối', pages:['index.html','fleet.html','planning.html','monitor.html','tracking.html']},
  driver: {label:'Tài xế', pages:['mobile/index.html']},
  accounting: {label:'Kế toán', pages:['accounts.html']},
  admin: {label:'Quản trị', pages:['index.html','sales.html','orders.html','fleet.html','planning.html','monitor.html','tracking.html','accounts.html','mobile/index.html']}
};
const portalPage = location.pathname.slice(portalBase.pathname.length) || 'index.html';
const viewKey = 'dp_preview_view';
function portalUser() {
  const saved = sessionStorage.getItem(viewKey);
  return {role:Object.hasOwn(portalRoles,saved) ? saved : 'admin'};
}
function portalAllows(page) {
  const role = portalUser().role;
  return role === 'admin' || portalRoles[role].pages.includes(page);
}
function enforceView() {
  if (portalPage === 'login.html' || portalAllows(portalPage)) return;
  document.documentElement.style.visibility = 'hidden';
  location.replace(new URL(portalRoles[portalUser().role].pages[0],portalBase).href);
}
enforceView();
window.addEventListener('pageshow', event => {if (event.persisted) location.reload();});
function switchView(role) {
  if (!portalRoles[role]) return;
  sessionStorage.setItem(viewKey,role);
  location.assign(new URL(portalRoles[role].pages[0],portalBase).href);
}
function mountViewPicker(host) {
  const label = document.createElement('label');
  label.className = 'view-picker';
  label.append('Xem giao diện');
  const select = document.createElement('select');
  select.className = 'select';
  for (const [id,role] of Object.entries(portalRoles)) select.add(new Option(role.label,id));
  if (portalPage === 'login.html') select.add(new Option('Đăng nhập / Đăng ký','login'));
  select.value = portalPage === 'login.html' ? 'login' : portalUser().role;
  select.onchange = () => switchView(select.value);
  label.append(select);
  host.append(label);
}
document.addEventListener('DOMContentLoaded', () => {
  const host = document.querySelector('.topbar-actions, .mobile-heading, .auth-card');
  if (host) mountViewPicker(host);
  if (portalPage === 'mobile/index.html' && portalUser().role === 'admin') {
    const back = document.createElement('a');
    back.className = 'btn btn-sm';
    back.href = '../index.html';
    back.textContent = 'Về tổng quan';
    host.append(back);
  }
  if (portalUser().role === 'admin') return;
  const pages = new Set(portalRoles.admin.pages);
  function checkLink(link) {
    const url = new URL(link.href);
    if (!url.href.startsWith(portalBase.href)) return;
    const page = url.pathname.slice(portalBase.pathname.length);
    link.classList.toggle('outside-role',pages.has(page) && !portalAllows(page));
  }
  document.querySelectorAll('a[href]').forEach(checkLink);
  new MutationObserver(changes => {
    for (const change of changes) {
      if (change.type === 'attributes' && change.target.matches('a[href]')) checkLink(change.target);
      for (const node of change.addedNodes) {
        if (node.matches?.('a[href]')) checkLink(node);
        node.querySelectorAll?.('a[href]').forEach(checkLink);
      }
    }
  }).observe(document.body,{subtree:true,childList:true,attributes:true,attributeFilter:['href']});
});
