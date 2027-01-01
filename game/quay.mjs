// Quay từng khung: node game/quay.mjs <tập> <thư mục khung> [--anh anh-mc/09-cong-chua-xanh-troi.png] [--giay 1,5.2] [--luong 2] [--N 2] [--w 720]
// Khung đã có thì bỏ qua, nên chạy lại là nối tiếp. Đổi ảnh hay sửa cảnh thì dùng thư mục khung mới.
import http from 'node:http';import fs from 'node:fs';import path from 'node:path';
const {chromium}=await import(process.env.PLAYWRIGHT||'/opt/npm-tools/node_modules/playwright/index.mjs');
const goc=path.resolve(import.meta.dirname,'..'),[tap,ra,...q]=process.argv.slice(2),o=(k,m)=>{const i=q.indexOf('--'+k);return i<0?m:q[i+1];};
const anh=o('anh','anh-mc/09-cong-chua-xanh-troi.png'),FPS=30,giay=o('giay');if(!fs.existsSync(path.join(goc,anh)))throw Error('Không thấy ảnh '+anh);
const ty={'.html':'text/html','.js':'text/javascript','.json':'application/json','.woff2':'font/woff2','.png':'image/png'};
const s=http.createServer((r,e)=>{const f=path.join(goc,path.normalize(decodeURIComponent(r.url.split('?')[0])));fs.readFile(f,(x,d)=>{e.writeHead(x?404:200,{'content-type':ty[path.extname(f)]||'x/y'});e.end(d);});}).listen(0,'127.0.0.1');await new Promise(r=>s.once('listening',r));
fs.mkdirSync(ra,{recursive:true});const t0=Date.now();let viec,tong,n=0;
await Promise.all(Array.from({length:+o('luong',2)},async()=>{const b=await chromium.launch({executablePath:process.env.CHROME||'/usr/bin/google-chrome',args:['--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--disable-dev-shm-usage']});const p=await b.newPage();p.on('pageerror',e=>console.log('LỖI',e.message));
 await p.goto(`http://127.0.0.1:${s.address().port}/game/choi.html?tap=${tap}&anh=${encodeURIComponent(anh)}`);await p.waitForFunction('window.xong||window.hong',null,{timeout:120000});const e=await p.evaluate('window.hong');if(e){console.log('HỎNG',e);process.exit(1);}
 if(!viec){const m=await p.evaluate('window.moc');fs.writeFileSync(path.join(goc,'tap',tap,'moc.json'),JSON.stringify(m)+'\n');const DS=giay?giay.split(',').map(Number):Array.from({length:Math.round(m.giay*FPS)},(_,i)=>i/FPS);viec=DS.map(t=>[t,`${ra}/${giay?String(t).replace('.','_'):String(Math.round(t*FPS)).padStart(5,'0')}.jpg`]).filter(([,f])=>giay||!fs.existsSync(f));tong=viec.length;}
 while(viec.length){const[t,f]=viec.shift();const u=await p.evaluate(a=>window.khung(...a),[t,+o('w',720),+o('N',2)]);fs.writeFileSync(f+'.t',Buffer.from(u.split(',')[1],'base64'));fs.renameSync(f+'.t',f);if(++n%60===0)console.log(n+'/'+tong,((Date.now()-t0)/1000).toFixed(0)+'s');}await b.close();}));
console.log('xong',n,'khung',((Date.now()-t0)/1000).toFixed(1),'giây');s.close();
