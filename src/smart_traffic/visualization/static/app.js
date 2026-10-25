'use strict';
const $ = id => document.getElementById(id);
const map = $('intersection'), ctx = map.getContext('2d');
const chart = $('history'), hc = chart.getContext('2d');
let state = null, session = null, running = false, busy = false, timer = null;
let sprites = new Map(), flights = [], lastFrame = performance.now();
const labels = ['Nord', 'Süd', 'Ost', 'West'];
const colors = ['#70d6bf', '#86b4de', '#ffc085', '#d3b4e7'];
const positions = [[354,238,Math.PI], [406,402,0], [462,294,-Math.PI/2], [298,346,Math.PI/2]];
const directions = [[0,1],[0,-1],[-1,0],[1,0]];

async function api(path, body) {
  const response = await fetch(path, {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(body)});
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || 'Verbindung fehlgeschlagen.');
  return data;
}
function pause() {
  running = false; clearTimeout(timer); timer = null;
  $('play').textContent = '▶ Starten'; $('status').textContent = 'Pausiert'; $('status').classList.remove('running');
}
function failure(error) { pause(); $('error').hidden = false; $('error').textContent = error.message; }
function setBusy(value) { busy = value; for (const id of ['play','reset','apply']) $(id).disabled = value; }
function settings() {
  return {session, rates:[+$('ns').value/60, +$('ns').value/60, +$('ew').value/60, +$('ew').value/60],
    green:+$('green').value, seed:+$('seed').value};
}
async function reset() {
  if (busy || !$('settings').reportValidity()) return;
  pause(); setBusy(true); $('error').hidden = true;
  try { const next = await api('/api/reset',settings()); session = next.session; sprites.clear(); flights=[]; accept(next); }
  catch (error) { failure(error); }
  finally { setBusy(false); }
}
function schedule() { if (running) timer = setTimeout(tick,1000 / +$('speed').value); }
async function tick() {
  if (!running || busy) return;
  setBusy(true);
  try { accept(await api('/api/step',{session})); }
  catch (error) { failure(error); }
  finally { setBusy(false); schedule(); }
}
$('play').addEventListener('click', () => {
  if (running) { pause(); return; }
  running = true; $('play').textContent='Ⅱ Pausieren'; $('status').textContent='Läuft'; $('status').classList.add('running'); tick();
});
$('reset').addEventListener('click',reset);
$('settings').addEventListener('submit',e => { e.preventDefault(); reset(); });
$('speed').addEventListener('input',() => { $('speed-value').textContent=$('speed').value+'×'; if (running && !busy) {clearTimeout(timer);schedule();} });
function rateLabels() { $('ns-value').textContent=$('ns').value+' / min'; $('ew-value').textContent=$('ew').value+' / min'; }
for(const id of ['ns','ew']) $(id).addEventListener('input',()=>{ $('scenario').value='custom';rateLabels(); });
$('scenario').addEventListener('change',()=>{
  if($('scenario').value==='balanced') {$('ns').value=15;$('ew').value=15;}
  if($('scenario').value==='rush') {$('ns').value=42;$('ew').value=12;}
  rateLabels();
});
function target(lane,index) {
  const [x,y,angle]=positions[lane], [dx,dy]=directions[lane];
  return {x:x-dx*index*27,y:y-dy*index*27,angle};
}
function accept(next) {
  state=next; const active = new Set();
  next.vehicles.forEach((lane,i)=>lane.forEach((vehicle,j)=>{
    active.add(vehicle.id); const t=target(i,j);
    if(!sprites.has(vehicle.id)) {const [dx,dy]=directions[i];sprites.set(vehicle.id,{...t,x:t.x-dx*60,y:t.y-dy*60,color:colors[vehicle.id%colors.length]});}
    Object.assign(sprites.get(vehicle.id),{tx:t.x,ty:t.y});
  }));
  next.departures.forEach(v=>{
    const p=sprites.get(v.id)||{...target(v.lane,0),color:colors[v.id%colors.length]};
    flights.push({...p,lane:v.lane,progress:0,duration:1000/+$('speed').value});
  });
  for(const id of sprites.keys()) if(!active.has(id)) sprites.delete(id);
  $('clock').textContent=String(Math.floor(next.elapsed/60)).padStart(2,'0')+':'+String(next.elapsed%60).padStart(2,'0');
  $('phase').textContent=next.phase==='clearance'?'Gelb / Räumung · keine Durchfahrt':(next.green_axis===0?'Nord / Süd':'Ost / West')+' · Grün';
  $('phase-dot').style.background=next.phase==='clearance'?'#ffb66f':'#5ed6bc';
  $('departed').textContent=next.departed; $('arrived').textContent=next.arrived;
  $('waiting').textContent=next.queues.reduce((a,b)=>a+b,0);
  $('mean').textContent=next.mean_departed_wait===null?'—':next.mean_departed_wait.toLocaleString('de-CH',{maximumFractionDigits:1})+' s';
  $('max').textContent=next.max_wait+' s'; $('total').textContent=next.total_wait.toLocaleString('de-CH')+' Fzg·s';
  $('lane-details').replaceChildren(...next.queues.map((n,i)=>{
    const row=document.createElement('div');row.className='lane-row';row.title=`${next.lane_departed[i]} durchgefahren · ${next.lane_wait[i]} Fahrzeugsekunden Wartezeit`;
    const label=document.createElement('span');label.textContent=labels[i];
    const bar=document.createElement('div');bar.className='bar';const fill=document.createElement('i');fill.style.width=Math.min(100,n/Math.max(10,...next.queues)*100)+'%';bar.append(fill);
    const count=document.createElement('strong');count.textContent=n;row.append(label,bar,count);return row;
  }));
  drawChart();
}
function rounded(x,y,w,h,r,color) {ctx.fillStyle=color;ctx.beginPath();ctx.roundRect(x,y,w,h,r);ctx.fill();}
function road() {
  ctx.fillStyle='#15262c';ctx.fillRect(0,0,760,640);
  ctx.strokeStyle='#1d3036';ctx.lineWidth=1;
  for(let x=0;x<760;x+=32){ctx.beginPath();ctx.moveTo(x,0);ctx.lineTo(x,640);ctx.stroke();}
  for(let y=0;y<640;y+=32){ctx.beginPath();ctx.moveTo(0,y);ctx.lineTo(760,y);ctx.stroke();}
  // Four quiet city blocks; the road remains the focus.
  for(const [x,y,w,h] of [[40,100,240,112],[482,90,228,128],[52,432,228,112],[490,431,210,108]]) {
    rounded(x,y,w,h,10,'#1b3036');ctx.strokeStyle='#294047';ctx.strokeRect(x+17,y+17,w-34,h-34);
    for(let k=0;k<3;k++) rounded(x+27+k*47,y+30,28,h-60,3,'#223b40');
  }
  ctx.fillStyle='#314148';ctx.fillRect(309,0,142,640);ctx.fillRect(0,249,760,142);
  ctx.fillStyle='#26373e';ctx.fillRect(318,0,124,640);ctx.fillRect(0,258,760,124);
  ctx.strokeStyle='#72817e';ctx.lineWidth=1.5;ctx.setLineDash([10,12]);
  for(const [x1,y1,x2,y2] of [[380,0,380,249],[380,391,380,640],[0,320,309,320],[451,320,760,320]]){ctx.beginPath();ctx.moveTo(x1,y1);ctx.lineTo(x2,y2);ctx.stroke();}ctx.setLineDash([]);
  ctx.strokeStyle='#899895';ctx.lineWidth=3;
  for(const [x1,y1,x2,y2] of [[322,249,377,249],[383,391,438,391],[451,262,451,317],[309,323,309,378]]){ctx.beginPath();ctx.moveTo(x1,y1);ctx.lineTo(x2,y2);ctx.stroke();}
  // Direction arrows in the approach lanes.
  ctx.fillStyle='#647a7d';ctx.font='22px sans-serif';ctx.textAlign='center';
  ctx.fillText('↓',354,115);ctx.fillText('↑',406,546);ctx.fillText('←',630,302);ctx.fillText('→',130,354);
  ctx.font='10px sans-serif';ctx.fillStyle='#829ca1';ctx.fillText('NORD',405,30);ctx.fillText('SÜD',350,615);ctx.fillText('WEST',40,300);ctx.fillText('OST',720,350);
  // Junction boundary.
  ctx.strokeStyle='#3b5055';ctx.lineWidth=1;ctx.strokeRect(318,258,124,124);
}
function signals() {
  const positions=[[302,231],[458,409],[469,241],[291,399]];
  positions.forEach(([x,y],i)=>{
    rounded(x-9,y-21,18,42,7,'#102025');
    const isGreen=state?.phase==='green' && (i<2?0:1)===(state?.green_axis??0);
    const yellow=state?.phase==='clearance' && state.clearance_remaining>=2 && (i<2?0:1)===state.green_axis;
    ['#ee8a7a','#ffbf77','#69dfb6'].forEach((color,j)=>{const lit=j===0?!isGreen&&!yellow:j===1?yellow:isGreen;ctx.beginPath();ctx.arc(x,y+(j-1)*11,3.4,0,Math.PI*2);ctx.fillStyle=lit?color:'#2c4146';ctx.fill();});
  });
}
function car(p) {
  ctx.save();ctx.translate(p.x,p.y);ctx.rotate(p.angle);ctx.shadowBlur=6;ctx.shadowColor='#0006';
  rounded(-7,-11,14,23,4,p.color);ctx.shadowBlur=0;
  rounded(-5,-6,10,5,1,'#233d47');rounded(-5,4,10,3,1,'#38515a');
  ctx.fillStyle='#fff0c4';ctx.fillRect(-6,-10,3,2);ctx.fillRect(3,-10,3,2);ctx.restore();
}
function drawChart() {
  const w=chart.width,h=chart.height;hc.clearRect(0,0,w,h);
  const history=state?.history||[],maximum=Math.max(10,...history.map(p=>Math.max(p.queues[0]+p.queues[1],p.queues[2]+p.queues[3])));
  hc.font='11px sans-serif';hc.textAlign='right';
  for(let i=0;i<=4;i++){const y=20+i*(h-55)/4;hc.strokeStyle='#e9eeeb';hc.beginPath();hc.moveTo(52,y);hc.lineTo(w-24,y);hc.stroke();hc.fillStyle='#82918e';hc.fillText(Math.round(maximum*(1-i/4)),42,y+4);}
  if(!history.length){hc.textAlign='center';hc.fillStyle='#81938d';hc.fillText('Starte die Simulation, um den Verlauf zu sehen.',w/2,h/2);return;}
  ['#3aa98d','#e49a51'].forEach((color,axis)=>{hc.strokeStyle=color;hc.lineWidth=2;hc.beginPath();history.forEach((p,i)=>{const x=52+i/Math.max(1,history.length-1)*(w-76),y=20+(1-(p.queues[axis*2]+p.queues[axis*2+1])/maximum)*(h-55);i?hc.lineTo(x,y):hc.moveTo(x,y);});hc.stroke();});
  hc.fillStyle='#82918e';hc.textAlign='left';hc.fillText(history[0].time+' s',52,h-10);hc.textAlign='right';hc.fillText(history.at(-1).time+' s',w-24,h-10);
}
function animate(now) {
  const dt=Math.min(100,now-lastFrame);lastFrame=now; road();
  for(const p of sprites.values()){const ease=1-Math.exp(-dt/Math.max(25,150/+$('speed').value));p.x+=(p.tx-p.x)*ease;p.y+=(p.ty-p.y)*ease;car(p);}
  for(const p of flights){p.progress+=dt/p.duration;const [dx,dy]=directions[p.lane];car({...p,x:p.x+dx*440*Math.min(1,p.progress),y:p.y+dy*440*Math.min(1,p.progress)});}
  flights=flights.filter(p=>p.progress<1);signals();
  if(state){ctx.font='bold 12px sans-serif';ctx.textAlign='center';ctx.fillStyle='#bdd0d0';[[284,190],[476,455],[524,230],[236,408]].forEach(([x,y],i)=>{ctx.fillText(state.queues[i]+' wartend',x,y);});}
  requestAnimationFrame(animate);
}
requestAnimationFrame(animate); reset();
