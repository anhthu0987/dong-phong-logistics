const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const source=fs.readFileSync(require('node:path').join(__dirname,'../dp_dispatch/dp_dispatch/page/dispatch_monitor/dispatch_monitor.js'),'utf8');
let nodes=[], response, method, routes=[], now=100000, incidentRows=[], incidentDoc, dialogOptions, updates=[];
class Element {
  constructor(html=''){this.html=html;this.value='';this.children=[];this.events={};nodes.push(this);}
  appendTo(parent){parent.children.push(this);return this;}
  text(text){this.label=text;return this;}
  val(value){if(value===undefined)return this.value;this.value=value;return this;}
  on(event,callback){this.events[event]=callback;return this;}
  empty(){this.children=[];return this;}
  is(){return true;}
  html(value){this.content=value;return this;}
  prop(){return this;}
  hide(){return this;}
}
const wrapper=new Element(), main=new Element(), callbacks={};
const c={console,Map,Infinity,Number,moment:value=>({diff:other=>(Number(value)-other.value)/1000,value:Number(value)}),
  document:{hidden:false,addEventListener(){},removeEventListener(){}},setInterval(){},clearInterval(){},
  $:value=>value instanceof Element ? value : new Element(value),
  frappe:{pages:{'dispatch-monitor':{}},ui:{make_app_page:()=>({main,set_primary_action(){}})},
    utils:{escape_html:value=>value.replaceAll('<','&lt;').replaceAll('>','&gt;')},msgprint(){},
    datetime:{now_datetime:()=>now},call:async options=>{
      if(options.method.endsWith('list_incidents'))return {message:incidentRows};
      if(options.method.endsWith('get_incident'))return {message:incidentDoc};
      if(options.method.endsWith('update_incident')){updates.push(options.args);incidentDoc.status='Acknowledged';return {message:incidentDoc};}
      method=options.method;return {message:response};},
    realtime:{socket:{connected:true},on:(event,cb)=>callbacks[event]=cb,off(){}},set_route:(...args)=>routes.push(args)}};
const trip=(name,alerts=[],checked_at=now)=>({name,vehicle:'43C-123.45',driver_name:'Trần Quang Minh',monitoring:{checked_at,signal:'fresh',alerts}});
response={trips:[trip('T1',[{code:'signal_lost',message:'Không nhận tọa độ mới'}]),trip('T2')]};
vm.runInNewContext(source,c); c.frappe.pages['dispatch-monitor'].on_page_load(wrapper);
const tick=()=>new Promise(resolve=>setImmediate(resolve));
const labels=()=>{const out=[];function walk(n){if(n.label)out.push(n.label);n.children.forEach(walk);}walk(main);return out.join('|');};
(async()=>{
  await tick();assert.match(method,/get_dispatch_board/);
  const filter=nodes.find(n=>n.html.includes('<select'));
  filter.val('all');filter.events.change();assert.match(labels(),/Không nhận tọa độ mới/);
  callbacks.dp_tracking_status({delivery_trip:'T1',vehicle:'other',checked_at:now+1,alerts:[]});assert.match(labels(),/Không nhận tọa độ mới/);
  callbacks.dp_tracking_status({delivery_trip:'T1',vehicle:'43C-123.45',checked_at:now-1,alerts:[]});assert.match(labels(),/Không nhận tọa độ mới/);
  callbacks.dp_tracking_status({delivery_trip:'T1',vehicle:'43C-123.45',checked_at:now+1,signal:'fresh',alerts:[]});assert.doesNotMatch(labels(),/Không nhận tọa độ mới/);
  filter.val('signal_lost');filter.events.change();assert.match(labels(),/Không có chuyến phù hợp/);
  now+=60000;filter.val('attention');filter.events.change();assert.match(labels(),/Chưa có kết quả giám sát mới/);
  assert.doesNotMatch(labels(),/Chưa ghi nhận cảnh báo/);
  const buttons=[];function walk(n){if(n.html.includes('Mở bản đồ'))buttons.push(n);n.children.forEach(walk);}walk(main);
  buttons[0].events.click();assert.equal(c.frappe.route_options.delivery_trip,'T1');assert.equal(routes[0][0],'fleet-map');
  response={trips:[]};await c.frappe.pages['dispatch-monitor'].on_page_show();assert.match(labels(),/Chưa có chuyến đang chạy/);
  let details;
  c.frappe.ui.Dialog=class {
    constructor(options){dialogOptions=options;details={html(value){this.content=value;}};this.fields_dict={details:{$wrapper:details}};}
    show(){} hide(){} get_primary_btn(){return {prop(){},hide(){}};}
  };
  incidentDoc={name:'I1',title:'Mất tín hiệu',delivery_trip:'T1',status:'Open',condition_active:1,description:'Vị trí cuối',history:[{action:'Ghi chú',note:'<script>alert(1)</script>'}]};
  incidentRows=[incidentDoc];await c.frappe.pages['dispatch-monitor'].on_page_show();
  const incidentButton=nodes.filter(n=>n.html.includes?.('Chi tiết / xử lý')).at(-1);
  await incidentButton.events.click();assert.match(details.content,/&lt;script&gt;/);assert.doesNotMatch(details.content,/<script>/);
  await dialogOptions.primary_action({action:'Ghi chú',note:' '});assert.equal(updates.length,0);
  await dialogOptions.primary_action({action:'Tiếp nhận',note:'Đã gọi tài xế'});assert.equal(updates[0].action,'acknowledge');
  assert.match(dialogOptions.fields.find(f=>f.fieldname==='action').options,/Đã xử lý/);
  console.log('Realtime recovery, foreign/late event rejection, filters, stale monitoring, trip navigation and completed removal PASS');
  console.log('Incident dialog, escaped history, required notes and acknowledge action PASS');
})().catch(e=>{console.error(e);process.exitCode=1;});
