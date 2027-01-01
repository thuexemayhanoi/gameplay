import {execFileSync} from 'node:child_process';
import {readFileSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import assert from 'node:assert/strict';

const script=fileURLToPath(new URL('./performance.mjs',import.meta.url));
const data=execFileSync(process.execPath,[script],{encoding:'utf8'}).trim().split('\n')
  .map(line=>line.split(' ').map(Number));
const marks=JSON.parse(readFileSync(new URL('../../tap/thap-dung-nham/moc.json',import.meta.url)));
const at=t=>data[Math.round(t*30)];
assert.equal(data.length,708);
data.forEach((row,i)=>{
  assert.equal(row.length,23);
  assert(row.every(Number.isFinite));
  assert(Math.abs(row[0]-i/30)<1e-5);
  assert(row[9]>=0 && row[9]<=1);
  if(i)assert(Math.abs(row[1]-data[i-1][1])<.03,'Sudden torso jump at '+i);
});
for(const t of marks.nhay)assert(at(t)[19]>.7,'Missing jump key press at '+t);
assert(at(11)[1]<-.06 && at(11.45)[1]>0,'Dodge and recoil');
assert(at(18.5)[8]>.9 && at(19.55)[7]>.8,'Smile then surprise');
assert(at(0)[9]===0 && at(.4)[9]>.25 && at(5.5)[9]<.05,'Speech and rest');
assert(Math.max(...data.map(p=>p[16]))-Math.min(...data.map(p=>p[16]))>25);
console.log('OK: 708 poses, 7 jumps, dodge, surprise, speech and mouse motion.');
