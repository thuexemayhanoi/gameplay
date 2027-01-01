// Choreography of Tháp dung nham, in seconds. Output: one row per frame for the CPU renderer.
import {readFileSync} from 'node:fs';
import {dungMieng} from '../wuxia/khau-am.mjs';
import {kepThan, kepTay, DANG_TAY, dayNgon} from '../wuxia/joints.mjs';
const read = name => JSON.parse(readFileSync(new URL('../../tap/thap-dung-nham/'+name+'.json',import.meta.url)));
const m=read('moc'), levels=read('muc'), words=read('loi-moc').flatMap(x=>x.tu);
const fps=30, duration=m.giay, frames=Math.round(duration*fps);
if (levels.length!==frames || words.at(-1)[1]>duration) throw Error('Recheck episode timing');
const say=dungMieng({tu:words,m:levels,fps});
const {sin,cos,exp,PI}=Math, rad=PI/180;
const clamp=(x,a=0,b=1)=>Math.max(a,Math.min(b,x));
const smooth=x=>clamp(x)**2*(3-2*clamp(x));
const bump=(t,at,width)=>exp(-(((t-at)/width)**2));
const taps=(t,seq,w)=>seq.reduce((v,c)=>v+bump(t,c,w),0);
// Smoothly pass through a pose, slowing at changes of direction.
function spline(keys,t){
  let i=0;
  while(i+2<keys.length && t>keys[i+1][0]) i++;
  const a=keys[i], b=keys[i+1], p=keys[i-1]||a, n=keys[i+2]||b;
  const dt=b[0]-a[0], s=clamp((t-a[0])/dt);
  function slope(u,v){return u*v<=0?0:2*u*v/(u+v)}
  return a.slice(1).map((value,k)=>{
    const j=k+1, d=b[j]-value;
    const pre=(value-p[j])*dt/(a[0]-p[0]||1), post=(n[j]-b[j])*dt/(n[0]-b[0]||1);
    return value+d*smooth(s)+s*(1-s)*((1-s)*slope(pre,d)-s*slope(d,post));
  });
}
// seconds, lateral lean (px), shoulder lift, pitch down, yaw right, ear roll, forward, eyebrows, delight
const acting=[
 [0,2,0,-1,0,0,0,0,.7],[.38,8,3,-2,4,2,0,.55,.85],[.74,4,1,2,5,-2,.2,.22,.6],
 [1.28,-12,3,3,-1,-3,.5,0,.55],[1.78,-7,1,1,-2,1,.4,.1,.6],
 [2.21,3,3,-2,5,4,.15,.45,.9],[2.89,9,0,1,3,3,0,.2,1],
 [3.18,-4,2,4,-3,0,.35,0,.38],[3.68,-17,5,2,-4,-3,.64,.4,.42],
 [4.35,-8,3,3,-1,2,.4,.27,.5],[5.02,8,1,-2,4,4,-.1,.4,1],
 [5.62,0,2,2,0,-1,.14,.1,.4],[m.biRoi, -9,4,4,-3,-2,.4,0,.15],
 [6.23,12,7,-3,2,6,-.1,1,.1],[6.75,5,3,3,0,6,.25,.52,.12],
 [7.27,-13,0,5,-4,-5,.58,.24,.15],[7.93,-1,2,-2,3,-6,.1,.12,.9],
 [8.38,6,0,1,2,-1,0,.1,.8],[8.89,-13,4,3,-3,-3,.6,.4,.1],
 [9.36,-24,6,4,-4,-4,.85,.15,.03],[m.hatTeo, -20,5,3,-3,-3,.78,.1,.05],
 [9.82,5,8,-3,2,4,.1,.9,.2],[10.31,-6,3,3,0,1,.37,.25,.13],
 [10.65,-14,5,4,-3,-3,.6,.1,.08],[11.02,-32,10,4,-5,-8,.76,.44,.03],
 [11.42,2,6,-3,1,4,-.15,.87,.48],[11.98,11,1,-2,4,3,-.35,.42,.7],
 [12.48,6,-3,3,0,0,0,.03,.56],[13.22,-6,1,2,-2,-1,.2,0,.16],
 [13.55,6,4,-2,3,6,.1,.8,.09],[14.24,-10,5,4,-3,-2,.56,.1,.05],
 [14.98,-19,8,5,-4,-4,.76,.18,.09],[15.55,-24,6,4,-3,-2,1,.21,.04],
 [16.35,-12,7,4,0,2,.8,.1,.05],[16.94,-18,5,2,-3,-3,.68,.25,.12],
 [17.42,-10,4,0,1,-1,.4,.55,.7],[17.82,8,8,-4,5,5,-.16,.75,1],
 [18.19,15,4,0,5,2,-.3,.38,1],[18.59,6,3,-3,3,-4,-.24,.52,1],
 [19.06,1,0,-1,2,-2,0,.18,.91],[m.sap, -4,2,2,-1,0,.18,.18,.42],
 [19.56,16,9,-4,4,6,-.45,1,0],[19.95,14,6,-1,3,7,-.29,.92,.03],
 [20.42,-9,4,5,-3,-5,.63,.6,.02],[m.roi,-11,5,4,-4,-4,.65,.65,0],
 [20.88,15,9,-4,1,4,-.36,1,0],[21.29,9,0,2,0,0,-.2,.25,.05],
 [21.66,-5,-4,6,-4,-5,.16,0,.06],[22.03,3,-1,1,2,4,0,.15,.2],
 [22.36,8,1,-1,6,5,-.13,.54,.5],[22.87,8,1,1,5,-2,0,.22,.7],
 [23.24,2,3,2,3,-3,.15,.1,.94],[23.6,3,0,-1,0,0,0,.03,.74]
];
// The mouse stays put between deliberate steering corrections.
const aiming=[[0,0,0],[.46,6,-2],[1.25,5,-1],[1.56,-13,-5],[1.87,-12,-4],[2.3,9,1],
 [3,5,1],[3.31,13,-5],[4.1,2,0],[4.85,-12,-3],[5.37,-4,-1],[6,12,-3],[6.28,17,-6],
 [6.8,1,2],[7.38,-10,2],[8.05,-10,1],[8.42,6,-4],[8.96,2,-3],[9.4,-6,1],[9.85,11,1],
 [10.62,7,0],[10.94,-17,-6],[11.37,-13,-5],[11.88,4,1],[12.68,8,1],[13.58,-6,-3],
 [14.2,12,1],[14.59,-7,-3],[15.17,15,-4],[15.5,7,-1],[15.91,-10,2],[16.37,9,1],
 [16.79,-3,2],[17.18,-14,-4],[17.79,7,-1],[18.12,13,2],[19.3,11,2],
 [19.6,-7,-3],[20,5,-6],[20.51,-9,-5],[20.92,14,2],[21.74,13,3],[22.27,-6,0],[23.16,-6,2],[23.6,0,0]];
