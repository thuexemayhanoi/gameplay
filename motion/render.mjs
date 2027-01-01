import {spawn,execFileSync} from 'node:child_process';
import {once} from 'node:events';
import {readFileSync,existsSync} from 'node:fs';
import {resolve} from 'node:path';
import {makeRig,W,H} from './rig.mjs';

const [image,out,config,game,voice]=process.argv.slice(2);
if(!image||!out||existsSync(out)) throw Error('node motion/render.mjs input.png new.mp4 [timeline.json] [game.mp4|-] [voice.wav]');
const plan=JSON.parse(readFileSync(config||new URL('./demo.json',import.meta.url)));
const fps=30;
const hasGame=game && game!=='-';
const duration=plan.seconds;
if(!Number.isFinite(duration)||duration<=0||duration>3600) throw Error('Invalid seconds');
for(const [t,action] of plan.events??[]){
  if(!Number.isFinite(t)||t<0||t>duration||!['nod','mouse','click','lean','key','key2'].includes(action))
    throw Error('Invalid event '+action);
}
let prev=0;
for(const [a,b,word] of plan.tu??[]){
  if(!Number.isFinite(a)||!Number.isFinite(b)||a<prev||a>=b||b>duration||typeof word!=='string')
    throw Error('Invalid speech timestamps');
  prev=b;
}
const read=(args)=>execFileSync('ffmpeg',['-v','error',...args,'pipe:1'],{maxBuffer:128*1024*1024});
const dimensions=execFileSync('ffprobe',['-v','error','-select_streams','v:0','-show_entries','stream=width,height','-of','csv=p=0',resolve(image)],{encoding:'utf8'}).trim();
if(!['1024,1536','1024,652'].includes(dimensions)) throw Error('Expected 1024x1536 or 1024x652');
const src=read(['-i',resolve(image),'-vf','crop=1024:652:0:0','-frames:v','1','-pix_fmt','rgb24','-f','rawvideo']);
if(src.length!==W*H*3) throw Error('Bad input');
const audio=voice?read(['-i',resolve(voice),'-t',String(duration),'-ar','12000','-ac','1','-f','s16le']):null;
const render=makeRig(plan);
const args=['-nostdin','-v','error','-n','-f','rawvideo','-pix_fmt','rgb24','-s','1024x652','-r','30','-i','pipe:0'];
if(hasGame) args.push('-stream_loop','-1','-i',resolve(game));
if(voice) args.push('-i',resolve(voice));
if(hasGame){
  args.push('-filter_complex','[1:v]fps=30,scale=1024:1168:force_original_aspect_ratio=decrease,pad=1024:1168:(ow-iw)/2:(oh-ih)/2,setsar=1[g];[0:v][g]vstack=shortest=1,scale=1080:1920,setsar=1[v]','-map','[v]');
}else args.push('-map','0:v');
if(voice) args.push('-map',hasGame?'2:a:0':'1:a:0','-c:a','aac','-b:a','160k');
else args.push('-an');
args.push('-t',String(duration),'-c:v','libx264','-preset','veryfast','-crf','16','-pix_fmt','yuv420p','-movflags','+faststart',resolve(out));
const ff=spawn('ffmpeg',args,{stdio:['pipe','ignore','inherit']});
const finished=once(ff,'close');
ff.stdin.on('error',e=>{if(e.code!=='EPIPE') console.error(e.message)});
let level=0;
for(let i=0;i<Math.ceil(duration*fps);i++){
  if(audio){
    let power=0;
    for(let j=800*i;j<800*(i+1)&&j+1<audio.length;j+=2) power+=audio.readInt16LE(j)**2;
    level=level*.38+.62*Math.min(1,Math.sqrt(power/400)/3900);
  }
  if(!ff.stdin.write(render(src,i/fps,level))) await once(ff.stdin,'drain');
}
ff.stdin.end();
if((await finished)[0]!==0) throw Error('Encoding failed');
