// Nửa trên: ảnh nữ MC giữ nguyên từng điểm ảnh, chỉ thêm máy quay (đẩy vào, giật, rung theo game), ánh đèn và lớp chữ.
// Không sửa mặt, miệng hay tay trong ảnh.
import {kep,em} from './thap-dung-nham.js';
const {sin,cos,PI,max,abs,exp}=Math,giat=(t,a,k=4.5)=>t<a?0:min(1,(t-a)*16)*exp(-(t-a)*k),min=Math.min;
const QUAT=[[54,203,40],[54,274,40],[62,369,40]],MAU=['#ff4d6d','#ffb020','#ffe14a','#3ddc84','#33b6ff','#9b6bff'];
const ng=(i,k)=>{const v=sin(i*127.1+k*311.7)*43758.5453;return v-Math.floor(v);};
export class KhungMC{
 constructor(anh){this.a=anh;}
 ve(x,W,H,t,D){const m=D.moc,cang=em((t-13.3)/1.3)*(1-em((t-17)/.5)),soc=em((t-m.sap)/.10)*(1-em((t-20.8)/.5)),vui=em((t-17.6)/.2)*(1-em((t-19.2)/.1)),buon=em((t-20.7)/.3)*(1-em((t-21.5)/.4));
  const z=1.045+.012*sin(t*.8)+.085*cang+.15*soc+.05*giat(t,m.biRoi)+.10*giat(t,m.hatTeo)+.06*giat(t,11.0)+.04*giat(t,17.65)+.03*giat(t,1.45)+.05*em((t-21.6)/1.6);
  const r=9*giat(t,m.hatTeo,6)+7*giat(t,m.sap,3.5)+12*giat(t,m.roi,5)+4*giat(t,m.biRoi,6)+1.4*cang,dx=r*sin(t*83),dy=r*sin(t*97+1)+(vui?6*abs(sin(t*9)):0);
  const k=W/1024,fx=596,fy=60;x.save();x.translate(fx*k+dx,fy*k+dy);x.scale(z*k,z*k);x.translate(-fx,-fy);x.drawImage(this.a,0,0,1024,652,0,0,1024,652);
  // đèn quạt trong thùng máy thở theo nhịp
  x.globalCompositeOperation='screen';QUAT.forEach(([a,b,R],i)=>{const s=.20+.20*sin(t*4+i*1.3)+.25*vui,g=x.createRadialGradient(a,b,4,a,b,R*1.9);g.addColorStop(0,`rgba(255,90,150,${max(0,s)})`);g.addColorStop(1,'rgba(255,90,150,0)');x.fillStyle=g;x.fillRect(a-90,b-90,180,180);});x.restore();
  // ánh dung nham hắt lên từ màn hình
  x.save();x.globalCompositeOperation='screen';const s=.10+.04*sin(t*3.1)+.10*cang+.55*giat(t,m.roi,2.6)+.18*giat(t,m.biRoi,3),g=x.createLinearGradient(0,H,0,H*.25);g.addColorStop(0,`rgba(255,110,30,${kep(s)})`);g.addColorStop(1,'rgba(255,110,30,0)');x.fillStyle=g;x.fillRect(0,0,W,H);x.restore();
  if(buon){x.fillStyle=`rgba(24,20,60,${.34*buon})`;x.fillRect(0,0,W,H);}
  // giấy pháo lúc tưởng đã thắng
  for(let i=0;i<90;i++){const d=t-17.72-ng(i,1)*.5;if(d<0||d>2.4)continue;const X=ng(i,2)*W+26*sin(d*5+i),Y=-30+d*(210+190*ng(i,3)),c=cos(d*9+i);if(Y>H)continue;x.save();x.translate(X,Y);x.rotate(d*4+i);x.scale(1,abs(c)*.9+.1);x.fillStyle=MAU[i%6];x.fillRect(-11,-7,22,14);x.restore();}
  // bảng tên và cột sóng giọng
  const X=30,Y=28;x.fillStyle='rgba(20,18,26,.66)';x.beginPath();x.roundRect(X,Y,408,62,31);x.fill();x.fillStyle='#ff5da8';x.beginPath();x.arc(X+32,Y+31,21,0,7);x.fill();x.fillStyle='#fff';x.beginPath();x.roundRect(X+26,Y+17,12,18,6);x.fill();x.strokeStyle='#fff';x.lineWidth=3;x.beginPath();x.arc(X+32,Y+28,11,.15*PI,.85*PI);x.moveTo(X+32,Y+39);x.lineTo(X+32,Y+44);x.stroke();
  x.font='800 32px Baloo';x.textAlign='left';x.textBaseline='middle';x.fillStyle='#fff';x.fillText('EM GÁI TRÀ SỮA',X+64,Y+34);const q=D.muc||[];for(let i=0;i<7;i++){const v=q[Math.round(t*30)-abs(i-3)]||0,h=6+40*v*(1-.16*abs(i-3))*(.75+.25*sin(t*31+i*2));x.fillStyle=v>.06?'#ffe14a':'rgba(255,255,255,.55)';x.beginPath();x.roundRect(X+322+i*11,Y+31-h/2,7,h,3.5);x.fill();}
 }
}
