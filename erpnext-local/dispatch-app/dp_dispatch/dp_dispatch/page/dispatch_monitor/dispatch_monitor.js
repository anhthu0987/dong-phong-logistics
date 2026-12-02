frappe.pages['dispatch-monitor'].on_page_load = function (wrapper) {
  const page = frappe.ui.make_app_page({parent: wrapper, title: 'Giám sát điều phối', single_column: true});
  const root = $('<div style="padding:20px">').appendTo(page.main);
  $('<p class="text-muted">Các chuyến đang chạy · Cảnh báo hỗ trợ điều phối, không tự thay đổi kế hoạch.</p>').appendTo(root);
  const status = $('<div role="status" class="text-muted">').appendTo(root);
  const controls = $('<div style="display:flex;gap:12px;flex-wrap:wrap;margin:16px 0">').appendTo(root);
  const search = $('<input class="form-control" style="max-width:320px" placeholder="Tìm chuyến, xe hoặc tài xế" aria-label="Tìm chuyến, xe hoặc tài xế">').appendTo(controls);
  const filter = $('<select class="form-control" style="max-width:240px" aria-label="Lọc cảnh báo">').appendTo(controls);
  [['all','Tất cả chuyến đang chạy'],['attention','Cần chú ý'],['signal_lost','Mất tín hiệu'],['off_route','Lệch tuyến'],['long_stop','Dừng lâu']].forEach(([v,t])=>$('<option>').val(v).text(t).appendTo(filter));
  const summary = $('<p>').appendTo(root);
  const list = $('<div>').appendTo(root);
  $('<h4 style="margin-top:28px">Theo dõi xử lý cảnh báo</h4>').appendTo(root);
  $('<p class="text-muted">Lưu cả sự cố của chuyến đã hoàn tất. Đã xử lý không có nghĩa là điều kiện GPS đã hết.</p>').appendTo(root);
  const incidentFilter = $('<select class="form-control" style="max-width:240px;margin-bottom:12px" aria-label="Lọc xử lý">').appendTo(root);
  [['pending','Chưa xử lý xong'],['all','Tất cả lịch sử'],['Resolved','Đã xử lý']].forEach(([v,t])=>$('<option>').val(v).text(t).appendTo(incidentFilter));
  const incidentList=$('<div>').appendTo(root);
  let incidents=[], incidentsFailed=false;
  const incidentStatus={Open:'Chưa tiếp nhận',Acknowledged:'Đã tiếp nhận',Resolved:'Đã xử lý'};
  const escape = value=>frappe.utils.escape_html(String(value || ''));
  async function openIncident(name) {
    const {message:doc}=await frappe.call({method:'dp_dispatch.dp_tracking_and_pod.incidents.get_incident',args:{name}});
    const dialog=new frappe.ui.Dialog({title:`${doc.title} · ${doc.delivery_trip}`,size:'large',fields:[
      {fieldtype:'HTML',fieldname:'details'},
      {fieldtype:'Select',fieldname:'action',label:'Thao tác',options:doc.status==='Open' ? 'Tiếp nhận\nGhi chú' : 'Ghi chú\nĐã xử lý',hidden:doc.status==='Resolved',reqd:doc.status!=='Resolved'},
      {fieldtype:'Small Text',fieldname:'note',label:'Ghi chú xử lý',description:'Bắt buộc khi ghi chú hoặc đánh dấu đã xử lý; tối đa 4.000 ký tự.',hidden:doc.status==='Resolved'}
    ],primary_action_label:'Lưu xử lý',primary_action:async values=>{
      const action={'Tiếp nhận':'acknowledge','Ghi chú':'note','Đã xử lý':'resolve'}[values.action];
      if(action!=='acknowledge' && !values.note?.trim()) {frappe.msgprint('Vui lòng nhập ghi chú xử lý.');return;}
      dialog.get_primary_btn().prop('disabled',true);
      try {
        await frappe.call({method:'dp_dispatch.dp_tracking_and_pod.incidents.update_incident',type:'POST',args:{name,action,note:values.note || ''}});
        dialog.hide();await refresh();await openIncident(name);
      } finally {dialog.get_primary_btn().prop('disabled',false);}
    }});
    dialog.fields_dict.details.$wrapper.html(`<p>${escape(doc.description)}</p><p><b>${escape(incidentStatus[doc.status])}</b> · ${doc.condition_active ? 'Điều kiện GPS còn tồn tại' : 'Điều kiện cảnh báo đã kết thúc'}</p><p>Người tiếp nhận: ${escape(doc.assigned_to || 'Chưa có')}</p>`+
      (doc.history || []).map(e=>`<div style="border-top:1px solid var(--border-color);padding:10px 0"><b>${escape(e.action)}</b> · ${escape(e.occurred_at)} · ${escape(['Phát hiện','Điều kiện kết thúc'].includes(e.action)?'Hệ thống':e.actor)}<div style="white-space:pre-wrap">${escape(e.note)}</div></div>`).join(''));
    dialog.show();if(doc.status==='Resolved') dialog.get_primary_btn().hide();
  }
  function renderIncidents() {
    incidentList.empty();
    if(incidentsFailed) $('<p class="text-warning">').text('Chưa tải được lịch sử xử lý. Vui lòng làm mới.').appendTo(incidentList);
    const term=search.val().trim().toLocaleLowerCase(), selected=incidentFilter.val();
    const shown=incidents.filter(i=>[i.delivery_trip,i.vehicle].join(' ').toLocaleLowerCase().includes(term) &&
      (selected==='all' || (selected==='Resolved' ? i.status==='Resolved' : i.status!=='Resolved')));
    if(!shown.length && !incidentsFailed) $('<p class="text-muted">').text('Không có hồ sơ cảnh báo phù hợp.').appendTo(incidentList);
    if(incidents.length===500) $('<p class="text-muted">').text('Đang hiển thị 500 hồ sơ gần nhất; mở Lịch sử xử lý cảnh báo trong mục Điều phối để tra cứu đầy đủ.').appendTo(incidentList);
    shown.forEach(i=> {
      const card=$('<section style="border:1px solid var(--border-color);border-radius:8px;padding:12px;margin-bottom:10px">').appendTo(incidentList);
      $('<strong>').text(`${i.title} · ${i.vehicle} · ${i.delivery_trip}`).appendTo(card);
      $('<p>').text(`${incidentStatus[i.status]} · ${i.condition_active ? 'Điều kiện GPS còn tồn tại' : 'Điều kiện đã kết thúc'} · Phát hiện: ${i.detected_at}`).appendTo(card);
      $('<button class="btn btn-default btn-sm">Chi tiết / xử lý</button>').on('click',()=>openIncident(i.name)).appendTo(card);
    });
  }
  incidentFilter.on('change',renderIncidents);
  let rows = [], busy = false, failed = false, truncated = false, alive = true;
  const visible = () => alive && !document.hidden && $(wrapper).is(':visible');
  const connected = () => !!frappe.realtime.socket?.connected;
  function state(row) {
    const report = row.monitoring;
    const age = report?.checked_at ? moment(frappe.datetime.now_datetime()).diff(moment(report.checked_at), 'seconds') : Infinity;
    return {report, pending: !report || age > 45 || report.signal === 'waiting', alerts: report?.alerts || []};
  }
  function render() {
    renderIncidents();
    const attention = rows.filter(r=>{const s=state(r); return s.pending || s.alerts.length;}).length;
    status.text(failed ? 'Không tải được danh sách. Dữ liệu đang hiển thị có thể đã cũ; đang thử kết nối lại.' : connected() ? 'Trực tiếp · Socket.IO' : 'Đang kết nối lại · cập nhật dự phòng mỗi 15 giây');
    summary.text(`${rows.length} chuyến đang chạy · ${attention} chuyến cần chú ý${truncated ? ' · Chỉ hiển thị 500 chuyến gần nhất' : ''}`);
    list.empty();
    const term = search.val().trim().toLocaleLowerCase();
    const selected = filter.val();
    const shown = rows.filter(r=> {
      const s = state(r);
      return [r.name,r.vehicle,r.driver_name].join(' ').toLocaleLowerCase().includes(term) &&
        (selected === 'all' || (selected === 'attention' ? s.pending || s.alerts.length : !s.pending && s.alerts.some(a=>a.code===selected)));
    }).sort((a,b)=>Number(state(b).pending || !!state(b).alerts.length)-Number(state(a).pending || !!state(a).alerts.length));
    if (!shown.length) $('<div class="text-muted" style="padding:24px 0">').text(rows.length ? 'Không có chuyến phù hợp bộ lọc.' : 'Chưa có chuyến đang chạy. Cảnh báo sẽ xuất hiện khi chuyến bắt đầu và có dữ liệu giám sát.').appendTo(list);
    shown.forEach(row=> {
      const s=state(row), card=$('<section style="border:1px solid var(--border-color);border-radius:8px;padding:16px;margin-bottom:12px">').appendTo(list);
      $('<strong>').text(`${row.vehicle || 'Chưa có xe'} · ${row.name}`).appendTo(card);
      $('<div class="text-muted">').text(`Tài xế: ${row.driver_name || 'Chưa có thông tin'}`).appendTo(card);
      if (s.pending) $('<p class="text-warning">').text('Chưa có kết quả giám sát mới. Chưa thể kết luận tình trạng chuyến.').appendTo(card);
      else if (s.alerts.length) s.alerts.forEach(a=>$('<p class="text-warning" style="margin:8px 0">').text(a.message).appendTo(card));
      else $('<p class="text-success" style="margin:8px 0">').text('Chưa ghi nhận cảnh báo GPS.').appendTo(card);
      if (s.report?.checked_at) $('<small class="text-muted" style="display:block;margin-bottom:10px">').text(`Kiểm tra: ${s.report.checked_at}`).appendTo(card);
      $('<button class="btn btn-primary btn-sm" style="margin-right:8px">Mở bản đồ</button>').on('click',()=> {
        frappe.route_options={delivery_trip:row.name}; frappe.set_route('fleet-map');
      }).appendTo(card);
      $('<button class="btn btn-default btn-sm">Mở chuyến</button>').on('click',()=>frappe.set_route('Form','Delivery Trip',row.name)).appendTo(card);
    });
  }
  async function refresh() {
    if (busy || !visible()) return;
    busy=true;
    try {
      const {message} = await frappe.call({method:'dp_dispatch.dp_tracking_and_pod.monitor.get_dispatch_board',type:'POST'});
      const old = new Map(rows.map(r=>[r.name,r]));
      rows=(message?.trips || []).map(r=> {
        const previous=old.get(r.name)?.monitoring;
        if (previous?.checked_at && (!r.monitoring?.checked_at || previous.checked_at > r.monitoring.checked_at)) r.monitoring=previous;
        return r;
      });
      truncated=!!message?.truncated; failed=false;
      try {
        const result=await frappe.call({method:'dp_dispatch.dp_tracking_and_pod.incidents.list_incidents'});
        incidents=Array.isArray(result.message)?result.message:[];incidentsFailed=false;
      } catch (_) {incidentsFailed=true;}
    } catch (_) { failed=true; }
    finally { busy=false; if (visible()) render(); }
  }
  function onStatus(report) {
    const row=rows.find(r=>r.name===report.delivery_trip && r.vehicle===report.vehicle);
    if (!row || (row.monitoring?.checked_at && report.checked_at < row.monitoring.checked_at)) return;
    row.monitoring=report;
    if (visible()) render();
  }
  search.on('input',render); filter.on('change',render);
  page.set_primary_action('Làm mới',refresh);
  frappe.realtime.on('dp_tracking_status',onStatus);
  // Reconcile new/finished trips and renew 90s watches; GPS warnings arrive by push.
  const timer=setInterval(refresh,15000);
  const staleTimer=setInterval(()=>{if(visible()) render();},5000);
  const onVisible=()=>{if(visible()) refresh();};
  document.addEventListener('visibilitychange',onVisible);
  frappe.pages['dispatch-monitor'].on_page_show=refresh;
  $(wrapper).on('remove',()=> {
    alive=false; clearInterval(timer); clearInterval(staleTimer);
    frappe.realtime.off('dp_tracking_status',onStatus);
    document.removeEventListener('visibilitychange',onVisible);
  });
  refresh();
};
