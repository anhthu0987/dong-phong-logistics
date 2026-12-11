const quotesKey = 'dp_sales_quotes_v1';
const firstQuote = 'SAL-QTN-2026-00008';
const money = value => Number(value).toLocaleString('vi-VN') + ' đ';
function getQuotes() {
  const rows = JSON.parse(localStorage.getItem(quotesKey) || 'null') || [
    {id:firstQuote, customer:'Bao bì An Phú', item:'VC-BAO-BI-CARTON', qty:12, kg:20, total:600000, status:'approved'},
    {id:'SAL-QTN-2026-00009', customer:'Thương mại Minh An', item:'VC-BAO-BI-CARTON', qty:8, kg:20, total:400000, status:'ordered', order:'DP-DO-2026-00008'},
    {id:'SAL-QTN-2026-00010', customer:'Thực phẩm Xanh', item:'VC-HANG-LANH', qty:6, kg:20, total:350000, status:'pending'}
  ];
  const original = rows.find(q => q.id === firstQuote);
  if (original && demoReached('submitted')) {
    original.status = 'ordered';
    original.order = 'DP-DO-2026-00007';
  }
  return rows;
}
function saveQuotes(rows) { localStorage.setItem(quotesKey, JSON.stringify(rows)); }
function nextDocumentId(prefix, ids) {
  const max = Math.max(10,...ids.filter(Boolean).map(id => Number(id.split('-').pop())));
  return prefix + '-' + new Date().getFullYear() + '-' + String(max + 1).padStart(5,'0');
}
function orderUrl(q) { return 'orders.html?quotation=' + encodeURIComponent(q.id); }
