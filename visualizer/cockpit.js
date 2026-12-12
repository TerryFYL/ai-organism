const byId = id => document.getElementById(id);
const stage = byId('stage'), labels = byId('labels');
const organs = [
  ['Hippocampus & 0-Token Doctor',0,17.4,.7,'#bfa6ff',0,0],
  ['Dual-Timescale Regulator',-.85,13.65,1,'#75cfff',0,1],
  ['Core Spine / SQLite Ledger',0,11.85,.3,'#ffe1a4',0,2],
  ['Detachable Egress Policy Shell',2.64,14.94,.4,'#77f4d9',1,0],
  ['Half-Open Circuit Breaker',.78,13.4,1.1,'#ff896f',1,1],
  ['Atomic Quota Atlas',.68,10.1,1,'#ffbe58',1,2]
];
let showAll = false, drag;
const markers = organs.map(([name,x,y,z,color,side,row]) => {
  const button = document.createElement('button'), pill = document.createElement('div');
  const line = document.createElementNS('http://www.w3.org/2000/svg','path');
  byId('nodes').append(button,pill);
  byId('lines').append(line);
  button.className = 'node';
  button.setAttribute('aria-label',name);
  button.setAttribute('aria-pressed','false');
  pill.className = 'pill';
  pill.textContent = name;
  for(const el of [button,pill]) el.style.setProperty('--tint',color);
  line.setAttribute('stroke',color);
  line.setAttribute('stroke-opacity','.7');
  line.setAttribute('fill','none');
  let pinned = false, hover = false;
  function reveal(){
    const visible = pinned || hover || showAll;
    pill.hidden = !visible;
    line.style.display = visible ? '' : 'none';
    button.setAttribute('aria-pressed',String(pinned));
  }
  button.onmouseenter = button.onfocus = () => {hover=true; reveal()};
  button.onmouseleave = button.onblur = () => {hover=false; reveal()};
  button.onclick = () => {pinned=!pinned; reveal()};
  function layout(){
    const [cx,cy] = project(x,y,z);
    const w = Math.min(216,(width-unit*18.6)/2-8);
    const px = side ? width-w-3 : 3;
    const py = height/2 + (row-1)*Math.min(115,height*.24) - Math.min(42,height*.06);
    button.style.left = cx+'px';
    button.style.top = cy+'px';
    Object.assign(pill.style,{left:px+'px',top:py+'px',width:w+'px'});
    const end = side ? px : px+w;
    line.setAttribute('d','M'+cx+' '+cy+' L'+(end+(side?-14:14))+' '+py+' H'+end);
    reveal();
  }
  return {button,layout,reveal};
});
function draw(){
  renderBody();
  markers.forEach(m=>m.layout());
}
function resize(){
  width = stage.clientWidth; height = stage.clientHeight;
  const margin = Math.min(216, Math.max(84,width*.205));
  unit = Math.min((height-36)/22,(width-2*margin-16)/18.6);
  diagram(); draw();
}
new ResizeObserver(resize).observe(stage);
labels.onclick = () => {
  showAll = !showAll;
  labels.textContent = showAll ? 'Hide All Labels' : 'Show All Labels';
  labels.setAttribute('aria-pressed',String(showAll));
  markers.forEach(m=>m.reveal());
};
stage.onpointerdown = e => {
  if(e.target !== stage) return;
  drag = [e.clientX,yaw];
  stage.setPointerCapture(e.pointerId);
};
stage.onpointermove = e => {
  if(!drag) return;
  yaw = Math.max(-1.15, Math.min(1.15,drag[1]+(e.clientX-drag[0])/180));
  draw();
};
stage.onlostpointercapture = () => {drag=null};
byId('reset').onclick = () => {yaw=0; draw()};

const metrics = ['Correct Service Rate','Outage Blast Requests','Calibration Brier',
                 'Budget Remaining','Breaker State'].map((name,i)=>{
  const box = document.createElement('div');
  const color = ['#67ebd2','#ff9d88','#89caff','#edc184','#ddd0ff'][i];
  box.className = 'metric';
  box.style.setProperty('--tint',color);
  box.textContent = name;
  const value = document.createElement('strong'), chart = document.createElement('canvas');
  chart.width = 300; chart.height = 80;
  box.append(value,chart);
  byId('metrics').append(box);
  return {value,ctx:chart.getContext('2d'),color};
});
const scrub = byId('scrub'), select = byId('controller'), play = byId('play');
let data = window.demo, animation;
function update(){
  const frames = data.series[select.value], tick = Number(scrub.value);
  const [,rate,blast,brier,left,state] = frames[tick];
  const values = [tick ? (100*rate).toFixed(1)+'%' : '—',blast,
                  tick ? brier.toFixed(4) : '—',left.toFixed(2),state.replace('_',' ').toUpperCase()];
  const levels = [rate,1-brier,tick/1000,1-blast/100,state==='closed' ? .15 : 1,left/20];
  markers.forEach(({button},i)=>button.style.setProperty('--power',6+levels[i]*18+'px'));
  byId('time').textContent = 'TICK '+tick+' / 1000';
  metrics.forEach(({value,ctx,color},i)=>{
    value.textContent = values[i];
    ctx.clearRect(0,0,300,80);
    ctx.strokeStyle = color; ctx.lineWidth = 3;
    ctx.beginPath();
    for(let j=0;j<=tick;j++){
      const v = frames[j][i+1];
      const normalized = i===4 ? {open:1,half_open:.5,closed:0}[v] :
        v/[1,Math.max(frames[1000][2],1),1,20][i];
      ctx.lineTo(300*j/1000,76-72*normalized);
    }
    ctx.stroke();
  });
  byId('hash').textContent = 'protocol_sha256  '+data.protocol_sha256;

}
function pause(){
  cancelAnimationFrame(animation);
  animation = null;
  play.textContent = '▶  Play';
}
play.onclick = () => {
  if(animation) return pause();
  if(+scrub.value===1000) scrub.value=0;
  const start = performance.now(), from = +scrub.value;
  play.textContent = 'Ⅱ  Pause';
  function advance(now){
    scrub.value = Math.min(1000,from+Math.floor((now-start)/40));
    update();
    if(+scrub.value===1000) pause();
    else animation=requestAnimationFrame(advance);
  }
  animation=requestAnimationFrame(advance);
};
scrub.oninput = () => {pause(); update()};
select.onchange = update;
resize(); update(); accelerate();
if(location.protocol!=='file:'){
  fetch('./telemetry_demo.json').then(r=>r.json()).then(d=>{
    if(d.synthetic===true && d.protocol_sha256===window.demo.protocol_sha256){
      data=d; update();
    }
  }).catch(()=>{}); // Keep the bundled seed-zero trace when offline.
}
