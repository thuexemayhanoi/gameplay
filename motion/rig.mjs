import {DOT,NGH,kepThan,dayNgon,kepTay,DANG_TAY} from './wuxia/joints.mjs';
import {dungMieng} from './wuxia/khau-am.mjs';

export const W=1024, H=652;
const sin=Math.sin,cos=Math.cos, step=4, stride=W/step+1;
const bell=x=>Math.exp(-x*x);
function fade(x){
  const v=Math.max(0,Math.min(1,x));
  return v*v*(3-2*v);
}

// Project a ten-joint spine from pelvis to neck. Coordinates in source pixels.
function spine(angle){
  let x=0;
  for(let i=1;i<DOT.length;i++)
    x+=(DOT[i]-DOT[i-1])*700*sin(angle*(NGH[i]+NGH[i-1])/2);
  return x;
}
function fingertip(i,press){
  const h=structuredClone(DANG_TAY.dat);
  h.n[i][0]+=press*6;
  h.n[i][1]+=press*10;
  return dayNgon(i,kepTay(h).n[i]).P[3][0];
}
const tap=(i,p)=>360*(fingertip(i,p)-fingertip(i,0));

export function makeRig({tu=[],events=[],mouth=[549,194]}={}){
  const lips=dungMieng({tu});
  const mesh=[];
  const [mx,my]=mouth;
  for(let y=0;y<=H;y+=step) for(let x=0;x<=W;x+=step){
    const weight=(cx,cy,a,b)=>bell(Math.hypot((x-cx)/a,(y-cy)/b));
    const edge=fade(y/32)*fade((H-y)/22);
    const face=fade((1.21-Math.hypot((x-617)/143,(y-141)/151))/.35)*edge;
    const torso=fade((1.15-Math.hypot((x-583)/231,(y-414)/215))/.40)*fade((565-y)/105);
    const z=96*Math.sqrt(Math.max(0,1-((x-591)/148)**2-((y-149)/161)**2));
    const mouthY=y-my-(x-mx)*.09;
    mesh.push({x,y,face,torso,z,lip:bell((x-mx)/23)*bell(mouthY/15),mouthY,
      mouse:weight(179,553,83,43),click:weight(140,555,13,20),
      key:weight(620,603,16,21),key2:weight(650,609,14,19)});
  }
  const X=new Float32Array(mesh.length),Y=new Float32Array(mesh.length);
  return function render(src,t,volume=0){
    const breath=sin(2.12*t);
    let nod=0,tilt=0,move=0,click=0,key=0,key2=0;
    for(const [start,action] of events){
      const d=t-start;
      if(Math.abs(d)>1.5) continue;
      if(action==='nod') nod+=bell(d/.135)-.38*bell((d-.23)/.16);
      if(action==='lean') tilt+=bell(d/.4);
      if(action==='mouse') move+=bell(d/.32);
      if(action==='click') click+=bell(d/.06);
      if(action==='key') key+=bell(d/.075);
      if(action==='key2') key2+=bell(d/.075);
    }
    const cap=v=>Math.max(-1,Math.min(1,v));
    const {sr,hd}=kepThan({sr:[0,0,.009*sin(t*1.63)+.012*cap(tilt)],hr:[0,0,0],
      hd:[.012*sin(2.4*t)+.061*cap(nod),.021*sin(1.91*t)-.033*cap(tilt),
        .014*sin(2.1*t)-.036*cap(tilt)]});
    const dx=spine(sr[2]),dy=-2.7*breath;
    const [pitch,yaw,roll]=hd;
    const [open,wide,round,closed,bite]=lips(t)??[volume,0,0,0,0];
    const jaw=6*open-4*closed-2*bite;
    const clicks=tap(0,cap(click)),k1=tap(0,cap(key)),k2=tap(1,cap(key2));
    for(let i=0;i<mesh.length;i++){
      const {x,y,z,face,torso,lip,mouthY,mouse,click,key,key2}=mesh[i];
      // Local depth surface rotates about the neck. Sample by inverse rotation.
      const u=x-606,v=y-226;
      const a=u*cos(yaw)-z*sin(yaw),b=v*cos(pitch)-(z*cos(yaw)+u*sin(yaw))*sin(pitch);
      const body=(1-face)*torso;
      X[i]=x+face*(a*cos(roll)+b*sin(roll)-u-dx)+lip*(x-mx)*(.28*round-.12*wide)
         -body*dx*.68-mouse*6*cap(move);
      Y[i]=y+face*(b*cos(roll)-a*sin(roll)-v-dy)+lip*(-jaw)*Math.tanh(mouthY/6)
         -body*dy-click*clicks-key*k1-key2*k2;
    }
    const out=Buffer.from(src);
    // Interpolate inverse texture coordinates on the skinning grid.
    for(let y=0;y<H;y++){
      const v=(y%step)/step;
      for(let x=64;x<868;x+=step){
        const j=Math.floor(y/step)*stride+x/step;
        const left=X[j]*(1-v)+X[j+stride]*v, top=Y[j]*(1-v)+Y[j+stride]*v;
        const du=(X[j+1]*(1-v)+X[j+stride+1]*v-left)/step;
        const dv=(Y[j+1]*(1-v)+Y[j+stride+1]*v-top)/step;
        if(left===x && top===y && du===1 && dv===0) continue;
        for(let k=0;k<step;k++){
          const sx=left+k*du,sy=Math.max(0,Math.min(H-1.001,top+k*dv));
          const f=sx%1,g=sy%1,p=3*(Math.floor(sy)*W+Math.floor(sx)),q=p+3*W;
          for(let c=0;c<3;c++) out[3*(y*W+x+k)+c]=Math.round(
            (src[p+c]*(1-f)+src[p+c+3]*f)*(1-g)+(src[q+c]*(1-f)+src[q+c+3]*f)*g);
        }
      }
    }
    return out;
  }
}
