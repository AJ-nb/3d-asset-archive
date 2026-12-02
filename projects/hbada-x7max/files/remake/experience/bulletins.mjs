export function makeBulletins(){
 const host=document.createElement('aside');host.className='dispatch';host.setAttribute('aria-hidden','true');
 const texts=[['23:57  /  制片','终稿发我一份。'],['23:58  /  剪辑','谁有最终版？']];
 for(const [k,v] of texts){const el=document.createElement('div');el.className='msg';el.append(document.createElement('small'),document.createElement('strong'));el.firstChild.textContent=k;el.lastChild.textContent=v;host.append(el);}
 document.querySelector('.shell').append(host);
 let timer=0;
 return function show(n){
  clearTimeout(timer);host.classList.remove('transmit','delivered');const first=host.firstChild;
  first.firstChild.textContent=n===6?'00:00  /  收件箱':texts[0][0];first.lastChild.textContent=n===6?'✓ 终稿已签收':texts[0][1];
  if(n===0||n===6){host.classList.toggle('delivered',n===6);timer=setTimeout(()=>host.classList.add('transmit'),n===0?550:150);}
 };
}