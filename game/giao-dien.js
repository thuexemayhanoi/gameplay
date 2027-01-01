// Lớp chữ trên màn game: phụ đề khớp giọng, xu, đồng hồ, thanh tiến độ, phím bấm, chữ bật.
import {kep,em,nhipChay,GIAY} from './thap-dung-nham.js';
const TOI='#14121a';
const f=(x,co)=>x.font=`800 ${co}px Baloo`;
const chu=(x,t,X,Y,co,m='#fff',o={})=>{x.save();x.translate(X,Y);if(o.ng)x.rotate(o.ng);f(x,co);x.textAlign=o.can||'center';x.textBaseline='middle';x.lineJoin='round';if(o.v!==0){x.strokeStyle=o.v||TOI;x.lineWidth=co*(o.dv||.2);x.strokeText(t,0,0);}x.fillStyle=m;x.fillText(t,0,0);x.restore();};
const hop=(x,X,Y,w,h,r,m)=>{x.fillStyle=m;x.beginPath();x.roundRect(X,Y,w,h,r);x.fill();};
const bat=(t,a,b)=>t<a||t>b?0:Math.min(1,(t-a)*9)*(1+.35*Math.max(0,1-(t-a)*6));
export function veHUD(x,W,H,t,D){const {loi,moc}=D;
 // phụ đề: cụm tối đa 5 tiếng, tiếng đang nói màu vàng
 const c=loi.find(l=>t>=l.a-.05&&t<l.b+.25);if(c){const cum=[];let d=[];c.tu.forEach((w,i)=>{d.push(w);if(d.length>=5||/[,.!?]$/.test(w[2])&&d.length>=3||i===c.tu.length-1){cum.push(d);d=[];}});if(cum.length>1&&cum.at(-1).length<2){const z=cum.pop();cum.at(-1).push(...z);}const q=cum.find((k,i)=>t<(cum[i+1]?.[0][0]??99)-.03)||cum.at(-1);let co=92;f(x,co);const cach=()=>co*.34,D2=()=>q.map(w=>x.measureText(w[2]).width+cach());let R=D2(),s=R.reduce((a,b)=>a+b,0);if(s>W*.92){co*=W*.92/s;f(x,co);R=D2();s=R.reduce((a,b)=>a+b,0);}let X=W/2-s/2+cach()/2;q.forEach((w,i)=>{const on=t>=w[0]-.03&&t<(q[i+1]?q[i+1][0]-.03:w[1]+.3),k=on?1.08:1;chu(x,w[2],X+(R[i]-cach())/2,78,co*k,on?'#ffe14a':'#ffffff',{dv:.26});f(x,co);X+=R[i];});}
 // tiến độ
 const p=nhipChay(t),u=t>=21.46?0:kep(p.z/47);chu(x,'TẦNG 1',36,182,40,'#ffffff',{can:'left'});hop(x,196,162,400,38,19,'rgba(20,18,26,.62)');hop(x,202,168,Math.max(26,388*u),26,13,'#3ddc84');x.fillStyle='#ffe14a';x.beginPath();x.arc(202+Math.max(13,388*u),181,17,0,7);x.fill();x.strokeStyle=TOI;x.lineWidth=5;x.stroke();
 // xu
 const n=moc.xu.filter(a=>a<=t).length,k=moc.xu.some(a=>t>=a&&t<a+.18)?1.25:1;hop(x,W-216,152,180,56,28,'rgba(20,18,26,.62)');x.save();x.translate(W-184,180);x.scale(k,k);x.fillStyle='#ffc62e';x.beginPath();x.arc(0,0,22,0,7);x.fill();x.fillStyle='#fff0a0';x.beginPath();x.arc(0,0,14,0,7);x.fill();x.restore();chu(x,String(t>=21.46?0:n*10),W-100,182,44*k,'#ffe14a');
 const g=t>=21.46?t-21.46:Math.max(0,t-1.75);chu(x,`0:${String(Math.floor(g)).padStart(2,'0')}.${Math.floor(g*10%10)}`,W-126,240,40,'#ffffff');
 // phím
 const chay=p.k==='chay',nh=moc.nhay.some(a=>t>=a-.04&&t<a+.24);const phim=(X,Y,w,c,on)=>{hop(x,X,Y+8,w,66,16,'rgba(20,18,26,.75)');hop(x,X,Y+(on?7:0),w,62,16,on?'#ffe14a':'rgba(255,255,255,.88)');chu(x,c,X+w/2,Y+(on?40:33),34,TOI,{v:0});};
 if(t<20.6||t>21.46){phim(112,800,70,'W',chay||nh);phim(36,876,70,'A',0);phim(112,876,70,'S',0);phim(188,876,70,'D',0);phim(36,952,222,'NHẢY',nh);}
 // chữ bật
 const to=(a,b,s,m,Y=350,co=124,ng=-.04)=>{const k=bat(t,a,b);if(k){let z=co;f(x,z);const r=x.measureText(s).width;if(r>W*.9)z*=W*.9/r;chu(x,s,W/2+8,Y+10,z*k,TOI,{ng,dv:.3});chu(x,s,W/2,Y,z*k,m,{ng,v:'#ffffff',dv:.22});}};
 to(1.4,1.95,'CHẠY THÔI!','#ff3b57');to(5.95,6.9,'BI RỚT!','#ff8a1e');to(HAT0,HAT0+.8,'BỐP!','#ff3b57',350,150,.07);to(11.0,11.8,'NÉ ĐẸP!','#25b864');to(14.55,15.5,'CHẠY!!!','#ff3b57',350,140);to(20.0,20.58,'ÁÁÁÁ!','#ff3b57',350,160,.05);
 if(t>20.6&&t<21.46){const a=em((t-20.6)/.35);x.fillStyle=`rgba(190,20,10,${.55*a})`;x.fillRect(0,0,W,H);chu(x,'THUA RỒI!',W/2,H*.42,170*(1+.3*(1-a)),'#ffffff',{v:'#8a0a14',dv:.24});}
 if(t>21.3&&t<21.62){const q=t<21.46?(t-21.3)/.16:(21.62-t)/.16;x.fillStyle=`rgba(20,18,26,${kep(q)})`;x.fillRect(0,0,W,H);}
 to(21.75,GIAY,'CHƠI LẠI?','#33b6ff',1010,120,-.03);
}
const HAT0=9.6;
