// Màn game "Tháp dung nham": dựng bằng kho khối tự làm của Bi, không lấy tài sản của game nào.
// Mọi thứ là hàm của thời gian t (giây) nên quay khung nào trước cũng được.
import * as L from '/kho/loi.js';
import {bauTroi} from '/kho/troi.js';
import {vaiDien,DONGTAC} from '/kho/nhan-vat.js';
import {VAI} from '/kho/dan-vai.js';
import {veMat,BIEUCAM} from '/kho/nguoi.js';
const {THREE,dung,rng}=L,{sin,cos,PI,min,max,abs,atan2,floor}=Math;
export const kep=(x,a=0,b=1)=>min(b,max(a,x)),em=t=>{t=kep(t);return t*t*(3-2*t);},tron=(a,b,k)=>a+(b-a)*k;
export const GIAY=23.6;
const V=(x=0,y=0,z=0)=>new THREE.Vector3(x,y,z);

// ---------- đường đi: [giây, x, y, z, kiểu đi tới điểm này] ----------
const CHOI=[[0,0,0,.8],[1.75,0,0,.8,'vay'],[3.05,-.2,0,4.6,'chay'],[3.7,-.9,.3,7.2,'nhay'],[3.92,-.7,.3,7.6,'chay'],[4.57,.8,.7,10,'nhay'],[4.8,.6,.7,10.4,'chay'],[5.45,-.7,1.1,12.7,'nhay'],[5.68,-.5,1.1,13.1,'chay'],[6.33,.5,1.5,15.4,'nhay'],[6.55,.4,1.5,15.8,'chay'],[7.2,.2,1.5,18.6,'nhay'],[8.1,1.6,1.5,19.9,'chay'],[10.5,1.6,1.5,19.9,'ngong'],[10.8,1.6,1.5,21.2,'chay'],[11.35,1.6,1.5,23.3,'nhay'],[12.9,0,1.5,28.6,'chay'],[13.45,0,1.5,31.3,'chay'],[14.6,0,1.5,31.3,'ngong'],[15.2,1.5,1.5,34.2,'chay'],[15.8,0,1.5,37,'chay'],[16.4,-1.5,1.5,39.6,'chay'],[16.95,-1,1.5,41.8,'chay'],[17.65,0,2,46.6,'nhay'],[19.3,0,2,47,'mung'],[19.72,0,2.28,47,'hoang'],[20.7,0,-4.2,47,'roi'],[21.45,0,-6,47,'roi'],[21.46,0,0,.8,'buon'],[GIAY,0,0,.8,'buon']];
const BI=[[0,-1.5,0,-.2],[.8,-1.5,0,-.2,'dung'],[1.9,-1.1,0,4.6,'chay'],[2.5,-.9,.3,7.1,'nhay'],[3.2,-.9,.3,7.1,'dung'],[3.45,-.5,.3,7.7,'chay'],[4.1,.8,.7,10,'nhay'],[4.75,.7,.7,10.7,'dung'],[5.3,-.1,.55,12.0,'nhay'],[6.2,-.1,-4.2,12.1,'roi'],[6.21,-60,0,0,'dung'],[21.45,-60,0,0,'dung'],[21.46,-1.5,0,-.3,'cuoi'],[GIAY,-1.5,0,-.3,'cuoi']];
const XOAY=2.2,TRUC=[0,23],goc=t=>-.488+XOAY*(t-11.05);        // thanh xoay quét đúng lúc người chơi đang ở trên không (11,05 s)
const HAT=9.6,HTEO=[-2.06,24.22];                               // Tèo bị hất lúc 9,6 s
export function diem(W,t){let i=1;while(i<W.length-1&&W[i][0]<t)i++;const a=W[i-1],b=W[i],u=kep((t-a[0])/(b[0]-a[0])),k=b[4]||'dung';
 const nh=k==='nhay',h=nh?.55+.22*(b[0]-a[0])/.65*1.6:0;let y=tron(a[2],b[2],u)+4*h*u*(1-u);if(k==='roi')y=a[2]+(b[2]-a[2])*u*u;if(k==='hoang')y=a[2]+(b[2]-a[2])*em(u*3);
 const e=k==='mung'?em(u*3):u;return{x:tron(a[1],b[1],e),y,z:tron(a[3],b[3],e),k,u,t0:a[0],huong:(k==='chay'||nh)?atan2(b[1]-a[1],b[3]-a[3]):null};}

