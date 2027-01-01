import {strict as assert} from 'node:assert';
import {execFileSync} from 'node:child_process';
import {makeRig,W,H} from './rig.mjs';
import {dungMieng} from './wuxia/khau-am.mjs';

const tu=[[.2,.48,'bấm'],[.55,.95,'đi']];
const say=dungMieng({tu});
assert(say(.22)[3]>.9);
assert(say(.35)[0]>.3);
assert.equal(say(1.3),null);
const idle=makeRig(), talk=makeRig({tu});
const src=Buffer.alloc(W*H*3);
for(let i=0;i<src.length;i++) src[i]=(i*11)%239;
function changed(a,b,x,y,w,h){
  for(let r=y;r<y+h;r++){
    const s=3*(r*W+x);
    if(!a.subarray(s,s+w*3).equals(b.subarray(s,s+w*3))) return true;
  }
  return false;
}
const ref=idle(src,.35);
assert(changed(ref,talk(src,.35),522,180,55,30));
for(const [cmd,x,y] of [['nod',540,120],['lean',540,120],['mouse',150,540],['click',130,540],['key',610,590],['key2',640,590]]){
  const frame=makeRig({events:[[.35,cmd]]})(src,.35);
  assert(changed(ref,frame,x,y,40,36),cmd);
  assert(!changed(src,frame,0,0,300,420),'mic');
  assert(!changed(src,frame,875,0,145,640),'cabinet');
}
console.log('PASS joints, gestures, mouth and fixed areas');
for(const path of process.argv.slice(2)){
  const rgb=execFileSync('ffmpeg',['-v','error','-i',path,'-vf','crop=1024:652:0:0','-frames:v','1','-pix_fmt','rgb24','-f','rawvideo','pipe:1'],{maxBuffer:3000000});
  assert.equal(rgb.length,W*H*3);
  const a=idle(rgb,0),b=idle(rgb,1);
  assert(!changed(a,b,0,0,300,420));
  assert(changed(a,b,510,112,130,120));
  console.log('PASS',path);
}