const click=[1.59,2.21,4.93,6.24,8.45,9.75,10.81,12.02,13.7,15.28,15.53,16.3,17.73,19.59,19.85,20.48,22.24,23.35];
const run=[1.72,2.43,3.74,4.61,5.43,6.38,7.19,8.33,8.88,9.55,10.46,11.33,12.27,13.1,13.8,14.41,14.93,15.25,15.58,15.88,16.28,16.63,17.4,18.14,19.62,19.94,20.27,22.33];
const accent=[.66,1.34,2.13,2.81,3.67,4.22,4.94,6.64,7.34,8.01,8.93,9.37,10.23,11.04,11.94,13.98,14.66,15.3,15.56,15.84,17.5,18.17,18.58,19.8,20.46,21.88,22.85,23.13];
function press(i,p) {
  const posed=v=>{
    const hand=structuredClone(DANG_TAY.dat);
    hand.n[i][0]+=v*7;hand.n[i][1]+=v*9;
    return dayNgon(i,kepTay(hand).n[i]).P[3][0];
  };
  return (posed(p)-posed(0))/(posed(1)-posed(0));
}
const empty=[0,0,0,0,0,0,0];
function pose(f){
  const t=f/fps, vol=levels[f]||0;
  const [lean,lift,pitch,yaw,roll,depth,brow,happy]=spline(acting,t);
  const [mx,my]=spline(aiming,t);
  const beat=taps(t,accent,.096)-.48*taps(t-.135,accent,.12);
  const land=taps(t-.055,m.dap,.10), jump=taps(t-.09,m.nhay,.12);
  const breath=sin(t*2.68)+.34*sin(t*5.04);
  const angles=kepThan({sr:[0,0,lean/330],hr:[0,0,0],hd:[
    (pitch+beat*2.25+land*1.48-jump+.39*sin(4.52*t))*rad,
    (yaw+.45*sin(t*5.45))*rad,(roll+.5*sin(3.7*t)+beat*.4)*rad]});
  const phoneme=[...empty];
  for (const [offset,w] of [[-.026,.18],[.005,.56],[.032,.26]]) {
    (say(t+offset)||empty).forEach((x,j)=>phoneme[j]+=x*w);
  }
  const [open,wide,round,seal,bite,tongue,hiss]=phoneme;
  const shock=bump(t,6.21,.2)+bump(t,19.56,.24)+bump(t,20.82,.31);
  const jaw=clamp(open*(.81+.23*vol)+.08*vol+.44*shock+.12*bump(t,18.91,.18)-seal*.14);
  const finger=(a,i)=>press(i,clamp(taps(t,a,.054)-.64*taps(t+.1,a,.069),-1,1));
  return [t,angles.sr[2],lift+breath*1.85-3*land+2*jump,...angles.hd,depth,
    brow+.08*beat,happy,jaw,wide,clamp(round+.22*shock),seal,bite,tongue,hiss,
    mx+.44*sin(t*6.3),my,finger(click,0),finger(m.nhay,0),finger(run,1),
    5*sin(t*2.64)+3*sin(t*5.17)-5*jump,vol];
}
for(let i=0;i<frames;i++){
  const data=pose(i);
  if (!data.every(Number.isFinite)) throw Error('Invalid pose frame '+i);
  console.log(data.map(v=>v.toFixed(6)).join(' '));
}