// ---------- mặt và dáng ----------
const nhoMat=new Map();
export function datMat(p,ten){if(p.m===ten)return;p.m=ten;const v=p.J.matVe,k=(p.ten||'')+ten;if(!nhoMat.has(k))nhoMat.set(k,L.tex(veMat({...(p.o?.mat||{}),matKieu:undefined,vui:false,them:[],...(ten[0]==='{'?JSON.parse(ten):BIEUCAM[ten])})));if(!p.rieng){v.material=v.material.clone();p.rieng=1;}v.material.map=nhoMat.get(k);v.material.needsUpdate=true;}
const dat=(J,o)=>{for(const k of['than','co','dau','vaiP','vaiT','khuyuP','khuyuT','banP','banT','chanP','chanT','goiP','goiT','hong'])J[k].rotation.set(...(o[k]||[0,0,0]));};
function dang(p,k,t,u){const J=p.J,g=p.g;g.position.y=0;g.rotation.set(0,0,0);let r={};
 if(k==='chay'){r=DONGTAC['chạy'](J,t*1.15);datMat(p,'cười to');}
 else if(k==='nhay'){const s=u<.5?1:-1,c=sin(u*PI);dat(J,{vaiP:[-.5,0,-.5-2.0*c],vaiT:[-.5,0,.5+2.0*c],khuyuP:[-.3,0,0],khuyuT:[-.3,0,0],chanP:[-1.0*c,0,-.08],chanT:[.55*c,0,.08],goiP:[1.1*c,0,0],goiT:[.7*c,0,0],than:[.10*s,0,0]});datMat(p,'cười to');}
 else if(k==='vay'){r=DONGTAC['vẫy tay'](J,t);datMat(p,'cười to');}
 else if(k==='ngong'){r=DONGTAC['run sợ'](J,t);datMat(p,'ngạc nhiên');}
 else if(k==='mung'){const a=abs(sin(t*9));r={y:.28*a};dat(J,{vaiP:[-.2,0,-2.7+.3*a],vaiT:[-.2,0,2.7-.3*a],khuyuP:[0,0,.4*a],khuyuT:[0,0,-.4*a],chanP:[-.3*a,0,-.1],chanT:[-.3*a,0,.1],goiP:[.6*a,0,0],goiT:[.6*a,0,0]});datMat(p,'tự hào');}
 else if(k==='hoang'){dat(J,{vaiP:[-.3,0,-1.5+.5*sin(t*40)],vaiT:[-.3,0,1.5-.5*sin(t*40)],chanP:[-.5*sin(t*38),0,-.1],chanT:[.5*sin(t*38),0,.1],goiP:[.5,0,0],goiT:[.5,0,0]});datMat(p,'ngạc nhiên');}
 else if(k==='roi'){dat(J,{vaiP:[-.3,0,-2.5+.3*sin(t*30)],vaiT:[-.3,0,2.5-.3*sin(t*27)],chanP:[-.7+.4*sin(t*24),0,-.2],chanT:[-.5-.4*sin(t*24),0,.2],goiP:[.5,0,0],goiT:[.6,0,0],dau:[-.3,0,0]});datMat(p,'khóc');}
 else if(k==='buon'){dat(J,{vaiP:[-.35,0,-.75],vaiT:[-.35,0,.75],khuyuP:[-.9,0,-.5],khuyuT:[-.9,0,.5],dau:[.05,0,.16*sin(t*3)],than:[.05,0,0]});datMat(p,'ngượng');}
 else if(k==='cuoi'){r=DONGTAC['cười ôm bụng'](J,t);datMat(p,'cười to');}
 else{r=DONGTAC['đứng thở'](J,t);datMat(p,'bình thường');}
 g.position.y=(r.y||0)-.8;}

