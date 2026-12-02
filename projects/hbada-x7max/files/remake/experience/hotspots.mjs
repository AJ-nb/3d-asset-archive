// The visible marker follows the mesh. The HTML controls expose the same actions to the keyboard.
export function bindHotspot(state,startHold,stopHold,abortHold){
 const hit=document.querySelector('#tag');
 let active=null;
 hit.addEventListener('pointerdown',event=>{
  const scene=state.scene;
  if(event.button!==0||active||scene<1||scene>4)return;
  event.preventDefault();event.stopPropagation();
  const input=document.querySelector('#motion');
  active={id:event.pointerId,x:event.clientX,y:event.clientY,scene,initial:input?Number(input.value):0};
  hit.setPointerCapture(event.pointerId);
  if(scene===1)startHold();
 });
 hit.addEventListener('pointermove',event=>{
  if(!active||event.pointerId!==active.id||active.scene!==state.scene||active.scene===1)return;
  const input=document.querySelector('#motion');if(!input)return;
  const dx=event.clientX-active.x,dy=event.clientY-active.y;
  const delta=active.scene===4?-dy:active.scene===3?-dx:dx;
  const length=Math.min(160,Math.max(70,hit.parentElement.getBoundingClientRect().width*.21));
  input.value=String(Math.min(100,Math.max(0,Math.round(active.initial+100*delta/length))));
  input.dispatchEvent(new Event('input',{bubbles:true}));
 });
 function release(event,cancelled){
  if(!active||event.pointerId!==active.id)return;
  const prior=active;active=null;
  if(prior.scene===1&&state.scene===1){if(cancelled)abortHold();else stopHold();}
  if(hit.hasPointerCapture(event.pointerId))hit.releasePointerCapture(event.pointerId);
 }
 hit.addEventListener('pointerup',e=>release(e,false));hit.addEventListener('pointercancel',e=>release(e,true));hit.addEventListener('lostpointercapture',e=>release(e,true));
 window.addEventListener('blur',()=>{if(active?.scene===1)abortHold();active=null;});
}
