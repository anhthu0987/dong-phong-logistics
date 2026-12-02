const assert=require('node:assert/strict');
const {io}=require('/home/frappe/frappe-bench/apps/frappe/node_modules/socket.io-client');
async function check(origin,expected){
 const headers={Host:'localhost:8086'};if(origin)headers.Origin=origin;
 const s=io('http://frontend:8080/logistics-v16.localhost',{transports:['polling'],extraHeaders:headers,reconnection:false});
 try {await new Promise((resolve,reject)=>{const t=setTimeout(()=>reject(Error('timeout')),10000);s.on('connect_error',e=>{clearTimeout(t);try{assert.match(e.message,expected);resolve();}catch(x){reject(x)}})});
 }finally{s.close()}
}
(async()=>{await check(null,/Missing cookie and authorization/);await check('http://untrusted.invalid',/Invalid origin/);console.log('Origin-less polling reaches authentication; foreign Origin rejected: PASS')})().catch(e=>{console.error(e);process.exitCode=1});
