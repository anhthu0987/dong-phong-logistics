renderLayout('sales', 'Kinh doanh / Báo giá vận chuyển', '<button class="btn btn-primary" id="new-quote">+ Tạo báo giá</button>');
const form = document.getElementById('quote-form');
const dialog = document.getElementById('quote-dialog');
const statusLabels = {approved:'Khách đã đồng ý', ordered:'Đã tạo đơn', pending:'Chờ khách duyệt'};
function action(label, handler, primary = false) {
  const button = document.createElement('button');
  button.className = 'btn btn-sm' + (primary ? ' btn-primary' : '');
  button.textContent = label;
  button.onclick = handler;
  return button;
}
const contacts = new Map([
  ['Bao bì An Phú','Nguyễn Hoài An · Đồng Khởi, Q.1'],
  ['Thương mại Minh An','Trần Minh Anh · Hẻm 179 Hai Bà Trưng'],
  ['Thực phẩm Xanh','Lê Hoàng Phúc · Khu chế xuất Tân Thuận']
]);
let currentFilter = 'all';
const filters = document.getElementById('quote-filters');
for (const [value,label] of Object.entries({all:'Tất cả',pending:'Chờ khách duyệt',approved:'Khách đã đồng ý',ordered:'Đã tạo đơn'})) {
  const button = action(label, () => { currentFilter = value; renderQtn(); });
  button.dataset.filter = value;
  button.append(document.createElement('small'));
  filters.append(button);
}
function serviceLabel(code) { return services.find(s => s.code === code)?.label || code; }
function orderLink(q) {
  const link = document.createElement('a');
  link.className = 'btn btn-sm';
  link.textContent = q.status === 'ordered' ? 'Xem đơn' : 'Tạo đơn';
  link.href = orderUrl(q);
  return link;
}
function renderQtn() {
  const body = document.getElementById('qtn-tbody');
  const term = document.getElementById('qtn-search').value.trim().toLocaleLowerCase('vi');
  const rows = getQuotes().filter(q => (q.id + ' ' + q.customer).toLocaleLowerCase('vi').includes(term));
  for (const button of filters.children) {
    const status = button.dataset.filter;
    button.lastChild.textContent = status === 'all' ? rows.length : rows.filter(q => q.status === status).length;
    button.setAttribute('aria-pressed',String(currentFilter === status));
  }
  body.replaceChildren();
  for (const q of rows.filter(q => currentFilter === 'all' || q.status === currentFilter)) {
    const row = body.insertRow();
    const code = action(q.id, () => showQuote(q.id));
    code.className = 'quote-code';
    code.dataset.quote = q.id;
    row.insertCell().append(code);
    for (const value of [q.customer,serviceLabel(q.item),q.qty + ' × ' + q.kg,money(q.total)]) row.insertCell().textContent = value;
    const badge = document.createElement('span');
    badge.className = 'badge ' + ({approved:'badge-green',pending:'badge-amber',ordered:'badge-blue'})[q.status];
    badge.textContent = statusLabels[q.status];
    row.insertCell().append(badge);
    row.insertCell().append(q.status === 'pending' ? action('Ghi nhận phản hồi', () => showQuote(q.id)) : orderLink(q));
  }
  if (!body.rows.length) {
    const cell = body.insertRow().insertCell();
    cell.colSpan = 7;
    cell.textContent = 'Không có báo giá phù hợp.';
  }
}
function showQuote(id) {
  const q = getQuotes().find(row => row.id === id);
  const drawer = document.getElementById('quote-detail');
  document.getElementById('detail-id').textContent = q.id;
  const body = document.getElementById('detail-body');
  const dl = document.createElement('dl');
  body.replaceChildren(dl);
  for (const [label,value] of [
    ['Khách hàng',q.customer],['Liên hệ',contacts.get(q.customer) || 'Chưa có thông tin'],
    ['Trạng thái',statusLabels[q.status]],['Dịch vụ',serviceLabel(q.item)],['Mã dịch vụ',q.item],
    ['Số kiện',q.qty],['Khối lượng mỗi kiện',q.kg + ' kg'],['Đơn giá mỗi kiện',money(q.total / q.qty)],
    ['Tổng cước',money(q.total)]
  ]) {
    const term = document.createElement('dt'), text = document.createElement('dd');
    term.textContent = label; text.textContent = value; dl.append(term,text);
  }
  if (q.status === 'pending') body.append(action('Ghi nhận khách đã đồng ý', () => {
    const rows = getQuotes();
    const current = rows.find(row => row.id === id);
    if (current.status === 'pending') {current.status = 'approved'; saveQuotes(rows);}
    renderQtn(); showQuote(id);
  }, true));
  else body.append(orderLink(q));
  if (!drawer.open) drawer.showModal();
}
const services = [
  {label:'Bao bì carton', code:'VC-BAO-BI-CARTON'},
  {label:'Hàng lạnh', code:'VC-HANG-LANH'}
];
function installPicker(id, getOptions) {
  const input = document.getElementById('pick-' + id);
  const menu = document.getElementById('options-' + id);
  let options = [], active = -1;
  function close() {
    menu.hidden = true;
    active = -1;
    input.setAttribute('aria-expanded','false');
    input.removeAttribute('aria-activedescendant');
  }
  function highlight(index) {
    active = index;
    Array.from(menu.children).forEach((row, i) => row.classList.toggle('highlight', i === index));
    const row = menu.children[index];
    if (row) {
      input.setAttribute('aria-activedescendant',row.id);
      row.scrollIntoView({block:'nearest'});
    }
  }
  function choose(index) {
    const choice = options[index];
    if (!choice) return;
    input.value = choice.label;
    if (id === 'service') form.elements.namedItem('item').value = choice.code;
    close();
    updateTotal();
  }
  function open(filter = '') {
    options = getOptions().filter(o => o.label.toLocaleLowerCase('vi').includes(filter.trim().toLocaleLowerCase('vi')));
    menu.replaceChildren();
    close();
    if (!options.length) return;
    options.forEach((option, i) => {
      const row = document.createElement('div');
      row.id = menu.id + '-' + i;
      row.setAttribute('role','option');
      row.setAttribute('aria-selected',String(input.value === option.label));
      const title = document.createElement('strong');
      title.textContent = option.label;
      row.append(title);
      if (option.code) {
        const code = document.createElement('small');
        code.textContent = option.code;
        row.append(code);
      }
      row.onmousedown = event => event.preventDefault();
      row.onclick = () => choose(i);
      menu.append(row);
    });
    menu.hidden = false;
    input.setAttribute('aria-expanded','true');
  }
  input.onclick = () => menu.hidden ? open() : close();
  if (!input.readOnly) input.oninput = () => open(input.value);
  input.onblur = close;
  input.onkeydown = event => {
    const key = event.key;
    if (key === 'Escape' && !menu.hidden) {
      event.preventDefault();
      event.stopPropagation();
      close();
    } else if (key === 'ArrowDown' || key === 'ArrowUp') {
      event.preventDefault();
      if (menu.hidden) open();
      if (options.length) highlight(active === -1 && key === 'ArrowUp' ? options.length - 1 : (active + (key === 'ArrowDown' ? 1 : -1) + options.length) % options.length);
    } else if ((key === 'Enter' || (key === ' ' && input.readOnly)) && (!menu.hidden || input.readOnly)) {
      event.preventDefault();
      if (menu.hidden) open();
      else if (active >= 0) choose(active);
      else close();
    }
  };
  dialog.addEventListener('close',close);
}
installPicker('customer', () => [...new Set(getQuotes().map(q => q.customer))].map(label => ({label})));
installPicker('service', () => services);
function updateTotal() {
  document.getElementById('standard-rate').hidden = form.elements.namedItem('item').value !== 'VC-BAO-BI-CARTON';
  const quantity = Number(form.elements.qty.value);
  document.getElementById('recap-service').textContent = document.getElementById('pick-service').value;
  document.getElementById('recap-qty').textContent = quantity.toLocaleString('vi-VN');
  document.getElementById('recap-weight').textContent = (quantity * Number(form.elements.kg.value)).toLocaleString('vi-VN') + ' kg';
  document.getElementById('quote-total').textContent = money(form.elements.qty.value * form.elements.rate.value);
}
document.getElementById('new-quote').onclick = () => {
  form.reset();
  updateTotal();
  dialog.showModal();
  form.elements.customer.focus();
};
form.oninput = updateTotal;
form.onsubmit = event => {
  event.preventDefault();
  const rows = getQuotes();
  const data = new FormData(form);
  const customer = data.get('customer').trim();
  if (!customer) {form.elements.customer.focus();return;}
  const q = {id:nextDocumentId('SAL-QTN', rows.map(row => row.id)), customer, item:data.get('item'), qty:Number(data.get('qty')), kg:Number(data.get('kg')), total:Number(data.get('qty')) * Number(data.get('rate')), status:'pending'};
  rows.unshift(q);
  saveQuotes(rows);
  dialog.close();
  currentFilter = 'all';
  document.getElementById('qtn-search').value = '';
  renderQtn();
  showQuote(q.id);
};
renderQtn();

