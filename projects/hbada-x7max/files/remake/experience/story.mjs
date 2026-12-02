import {makeStage} from './stage.mjs';

const $=s=>document.querySelector(s);
import {bindHotspot} from './hotspots.mjs';
import {makeBulletins} from './bulletins.mjs';
const bulletin=makeBulletins();
const scenes=[
 {phase:'intro',section:'NIGHT SHIFT  /  截稿前夜',a:'把工位',b:'切到主场。',copy:'终稿等你交，消息又涌进来。接管这个工位，把操作节奏拿回来。',action:'进入现场'},
 {phase:'button',section:'现场 01  /  扶手',a:'稳住。',b:'按住。',copy:'把手放在扶手 AI 键上，持续按足三秒开启智能追腰。',action:'按住 AI 键'},
 {phase:'lumbar',section:'现场 02  /  椅背',a:'靠下去。',b:'它跟上。',copy:'拖动模拟坐姿变化，近看三分区腰托怎样沿支架移动。',action:'模拟腰部前移'},
 {phase:'slide',section:'现场 03  /  脚托',a:'先向外',b:'拉。',copy:'抓住座下脚托，沿双导轨拉出。把滑块拖到底，再进行翻转。',action:'向外拉出'},
 {phase:'fold',section:'现场 04  /  脚托',a:'再向上',b:'翻。',copy:'保持导轨完全伸出，沿横向铰链翻开承托面。',action:'翻起脚托'},
 {phase:'send',section:'现场 05  /  工作台',a:'轮到你',b:'交片。',copy:'终稿已就绪。把文件送出去，让催办声停在这一刻。',action:'发送终稿'},
 {phase:'done',section:'DELIVERED  /  交付回执',a:'已交付。',b:'主场归你。',copy:'黑白调 X7 Max 星轨白',action:'重新体验'}
];
const phases=['接管','长按','追腰','拉出','翻起','交付'];
const data={scene:0,phase:'intro',lumbar:0,foot:0,hold:0};
let stage,heldAt=null,activePointer=null,waitTimer=0,audio=null,sound=false,dragValue=0,lastTick=0;
const ops=$('#operations'),status=$('#status');
function tone(freq=440,end=330,dur=.1,volume=.06,delay=0,type='sine'){
 if(!sound)return;
 try{audio??=new AudioContext();if(audio.state==='suspended')audio.resume().catch(()=>{});const t=audio.currentTime+delay,o=audio.createOscillator(),g=audio.createGain();o.type=type;o.frequency.setValueAtTime(freq,t);o.frequency.exponentialRampToValueAtTime(end,t+dur);g.gain.setValueAtTime(.001,t);g.gain.exponentialRampToValueAtTime(volume,t+.009);g.gain.exponentialRampToValueAtTime(.001,t+dur);o.connect(g).connect(audio.destination);o.start(t);o.stop(t+dur+.01);}catch{}
}
function cue(n){
 if(n===1)tone(540,300,.12);
 if(n===2){tone(330,590,.12);tone(570,810,.2,.04,.1);}
 if(n===3)tone(245,160,.17);
 if(n===4){tone(170,75,.07,.075,0,'triangle');tone(600,320,.06,.03,.055);}
 if(n===5){tone(130,52,.10,.10);tone(520,270,.07,.04,.065);}
 if(n===6){[392,494,587,784].forEach((v,i)=>tone(v,v*1.003,.28,.045,i*.095));}
}
function pushStage(){if(stage)stage.updateScene(data);}
function setScene(n,focus=false){
 clearTimeout(waitTimer);heldAt=null;activePointer=null;dragValue=0;lastTick=0;
 const def=scenes[n];Object.assign(data,{scene:n,phase:def.phase,hold:0});
 if(n===0){data.lumbar=0;data.foot=0;}
 if(n===3)data.lumbar=1;
 if(n===4)data.foot=.48;
 if(n>=5)data.foot=1;
 document.body.dataset.scene=String(n);bulletin(n);$('#kicker').textContent=def.section;$('#titleA').textContent=def.a;$('#titleB').textContent=def.b;$('#desc').textContent=def.copy;
 ops.replaceChildren();
 if(n===2||n===3||n===4){
  const label=document.createElement('label');label.className='rangelabel';label.htmlFor='motion';
  const name=document.createElement('span');name.textContent=def.action;const value=document.createElement('output');value.className='value';value.id='currentValue';value.textContent='0%';
  label.append(name,value);const input=document.createElement('input');input.type='range';input.id='motion';input.min='0';input.max='100';input.step='1';input.value='0';input.setAttribute('aria-describedby','inputHint');
  const hint=document.createElement('span');hint.className='hint';hint.id='inputHint';hint.textContent='可拖动椅子上的标记，也可用滑块或方向键。';
  ops.append(label,input,hint);
  input.addEventListener('input',()=>{const v=Number(input.value)/100;dragValue=v;value.textContent=Math.round(v*100)+'%';input.style.setProperty('--percent',value.textContent);
   if(n===2)data.lumbar=v;if(n===3)data.foot=.48*v;if(n===4)data.foot=.48+.52*v;
   const part=Math.floor(v*8);if(part!==lastTick){lastTick=part;tone(n===4?280:130,n===4?180:80,.037,.026,0,'triangle');}
   pushStage();clearTimeout(waitTimer);
   if(v===1){hint.textContent=n===2?'腰托已跟随到位。':n===3?'导轨已拉出。':'承托面已翻起。';waitTimer=setTimeout(()=>{if(data.scene===n&&dragValue===1)setScene(n+1,true);},600);}
  });
 }else{
  const button=document.createElement('button');button.className='primary';button.id='action';button.type='button';
  const name=document.createElement('span');name.textContent=def.action;const arrow=document.createElement('b');arrow.textContent=n===1?'0.0 s':n===6?'↺':'↗';button.append(name,arrow);ops.append(button);
  if(n===1){
   button.classList.add('progress');button.setAttribute('aria-describedby','inputHint');
   const hint=document.createElement('span');hint.className='hint';hint.id='inputHint';hint.textContent='按住椅上标记、按钮或空格键。松开会重新计时。';ops.append(hint);
   button.addEventListener('pointerdown',e=>{if(e.button!==0||activePointer!==null)return;e.preventDefault();button.focus({preventScroll:true});activePointer=e.pointerId;button.setPointerCapture(e.pointerId);beginHold();});
   button.addEventListener('pointerup',e=>{if(e.pointerId===activePointer)endHold();});
   button.addEventListener('pointercancel',cancelHold);button.addEventListener('lostpointercapture',()=>{if(heldAt!==null)cancelHold();});
   button.addEventListener('keydown',e=>{if(e.code==='Space'||e.key==='Enter'){e.preventDefault();if(!e.repeat)beginHold();}});
   button.addEventListener('keyup',e=>{if(e.code==='Space'||e.key==='Enter'){e.preventDefault();endHold();}});
   button.addEventListener('blur',cancelHold);
  }else button.addEventListener('click',()=>setScene(n===6?0:n+1,true));
 }
 $('#steps').replaceChildren(...phases.map((name,i)=>{const el=document.createElement('span');el.className='step '+(i<n?'done':i===n?'now':'');if(i===n)el.setAttribute('aria-current','step');el.append(document.createElement('i'),document.createTextNode(name));return el;}));
 status.textContent=def.section+'。'+def.copy;pushStage();cue(n);
 if(focus)ops.querySelector('button,input')?.focus({preventScroll:true});
}
function beginHold(){if(data.scene!==1||heldAt!==null)return;heldAt=performance.now();tone(200,90,.07,.08,0,'triangle');}
function holdAppearance(f){data.hold=f;const el=$('#action');if(el&&data.scene===1){el.style.setProperty('--hold',f);el.lastElementChild.textContent=(f*3).toFixed(1)+' s';}pushStage();}
function cancelHold(){if(data.scene!==1)return;heldAt=null;activePointer=null;holdAppearance(0);}
function endHold(){if(heldAt===null)return;if(performance.now()-heldAt>=3000){setScene(2,true);}else{cancelHold();const msg=$('#inputHint');if(msg)msg.textContent='刚才松开了，再持续按足三秒。';}}
bindHotspot(data,beginHold,endHold,cancelHold);
window.addEventListener('blur',cancelHold);document.addEventListener('visibilitychange',()=>{if(document.hidden)cancelHold();});
$('#sound').addEventListener('click',()=>{sound=!sound;$('#sound').textContent=sound?'声音开':'声音关';$('#sound').setAttribute('aria-pressed',String(sound));tone(400,570,.13);});
const modal=$('#screen'),video=modal.querySelector('video'),format=$('#format');
function openVideo(){cancelHold();format.value=innerWidth<781?'tall':'wide';video.src='film/'+format.value+'.mp4';modal.showModal();video.play().catch(()=>{});}
$('#watch').addEventListener('click',openVideo);$('#closeVideo').addEventListener('click',()=>modal.close());modal.addEventListener('close',()=>{video.pause();video.removeAttribute('src');video.load();});
format.addEventListener('change',()=>{video.src='film/'+format.value+'.mp4';video.play().catch(()=>{});});
setScene(0);
try{stage=makeStage();stage.updateScene(data);}catch(err){$('#fallback').hidden=false;console.error(err);}
let lastRender=-1;
function frame(now){
 if(heldAt!==null){const f=Math.min(1,(now-heldAt)/3000);holdAppearance(f);const mark=Math.floor(f*3);if(mark>lastTick&&mark<3){lastTick=mark;tone(460+mark*110,410+mark*110,.065,.045);}if(f>=1)setScene(2,true);}
 if(stage&&!modal.open&&!document.hidden&&(now-lastRender>=1000/30-1)){stage.render(now);lastRender=now;}
 requestAnimationFrame(frame);
}
requestAnimationFrame(frame);
window.x7Status=()=>({...data,holdActive:heldAt!==null,geometry:stage?.readPose()||null});