// ---------- dựng màn ----------
// nhân vật của MC: công chúa xanh trời, tóc đen đuôi ngựa, kính xanh, nơ xanh, vương miện bạc (theo anh-mc/09-cong-chua-xanh-troi.png)
export const AO_NU={khung:'trẻ em',toc:'tóc đuôi ngựa',tocMau:'#1b161c',da:'#ffd9bd',toong:false,mat:{mieng:'cuoiTo',mau:'#3a2a22',may:.4},
 phuc:{ao:'#9ecbf2',quan:'#9ecbf2',vay:true,dep:'#eef2f7',veAo:(x,W,H)=>{x.fillStyle='#fbf3e4';x.beginPath();x.moveTo(0,0);x.lineTo(W,0);x.lineTo(W,90);x.quadraticCurveTo(W/2,250,0,90);x.fill();x.fillStyle='#ffffff';for(let i=0;i<=16;i++){const u=i/16,X=u*W,Y=90+4*80*u*(1-u);x.beginPath();x.arc(X,Y,13,0,7);x.fill();}x.fillStyle='#e8d7a0';x.beginPath();x.ellipse(W/2,172,40,50,0,0,7);x.fill();x.fillStyle='#2456c8';x.beginPath();x.ellipse(W/2,172,29,38,0,0,7);x.fill();x.fillStyle='#9ec2ff';x.beginPath();x.ellipse(W/2-9,158,8,11,0,0,7);x.fill();}},
 pk:[{hong:`c .47,.20,.27@0,-.17,0:#9ecbf2%;c .53,.10,.45@0,-.24,0:#c9e4fb%;d .525,.012@0,-.245,0:#ffffff;b .54,.07,.34@0,.0,0,.03:#7db4e8%;b .16,.10,.05@.10,.0,.18/0,0,18:#b8dbf8% mx;s .04@0,.01,.20:#b8dbf8%`},
  {dau:`n .78,.15,.13,.10,.30,.03@.372,.56,.17/180,0,2:#1b161c mx;n .60,.13,.11,.12,.25,.02@.335,.60,.275/180,0,3:#1b161c mx;t .112,.014@.142,.19,.312:bac mx;c .108,.010@.142,.311,.312/90,0,0:#4ba6f2^ mx;b .05,.016,.016@0,.33,.318:bac;b .014,.014,.30@.262,.33,.17:bac mx;d .29,.026@0,.70,.03:bac;k .035,.11@.19,.72,.20:bac mx;k .035,.14@.10,.72,.275:bac mx;k .05,.21@0,.72,.30:bac;s .040@0,.755,.325:#2f6ae0;s .020@0,.92,.30:#ffffff;n .30,.22,.08,.1,.7@.02,.74,-.26/0,0,-62:#a9d4f8% mx;s .065@0,.70,-.27:#8cc2f2%;n .60,.11,.03,.2,.8@.09,.70,-.34/196,0,-10:#a9d4f8% mx`}]};
export const taoNu=()=>{const p=vaiDien(AO_NU);p.ten='nu';return p;};
const MAU=['#ff4d6d','#ffb020','#ffe14a','#3ddc84','#33b6ff','#9b6bff'];
const bang=(chu,nen,m='#ffffff',w=900,h=300)=>{const t=L.tex(L.cv(w,h,(x,W,H)=>{x.fillStyle=nen;x.beginPath();x.roundRect(0,0,W,H,50);x.fill();x.strokeStyle='#ffffff';x.lineWidth=14;x.beginPath();x.roundRect(16,16,W-32,H-32,40);x.stroke();L.chuVua(x,chu,W/2,H*.54,W*.86,H*.72,m,'rgba(0,0,0,.35)',14);}));const M=new THREE.Mesh(new THREE.PlaneGeometry(3.3,1.1),new THREE.MeshStandardMaterial({map:t,transparent:true,roughness:.7,emissive:'#ffffff',emissiveMap:t,emissiveIntensity:.35,side:THREE.DoubleSide}));M.rotation.y=PI;return M;};

const caro=(w,d,c1,c2,o=1)=>{const t=L.tex(L.cv(256,256,(x,W)=>{x.fillStyle=c1;x.fillRect(0,0,W,W);x.fillStyle=c2;x.fillRect(0,0,W/2,W/2);x.fillRect(W/2,W/2,W/2,W/2);x.strokeStyle='rgba(255,255,255,.28)';x.lineWidth=5;x.strokeRect(0,0,W/2,W/2);x.strokeRect(W/2,W/2,W/2,W/2);}));t.wrapS=t.wrapT=THREE.RepeatWrapping;t.repeat.set(w/o/2,d/o/2);t.anisotropy=8;const m=new THREE.Mesh(new THREE.PlaneGeometry(w,d).rotateX(-PI/2),new THREE.MeshStandardMaterial({map:t,roughness:.75}));m.receiveShadow=true;return m;};

