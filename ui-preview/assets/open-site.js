const view = document.documentElement.dataset.erpView;
const localFile = location.protocol === 'file:';
const origin = localFile ? window.logisticsOrigin : location.origin;
if (origin) {
  const target = new URL('/logistics', origin);
  if (view && view !== 'index') target.searchParams.set('view', view);
  location.replace(target.href);
} else {
  document.getElementById('start-site').hidden = false;
}
