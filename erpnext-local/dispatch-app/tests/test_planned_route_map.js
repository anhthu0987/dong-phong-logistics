const fs = require('node:fs'), path = require('node:path'), vm = require('node:vm'), assert = require('node:assert/strict');
const source = fs.readFileSync(path.join(__dirname, '../dp_dispatch/dp_dispatch/page/fleet_map/fleet_map.js'), 'utf8');
const start = source.indexOf('    function render(data, fit = false)');
const end = source.indexOf('    async function choose(', start);
const lines = []; let statusText;
const marker = () => ({addTo(){return this;},bindPopup(){return this;}});
const c = {routeLayer:{clearLayers(){}}, positionLayer:{clearLayers(){}}, stopMarkers:[], positionMarker:null,
  alertsBox:{empty(){}},
  L:{marker, polyline:(points,style)=>{lines.push({points,style});return marker();}},
  esc:String, status:text=>{statusText=text;}, page:{main:{}}, $:()=>({text(){return this;},show(){}})};
vm.createContext(c); vm.runInContext(source.slice(start,end), c);
const data={trip:{name:'T',vehicle:'V',status:'Scheduled'},stops:[{idx:1,lat:10,lng:106},{idx:2,lat:11,lng:107}]};
c.coord = p => p.lat != null && p.lng != null;
data.trip.custom_planned_route=JSON.stringify({segments:[{geometry:{type:'LineString',coordinates:[[106,10],[107,11]]}}]});
c.render(data); assert.equal(lines[0].style.color,'#7c3aed'); assert.match(statusText,/Tuyến tím/);
lines.length=0;
data.trip.custom_planned_route=JSON.stringify({segments:[{geometry:{type:'LineString',coordinates:[[106,91],[107,11]]}}]});
c.render(data); assert.equal(lines[0].style.dashArray,'6 6'); assert.match(statusText,/Chưa có tuyến đường đã duyệt/);
lines.length=0;data.stops[1].lat=null;
c.render(data);assert.equal(lines.length,0);assert.match(statusText,/Thiếu tọa độ điểm: 2/);
console.log('Approved road rendering, invalid geometry fallback and missing stop warning PASS');