export class Man{
 constructor(){const s=this.s=new THREE.Scene();this.cam=new THREE.PerspectiveCamera(58,1024/1168,.1,260);
  const tr=bauTroi('bầu trời giấc mơ',2.2);this.troi=tr;s.add(tr);s.fog=new THREE.Fog('#f0b4dc',36,96);s.background=new THREE.Color('#f0b4dc');
  // dung nham: hai lớp vân trôi ngược nhau
  const nham=L.cv(512,512,(x,W)=>{const d=x.createImageData(W,W),r=rng(4),luoi=n=>{const g=Float32Array.from({length:n*n},()=>r());return(u,v)=>{const X=u*n,Y=v*n,i=floor(X),j=floor(Y),a=em(X-i),b=em(Y-j),q=(p,k)=>g[((k%n+n)%n)*n+((p%n+n)%n)];return tron(tron(q(i,j),q(i+1,j),a),tron(q(i,j+1),q(i+1,j+1),a),b);};};
   const A=[5,11,23].map(luoi),B=[4,9].map(luoi),mau=[[0,[120,22,8]],[.34,[214,48,10]],[.62,[255,104,14]],[.84,[255,178,40]],[1,[255,240,150]]];
   for(let j=0;j<W;j++)for(let i=0;i<W;i++){const u=i/W,v=j/W,wu=(u+.10*(B[0](u,v)-.5)+1)%1,wv=(v+.10*(B[1](u,v)-.5)+1)%1;const n=.55*A[0](wu,wv)+.3*A[1](wu,wv)+.15*A[2](wu,wv),k=kep((1-abs(n-.5)*6.2)*.62+n*.42);let q=1;while(q<mau.length-1&&mau[q][0]<k)q++;const[a0,c0]=mau[q-1],[a1,c1]=mau[q],e=(k-a0)/(a1-a0);for(let z=0;z<3;z++)d.data[(j*W+i)*4+z]=tron(c0[z],c1[z],e);d.data[(j*W+i)*4+3]=255;}x.putImageData(d,0,0);});
  const t1=L.tex(nham);t1.wrapS=t1.wrapT=THREE.RepeatWrapping;t1.repeat.set(20,20);this.t1=t1;
  this.lava=new THREE.Mesh(new THREE.PlaneGeometry(260,260),new THREE.MeshBasicMaterial({map:t1,color:new THREE.Color(1.25,1.12,1.05)}));this.lava.rotation.x=-PI/2;s.add(this.lava);
  this.bot=Array.from({length:26},(_,i)=>{const m=new THREE.Mesh(new THREE.SphereGeometry(1,14,10),L.vl(i%3?'#ff8a1e*':'#ffd23e*'));s.add(m);const r=rng(i+40);return{m,x:(r()<.5?-1:1)*(3+r()*9),z:r()*56-3,f:r(),v:.35+r()*.4,k:.2+r()*.5};});
  const them=(o,x=0,y=0,z=0,ry=0)=>{o.position.set(x,y,z);o.rotation.y=ry;s.add(o);return o;};
  // bệ xuất phát
  them(dung('b 7,.7,8.4,.12:#5ec8ff;b 7.1,.14,8.5,.06@0,.58,0:#ffffff;b 6.4,.1,7.8,.04@0,.64,0:#49d17d;c .5,2.6,.3@0,-2.5,0:#8a6a5a=;b .16,3.4,.16@2.6,.7,3.6:#ffffff mx'),0,-.74,1);
  them(caro(6.4,7.8,'#3fc873','#55dc8a'),0,.006,1);
  for(let i=0;i<8;i++)them(dung(`b .78,.02,.5@${(i-3.5)*.8},-.005,0:${i%2?'#25262b':'#ffffff'}`),0,.0,4.7);
  const b0=this.bien=bang('THÁP DUNG NHAM','#ff3b57');b0.scale.set(1.5,1.25,1);them(b0,0,3.1,4.6,PI);
  // bốn bệ nhảy
  this.be=[[-.9,.3,7.3],[.7,.7,10.1],[-.6,1.1,12.8],[.5,1.5,15.5]].map(([x,y,z],i)=>them(dung(`b 2.1,.5,2.1,.1@0,-.5,0:${MAU[i]};b 1.7,.04,1.7,.02@0,-.03,0:#ffffff;b 1.5,.04,1.5,.02@0,-.01,0:${MAU[i]};c .22,3.4,.14@0,-3.9,0:#8a6a5a=`),x,y,z));
  // bệ thanh xoay
  them(dung('b 7.2,.6,11.7,.12@0,-.6,0:#9b6bff;b 7.3,.12,11.8,.05@0,-.14,0:#ffffff;c .9,3.2,.5@0,-3.8,0:#8a6a5a='),0,1.5,23.45);them(caro(6.9,11.4,'#a07bff','#b292ff'),0,1.506,23.45);them(dung('c 3.3,.02:#6a3fe0;c 3.1,.02@0,.008,0:#8457f2'),0,1.508,23);
  them(dung('c .42,1.0,.34:#25262b;s .36@0,.95,0:#ff3b57*'),0,1.5,23);
  this.thanh=them(dung('b 6.2,.34,.34,.1@0,.32,0:#ff3b57;b .5,.36,.36,.08@.9,.31,0:#ffffff mx;b .5,.36,.36,.08@2.0,.31,0:#ffffff mx;s .30@3.05,.20,0:#ffe14a mx'),0,1.5,23);
  // gạch rơi: 8 hàng, 3 cột
  this.gach=[];const r=rng(9);for(let i=0;i<8;i++)for(let j=-1;j<=1;j++){const c=MAU[(i+j+7)%6],o=them(dung(`b 1.52,.34,1.52,.08@0,-.34,0:${c};b 1.2,.03,1.2,.01@0,-.015,0:#ffffff;b 1.06,.03,1.06,.01@0,.0,0:${c}`),j*1.62,1.5,30.2+i*1.62);
   let tp=99;for(let t=13;t<17;t+=.02){const q=diem(CHOI,t);if(q.z>30.2+i*1.62){tp=t;break;}}const q=diem(CHOI,tp),trung=abs(q.x-j*1.62)<1.0;let roi=trung?tp+.42:tp-.55+r()*.5;if(i<2)roi=j===0?15.0+i*.12:13.55+i*.45+r()*.2;if(i===2)roi=j===1?15.35:14.2+r()*.3;
   o.userData.do=new THREE.Mesh(new THREE.BoxGeometry(1.56,.38,1.56),new THREE.MeshBasicMaterial({color:'#ff2030',transparent:true,opacity:0}));o.userData.do.position.y=-.17;o.add(o.userData.do);this.gach.push({o,roi,y:1.5,ng:(r()-.5)*2});}
  // bệ đích: hai cánh sập
  const canh=q=>{const g=new THREE.Group(),b=dung('b 3.5,.5,5.6,.08@-1.75,-.5,0:#ffe14a;q 3.3,5.3@-1.75,.004,0:#fff6c9');if(q>0)b.rotation.y=PI;g.add(b);{const k=caro(3.3,5.3,'#fff6c9','#ffe27a',.9);k.position.set(-1.75,.012,0);b.add(k);}g.position.set(q*3.5,2,47.4);if(q<0)b.position.x=3.5;else b.position.x=-3.5;s.add(g);return g;};
  this.cT=canh(-1);this.cP=canh(1);
  them(dung('b .5,6.0,.5,.08@3.9,-4.4,0:#ffffff mx;b .56,.5,.56,.06@3.9,-.2,0:#ff3b57 mx;b .56,.5,.56,.06@3.9,1,0:#ff3b57 mx;b 8.4,.5,.56,.1@0,1.6,0:#ff3b57'),0,4.2,50.0);
  this.dich=them(bang('ĐÍCH','#25b864'),0,4.85,49.6,PI);this.gia=them(bang('ĐÍCH GIẢ!','#e3203a'),0,4.85,49.6,PI);this.dich.scale.set(1.5,1.5,1);this.gia.scale.set(1.5,1.5,1);
  this.cup=them(dung('b .7,.16,.7,.04:#25262b;c .10,.4,.07@0,.16,0:vang;c .16,.5,.42@0,.5,0:vang;t .17,.045@.44,.52,0:vang mx;s .1@0,.98,0:#fff6c9*'),0,2,49.0);this.cup.scale.setScalar(1.25);
  // núi, đảo bay phía xa
  const r2=rng(21);for(let i=0;i<22;i++){const q=i%2?1:-1,x=q*(9+r2()*17),z=i*3.4-4,y=-5+r2()*3,c=MAU[i%6];them(i%3?dung(`k ${1.6+r2()*2.2},${4+r2()*6},6:#8b5a52=`):dung(`b 3,.6,3,.14:${c};b 2.4,.3,2.4,.1@0,.5,0:#49d17d;k 1.3,2.2,6@0,-2.1,0:#8b5a52=;f .8,26,.5,.9,${i+2}@0,1.5,0:#3fbf6a;c .14,1.1@0,.7,0:#8a5530`),x,i%3?y-2:y+4+r2()*4,z,r2()*6);}
  // xu
  const xu=[];for(const[x,y,z]of[[-.9,.3,7.3],[.7,.7,10.1],[-.6,1.1,12.8],[.5,1.5,15.5],[1.6,1.5,25],[.9,1.5,26.8],[1.2,1.5,33.6],[.6,1.5,35.8],[-.8,1.5,38.4],[-1.3,1.5,40.6]]){const o=them(dung('c .30,.09@0,-.045,0:vang;c .22,.11@0,-.055,0:#fff0a0'),x,y+1.0,z);o.rotation.x=PI/2;let an=99;for(let t=2;t<18;t+=.01){const q=diem(CHOI,t);if(q.z>=z-.15){an=t;break;}}xu.push({o,an});}this.xu=xu;
  // người chơi
  this.nu=taoNu();this.bi=VAI['Bi']();this.bi.ten='bi';this.teo=VAI['Tèo, đứa nghịch nhất lớp']();this.teo.ten='teo';this.G=[this.nu,this.bi,this.teo].map(p=>{const g=new THREE.Group(),q=new THREE.Group();q.position.y=.8;p.g.position.y=-.8;q.add(p.g);g.add(q);s.add(g);p.q=q;return g;});
  const ten=(chu,m)=>{const t=L.tex(L.cv(1024,128,(x,W,H)=>{x.font='800 92px Baloo';x.textAlign='center';x.textBaseline='middle';x.lineJoin='round';x.strokeStyle='#14121a';x.lineWidth=18;x.strokeText(chu,W/2,H/2);x.fillStyle=m;x.fillText(chu,W/2,H/2);}));const p=new THREE.Sprite(new THREE.SpriteMaterial({map:t,transparent:true,depthWrite:false,depthTest:false,fog:false}));p.renderOrder=9;p.scale.set(2.5,.3125,1);s.add(p);return p;};
  this.nhan=[ten('EM GÁI TRÀ SỮA','#ffb3dc'),ten('BI ĐẾN RỒI','#ffe14a'),ten('TÈO LÌ LỢM','#9fe8ff')];this.nhan[0].scale.multiplyScalar(1.15);
  // hạt: giấy pháo, tia dung nham
  const hat=(n,g)=>{const m=new THREE.InstancedMesh(g,new THREE.MeshBasicMaterial({color:'#ffffff'}),n);m.frustumCulled=false;for(let i=0;i<n;i++)m.setColorAt(i,new THREE.Color(MAU[i%6]));s.add(m);return m;};
  this.giay=hat(150,new THREE.BoxGeometry(.16,.02,.10));this.tia=hat(70,new THREE.SphereGeometry(.16,8,6));for(let i=0;i<70;i++)this.tia.setColorAt(i,new THREE.Color(['#ffd23e','#ff8a1e','#ff5a12'][i%3]).multiplyScalar(1.5));
 }
 may(t){const C=[[0,2.95,1.5,4.2],[1.5,3.05,1.7,4.6],[2.3,6.283,3.0,6.2],[5.2,6.12,3.5,6.9],[7.2,6.36,3.2,6.6],[8.6,5.98,3.6,7.0],[10.6,6.02,3.3,6.8],[12.6,6.38,3.2,6.6],[13.6,6.62,3.9,6.8],[15,6.3,3.3,6.3],[17,6.2,3.1,6.2],[18.1,6.68,2.3,5.9],[19.3,6.6,2.7,6.0],[19.75,6.45,4.6,5.0],[21.45,6.4,5.2,4.6],[21.46,3.05,1.7,4.7],[GIAY,2.95,1.5,4.2]];
  let i=1;while(i<C.length-1&&C[i][0]<t)i++;const a=C[i-1],b=C[i],u=em((t-a[0])/(b[0]-a[0]));const[g,h,d]=[1,2,3].map(k=>tron(a[k],b[k],u));
  // máy bám mượt: lấy trung bình vị trí người chơi trong 0,4 giây
  const p=V();let n=0;for(let k=-5;k<=5;k++){let q=t+k*.04;if(t<21.46)q=min(q,19.6);else q=max(q,21.47);const o=diem(CHOI,max(0,q));const w=6-abs(k);p.x+=o.x*w;p.y+=(o.k==='nhay'?tron(o.y,1.5,.0):o.y)*w;p.z+=o.z*w;n+=w;}p.multiplyScalar(1/n);
  let y=p.y;const c=this.cam;const rung=t>19.25&&t<19.9?.07:t>20.6&&t<21.2?.12:t>HAT&&t<HAT+.25?.05:0;c.position.set(p.x-sin(g)*d+rung*sin(t*91),y+h+rung*sin(t*77),p.z-cos(g)*d);
  const roi=t>19.7&&t<21.46?diem(CHOI,t).y:null;const truoc=cos(g)>0?1.1:0;c.up.set(0,1,0);c.lookAt(p.x+sin(g)*truoc,roi===null?y+1.15:tron(y+.9,max(-3.2,roi),em((t-19.7)*2.2)),p.z+cos(g)*truoc);c.fov=58;c.updateProjectionMatrix();return p;}
 ve(t){const p=this.may(t),M=new THREE.Matrix4(),Q=new THREE.Quaternion(),E=new THREE.Euler();const yL=-4.3+.055*t;this.lava.position.set(p.x,yL,p.z);this.t1.offset.set(t*.016+p.x/13,-t*.022-p.z/13);this.troi.position.copy(p);
  for(const b of this.bot){const u=(t*b.v+b.f)%1;b.m.position.set(b.x,yL-.2+.35*u,b.z);b.m.scale.setScalar(b.k*(u<.85?u/.85:max(.01,(1-u)/.15)));}
  this.thanh.rotation.y=-goc(t);
  for(const g of this.gach){const d=t-g.roi,lai=t>21.45;g.o.visible=lai||d<1.3;g.o.position.y=d>0&&!lai?g.y-9*d*d:g.y+(d>-.55&&!lai?.025*sin(t*60):0);g.o.rotation.z=d>0&&!lai?g.ng*d:0;g.o.userData.do.material.opacity=!lai&&d>-.55?(sin(t*34)>0?.75:.25):0;}
  const sap=t<21.45?em((t-19.3)/.32):0;this.cT.rotation.z=-sap*1.5;this.cP.rotation.z=sap*1.5;this.dich.visible=t<19.12||t>21.45;this.gia.visible=!this.dich.visible;this.gia.scale.setScalar(1.5*(1+.5*kep(1-(t-19.12)*5)));this.cup.visible=t<19.3||t>21.45;this.cup.rotation.y=t*1.6;
  this.bien.visible=t<3.3;this.bien.material.opacity=kep((3.3-t)*5);
  for(const x of this.xu){const d=t-x.an;x.o.visible=d<0;x.o.rotation.z=t*3.2+x.an;}
  // người
  const tha=(i,pp,o,ry,them={})=>{const G=this.G[i];G.position.set(o.x,o.y,o.z);G.rotation.y=ry;pp.q.rotation.set(them.rx||0,0,them.rz||0);};
  const a=diem(CHOI,t);dang(this.nu,a.k,t,a.u);let ry=a.huong??0;if(a.k==='vay')ry=0;if(a.k==='mung')ry=.42+PI*em((t-17.75)/.35);if(a.k==='hoang'||a.k==='roi')ry=PI+.42;if(a.k==='buon')ry=0;tha(0,this.nu,a,ry,a.k==='roi'?{rx:-.5*a.u}:{});
  const b=diem(BI,t);dang(this.bi,b.k,t+.3,b.u);tha(1,this.bi,b,b.huong??(b.k==='cuoi'?.75:b.k==='roi'?.6:t<.8?.35:0),b.k==='roi'?{rz:2.2*b.u}:{});
  {const d=t-HAT;let o={x:HTEO[0],y:1.5,z:HTEO[1],k:'mung',u:0};const hop=d<0?max(0,1-abs(((t-HAT+PI/XOAY/2)%(PI/XOAY)+PI/XOAY)%(PI/XOAY)-PI/XOAY/2)/.28):0;o.y+=.95*(1-(1-hop)**2);let R={};if(d>0){o={x:o.x-5.2*d,y:1.5+8.2*d-9*d*d,z:o.z-5.5*d,k:'roi',u:.5};R={rz:9*d,rx:5*d};}if(t<7||d>1.5)o.x=-60;if(t<.8||t>21.45){R={};o={x:1.5,y:0,z:-.3,k:t>21.45?'cuoi':'dung',u:0};}else if(t<1.8){const u=t-.8;o={x:1.5-.25*u,y:0,z:-.3+5.4*u,k:'chay',u};}else if(t<2.4){const u=(t-1.8)/.6;o={x:1.25-.55*u,y:.7*u+2.6*u*(1-u),z:5.1+5*u,k:'nhay',u};}else if(t<3.3)o={x:.7,y:.7,z:10.1,k:'mung',u:0};else if(t<7)o.x=-60;dang(this.teo,o.k,t+.7,o.u);tha(2,this.teo,o,t>21.45?-.75:t<.8?-.35:t<3.3?0:2.6,R);this.oT=o;}
  [a,b,this.oT].forEach((o,i)=>{this.nhan[i].position.set(o.x,o.y+(i?2.05:2.42),o.z);this.nhan[i].visible=o.x>-50&&!(i&&t>2.1&&t<3.3)&&!(i===0&&t>17.3&&t<21.46);});
  // giấy pháo lúc về đích, tia dung nham lúc rơi
  const r=rng(3);for(let i=0;i<150;i++){const t0=17.75+(i%3)*.16,d=t-t0,x0=(i%2?1:-1)*3.2,vx=(i%2?-1:1)*(1+r()*4),vy=5+r()*5,vz=(r()-.5)*5-1.2,f=r()*9;if(d>0&&d<2.6){const k=1-Math.exp(-2.1*d);M.compose(V(x0+vx*k*.7,2+vy*k*.62-.95*d*d*.55,48.6+vz*k*.6),Q.setFromEuler(E.set(t*7+f,f,t*5+f)),V(1,1,1));}else M.makeScale(0,0,0);this.giay.setMatrixAt(i,M);}this.giay.instanceMatrix.needsUpdate=true;
  const T=[[6.02,-.1,12.1],[20.62,0,47]].find(q=>t>q[0]&&t<q[0]+1.1);const r3=rng(8);for(let i=0;i<70;i++){if(T){const d=t-T[0],g=r3()*6.28,v=1+r3()*3.4,vy=4+r3()*6.5;M.compose(V(T[1]+cos(g)*v*d,yL+vy*d-8*d*d,T[2]+sin(g)*v*d),Q.identity(),V(1,1,1).multiplyScalar(.6+r3()*1.1));}else M.makeScale(0,0,0);this.tia.setMatrixAt(i,M);}this.tia.instanceMatrix.needsUpdate=true;
  const f=this.cam.getWorldDirection(V());this.tam=[p.x+f.x*4,p.y,p.z+f.z*5];return a;}
 chup(M,N=2){const sau=cos(this.cam.rotation.y);return M.chup(this.s,this.cam,{N,R:13,tam:this.tam,xa:30,sun:[-.75,1.25,this.cam.position.z<this.tam[2]?-.85:.9],sunI:2.9,sunMau:'#ffe2bd',troi:'#ffd6e6',troiI:1.75,mo:.03,env:.34,bao:1.18,vien:.10});}
}
// ---------- mốc cho tiếng động và cho nữ streamer ----------
export function moc(man){const xu=man.xu.map(x=>+x.an.toFixed(2));const nhay=CHOI.filter((w,i)=>i&&w[4]==='nhay').map(w=>+(CHOI[CHOI.indexOf(w)-1][0]).toFixed(2)),dap=CHOI.filter(w=>w[4]==='nhay').map(w=>w[0]);return{giay:GIAY,xu,nhay,dap,gach:man.gach.map(g=>+g.roi.toFixed(2)).filter(t=>t<17.5).sort((a,b)=>a-b),hatTeo:HAT,sap:19.3,roi:20.62,biRoi:6.02,ve:17.65,lai:21.46};}
export const nhipChay=t=>diem(CHOI,t);
