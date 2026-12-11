(function () {
  const ICONS = {
    home: '<svg width="15" height="15" fill="none" stroke="currentColor" stroke-width="1.8" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" d="M3.75 6A2.25 2.25 0 0 1 6 3.75h2.25A2.25 2.25 0 0 1 10.5 6v2.25a2.25 2.25 0 0 1-2.25 2.25H6a2.25 2.25 0 0 1-2.25-2.25V6ZM3.75 15.75A2.25 2.25 0 0 1 6 13.5h2.25a2.25 2.25 0 0 1 2.25 2.25V18a2.25 2.25 0 0 1-2.25 2.25H6A2.25 2.25 0 0 1 3.75 18v-2.25ZM13.5 6a2.25 2.25 0 0 1 2.25-2.25H18A2.25 2.25 0 0 1 20.25 6v2.25A2.25 2.25 0 0 1 18 10.5h-2.25a2.25 2.25 0 0 1-2.25-2.25V6ZM13.5 15.75a2.25 2.25 0 0 1 2.25-2.25H18a2.25 2.25 0 0 1 2.25 2.25V18A2.25 2.25 0 0 1 18 20.25h-2.25A2.25 2.25 0 0 1 13.5 18v-2.25Z"/></svg>',
    truck: '<svg width="15" height="15" fill="none" stroke="currentColor" stroke-width="1.8" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" d="M8.25 18.75a1.5 1.5 0 0 1-3 0m3 0a1.5 1.5 0 0 0-3 0m3 0h6m-9 0H3.375a1.125 1.125 0 0 1-1.125-1.125V14.25m17.25 4.5a1.5 1.5 0 0 1-3 0m3 0a1.5 1.5 0 0 0-3 0m3 0h1.125c.621 0 1.129-.504 1.09-1.124a17.902 17.902 0 0 0-3.213-9.193 2.056 2.056 0 0 0-1.58-.86H14.25M16.5 18.75h-2.25m0-11.177v-.958c0-.568-.422-1.048-.987-1.106a48.554 48.554 0 0 0-10.026 0 1.106 1.106 0 0 0-.987 1.106v7.635m12-6.677v6.677m0 4.5v-4.5m0 0h-12"/></svg>',
    box: '<svg width="15" height="15" fill="none" stroke="currentColor" stroke-width="1.8" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" d="m21 7.5-9-5.25L3 7.5m18 0-9 5.25m9-5.25v9l-9 5.25M3 7.5l9 5.25M3 7.5v9l9 5.25m0-9v9"/></svg>',
    route: '<svg width="15" height="15" fill="none" stroke="currentColor" stroke-width="1.8" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" d="M9 6.75V15m6-6v8.25m.503 3.498 4.875-2.437c.381-.19.622-.58.622-1.006V4.82c0-.836-.88-1.38-1.628-1.006l-3.869 1.934c-.317.159-.69.159-1.006 0L9.503 3.252a1.125 1.125 0 0 0-1.006 0L3.622 5.689C3.24 5.88 3 6.27 3 6.695V19.18c0 .836.88 1.38 1.628 1.006l3.869-1.934c.317-.159.69-.159 1.006 0l4.994 2.497c.317.158.69.158 1.006 0Z"/></svg>',
    alert: '<svg width="15" height="15" fill="none" stroke="currentColor" stroke-width="1.8" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" d="M12 9v3.75m-9.303 3.376c-.866 1.5.217 3.374 1.948 3.374h14.71c1.73 0 2.813-1.874 1.948-3.374L13.949 3.378c-.866-1.5-3.032-1.5-3.898 0L2.697 16.126ZM12 15.75h.007v.008H12v-.008Z"/></svg>',
    mapPin: '<svg width="15" height="15" fill="none" stroke="currentColor" stroke-width="1.8" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" d="M15 10.5a3 3 0 1 1-6 0 3 3 0 0 1 6 0Z"/><path stroke-linecap="round" stroke-linejoin="round" d="M19.5 10.5c0 7.142-7.5 11.25-7.5 11.25S4.5 17.642 4.5 10.5a7.5 7.5 0 1 1 15 0Z"/></svg>',
    doc: '<svg width="15" height="15" fill="none" stroke="currentColor" stroke-width="1.8" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" d="M19.5 14.25v-2.625a3.375 3.375 0 0 0-3.375-3.375h-1.5A1.125 1.125 0 0 1 13.5 7.125v-1.5a3.375 3.375 0 0 0-3.375-3.375H8.25m0 12.75h7.5m-7.5 3H12M10.5 2.25H5.625c-.621 0-1.125.504-1.125 1.125v17.25c0 .621.504 1.125 1.125 1.125h12.75c.621 0 1.125-.504 1.125-1.125V11.25a9 9 0 0 0-9-9Z"/></svg>',
    wallet: '<svg width="15" height="15" fill="none" stroke="currentColor" stroke-width="1.8" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" d="M2.25 18.75a60.07 60.07 0 0 1 15.797 2.101c.727.198 1.453-.342 1.453-1.096V18.75M3.75 4.5v.75A.75.75 0 0 1 3 6h-.75m0 0v-.375c0-.621.504-1.125 1.125-1.125H20.25M2.25 6v9m18-10.5v.75c0 .414.336.75.75.75h.75m-1.5-1.5h.375c.621 0 1.125.504 1.125 1.125v9.75c0 .621-.504 1.125-1.125 1.125h-.375m1.5-1.5H21a.75.75 0 0 0-.75.75v.75m0 0H3.75m0 0h-.375a1.125 1.125 0 0 1-1.125-1.125V15m1.5 1.5v-.75A.75.75 0 0 0 3 15h-.75M15 10.5a3 3 0 1 1-6 0 3 3 0 0 1 6 0Zm3 0h.008v.008H18V10.5Zm-12 0h.008v.008H6V10.5Z"/></svg>',
    phone: '<svg width="15" height="15" fill="none" stroke="currentColor" stroke-width="1.8" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" d="M10.5 1.5H8.25A2.25 2.25 0 0 0 6 3.75v16.5a2.25 2.25 0 0 0 2.25 2.25h7.5A2.25 2.25 0 0 0 18 20.25V3.75a2.25 2.25 0 0 0-2.25-2.25H13.5m-3 0V3h3V1.5m-3 0h3m-3 18.75h3"/></svg>'
  };

  window.DP_TRUCK_SVG = function (tint) {
    const c = tint || '#16a34a';
    return `<svg viewBox="0 0 180 76" style="width:140px;height:62px;display:block;">
      <rect x="6" y="10" width="102" height="44" rx="4" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1.5"/>
      <rect x="11" y="15" width="92" height="34" rx="2" fill="${c}" opacity="0.1"/>
      <path d="M 110 22 L 142 22 L 158 38 L 158 54 L 110 54 Z" fill="#ffffff" stroke="#94a3b8" stroke-width="1.5"/>
      <path d="M 116 27 L 138 27 L 149 38 L 116 38 Z" fill="#e0f2fe" stroke="#93c5fd" stroke-width="1"/>
      <rect x="4" y="53" width="156" height="4" rx="2" fill="#475569"/>
      <circle cx="32" cy="60" r="9" fill="#1e293b"/><circle cx="32" cy="60" r="4" fill="#cbd5e1"/>
      <circle cx="88" cy="60" r="9" fill="#1e293b"/><circle cx="88" cy="60" r="4" fill="#cbd5e1"/>
      <circle cx="136" cy="60" r="9" fill="#1e293b"/><circle cx="136" cy="60" r="4" fill="#cbd5e1"/>
    </svg>`;
  };

  const NAV = [
    {
      label: 'ĐIỀU HÀNH',
      items: [
        { id: 'index', href: 'index.html', label: 'Tổng quan', icon: 'home' },
        { id: 'fleet', href: 'fleet.html', label: 'Đội xe', icon: 'truck', pill: '6' },
        { id: 'orders', href: 'orders.html', label: 'Tạo đơn vận chuyển', icon: 'box', pill: 'DO' },
        { id: 'planning', href: 'planning.html', label: 'Xếp tải & Tuyến VRP', icon: 'route' },
        { id: 'monitor', href: 'monitor.html', label: 'Giám sát & Cảnh báo', icon: 'alert', pill: '2' },
        { id: 'tracking', href: 'tracking.html', label: 'Bản đồ GPS & ePOD', icon: 'mapPin' }
      ]
    },
    {
      label: 'NGHIỆP VỤ & TÀI XẾ',
      items: [
        { id: 'sales', href: 'sales.html', label: 'Khách hàng & Báo giá', icon: 'doc' },
        { id: 'accounts', href: 'accounts.html', label: 'Kế toán & Đối soát', icon: 'wallet' },
      ]
    }
  ];
  const ALL_NAV = NAV.flatMap(g => g.items);

  window.showToast = function (msg) {
    let t = document.getElementById('dp-toast');
    if (!t) { t = document.createElement('div'); t.id = 'dp-toast'; t.className = 'toast'; document.body.appendChild(t); }
    t.innerHTML = `<span style="width:7px;height:7px;border-radius:50%;background:#22c55e;"></span><span>${msg}</span>`;
    t.classList.add('show');
    clearTimeout(window.__toastTimer);
    window.__toastTimer = setTimeout(() => t.classList.remove('show'), 2500);
  };

  window.renderLayout = function (activeId, title, actionsHtml, railMode) {
    const user = portalUser();
    if (!user) return;
    const groups = NAV.map(group => ({...group, items:group.items.filter(item => portalAllows(item.href))})).filter(group => group.items.length);
    const sidebar = document.getElementById('app-sidebar');
    if (sidebar) {
      sidebar.innerHTML = `
        <div class="brand">
          <div class="brand-logo">${ICONS.truck}</div>
          <span class="brand-text brand-title">Đông Phong</span>
          <button type="button" class="sidebar-toggle" aria-controls="sidebar-menu"><svg aria-hidden="true" width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6"><rect x="3" y="4" width="18" height="16" rx="3"/><path d="M9 4v16"/></svg></button>
        </div>
        <div class="nav-search"><input type="search" class="input" aria-label="Tìm chức năng" placeholder="Tìm chức năng…" id="menu-search"></div>
        <div class="nav-section" id="sidebar-menu">
          ${groups.map(g => `
            <div class="nav-label">${g.label}</div>
            ${g.items.map(i => `
              <a href="${i.href}" class="nav-item ${i.id === activeId ? 'active' : ''}" title="${i.label}">
                <span class="nav-item-left">${ICONS[i.icon]}<span class="nav-text">${i.label}</span></span>
                ${i.pill ? `<span class="nav-pill">${i.pill}</span>` : ''}
              </a>
            `).join('')}
          `).join('')}
        </div>
      `;
      const toggle = sidebar.querySelector('.sidebar-toggle');
      function setCollapsed(collapsed) {
        sidebar.classList.toggle('rail', collapsed);
        toggle.setAttribute('aria-expanded', String(!collapsed));
        toggle.title = collapsed ? 'Mở rộng thanh điều hướng' : 'Thu gọn thanh điều hướng';
        toggle.setAttribute('aria-label', toggle.title);
      }
      const preference = localStorage.getItem('dp_sidebar');
      setCollapsed(preference === null ? Boolean(railMode) : preference === 'collapsed');
      toggle.onclick = () => {
        const collapsed = !sidebar.classList.contains('rail');
        setCollapsed(collapsed);
        localStorage.setItem('dp_sidebar', collapsed ? 'collapsed' : 'expanded');
      };
    }

    const menuSearch = document.getElementById('menu-search');
    if (menuSearch) menuSearch.oninput = () => {
      const term = menuSearch.value.trim().toLocaleLowerCase('vi');
      sidebar.querySelectorAll('a.nav-item').forEach(item => {
        item.style.display = item.textContent.toLocaleLowerCase('vi').includes(term) ? '' : 'none';
      });
    };
    const mobileNav = document.getElementById('app-mobile-nav');
    if (mobileNav) {
      mobileNav.innerHTML = ALL_NAV.filter(i => portalAllows(i.href)).map(i => `<a href="${i.href}" class="${i.id === activeId ? 'active' : ''}">${i.label}</a>`).join('');
    }

    const topbar = document.getElementById('app-topbar');
    if (topbar) {
      topbar.innerHTML = `
        <h1>${title}</h1>
        <div class="topbar-actions">
          <time class="toolbar-date">${new Intl.DateTimeFormat("vi-VN", {dateStyle:"medium"}).format(new Date())}</time>
          ${actionsHtml || ''}

        </div>
      `;
    }
  };

})();

// Each stage represents one committed action in the local demonstration.
const demoStages = ['quotation', 'submitted', 'ready', 'released', 'started', 'delivered', 'requested', 'completed'];
const demoKey = 'dp_preview_transport_v1';
function demoStage() {
  return localStorage.getItem(demoKey) || 'quotation';
}
function demoReached(stage) {
  return demoStages.indexOf(demoStage()) >= demoStages.indexOf(stage);
}
function advanceDemo(stage) {
  if (demoStages.indexOf(stage) !== demoStages.indexOf(demoStage()) + 1) return false;
  localStorage.setItem(demoKey, stage);
  return true;
}
window.addEventListener('pageshow', event => { if (event.persisted) location.reload(); });
window.addEventListener('storage', event => { if (event.key === demoKey) location.reload(); });
