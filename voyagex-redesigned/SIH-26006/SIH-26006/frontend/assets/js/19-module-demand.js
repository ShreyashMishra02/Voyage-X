"use strict";
/* ---------- MODULE 2: CARGO DEMAND PAGE ---------- */
let demandRan = false;
let chartDemandMain, lastDemandResult;
async function runDemand(){
  demandRan = true;
  const cargo = document.getElementById('dCargo').value;
  const current = +document.getElementById('dCurrent').value || 500000;
  const vol = +document.getElementById('dVol').value;
  const grow = +document.getElementById('dGrow').value;
  let apiDemand = null;
  try{
    const response = await fetch('/api/demand', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({cargo, current, volatility:vol, growth:grow})});
    if(!response.ok) throw new Error('Demand service unavailable');
    apiDemand = await response.json();
  }catch(error){ console.warn('Using browser demand fallback:', error); }
  document.getElementById('dVolVal').textContent = ['Low','Medium','High'][vol];
  document.getElementById('dGrowVal').textContent = (grow>=0?'+':'')+grow+'%/mo';

  const rand = seedFromString(cargo+current);
  const volAmp = [0.03,0.08,0.15][vol];
  let hist = [];
  let v = current * (1 - grow/100*8);
  for(let i=0;i<8;i++){
    const season = Math.sin((i/6)*Math.PI) * current * 0.05;
    v = v*(1+grow/100) + season + (rand()-0.5)*current*volAmp;
    hist.push(Math.max(0,v));
  }
  hist[hist.length-1] = current;
  let future = [];
  let f = current;
  for(let i=1;i<=6;i++){
    const season = Math.sin(((8+i)/6)*Math.PI) * current * 0.05;
    f = f*(1+grow/100) + season*0.6;
    future.push(Math.max(0,f));
  }
  if(apiDemand){ hist = apiDemand.history; future = apiDemand.future; }
  lastDemandResult = {hist, future, cargo, current};

  const c = themeColors();
  const months = ['M-7','M-6','M-5','M-4','M-3','M-2','M-1','Now','M+1','M+2','M+3','M+4','M+5','M+6'];
  const histData = hist.concat(Array(6).fill(null));
  const foreData = Array(7).fill(null).concat([current]).concat(future);

  const ctx = document.getElementById('chartDemandMain');
  if(chartDemandMain) chartDemandMain.destroy();
  chartDemandMain = new Chart(ctx, {
    type:'bar',
    data:{ labels:months, datasets:[
      {label:'Actual', data:histData, backgroundColor:c.teal, borderRadius:4, maxBarThickness:28},
      {label:'Forecast', data:foreData, backgroundColor:c.signal, borderRadius:4, maxBarThickness:28},
    ]},
    options:{ responsive:true, maintainAspectRatio:true, aspectRatio:2.3,
      plugins:{ legend:{display:false} },
      scales:{ x:{ grid:{display:false}, ticks:{color:c.steel, font:{family:'IBM Plex Mono', size:10}} },
        y:{ grid:{color:c.line}, ticks:{color:c.steel, font:{family:'IBM Plex Mono', size:9.5}, callback:v=>(v/1000).toFixed(0)+'k'} } } }
  });

  const next1 = future[0], next3 = future.slice(0,3).reduce((a,b)=>a+b,0), next6 = future.reduce((a,b)=>a+b,0);
  document.getElementById('demandAnswer').innerHTML = `
    <div class="answer-card"><span>Current run-rate</span><b>${Math.round(current).toLocaleString('en-IN')} t/mo</b></div>
    <div class="answer-card"><span>Next month</span><b>${Math.round(next1).toLocaleString('en-IN')} t</b><small>${next1>=current?'▲':'▼'} vs current</small></div>
    <div class="answer-card"><span>Next 3 months</span><b>${Math.round(next3).toLocaleString('en-IN')} t</b><small>total requirement</small></div>
    <div class="answer-card"><span>Next 6 months</span><b>${Math.round(next6).toLocaleString('en-IN')} t</b><small>total requirement</small></div>`;
}
['dCargo','dCurrent'].forEach(id=>document.getElementById(id).addEventListener('change', runDemand));
['dVol','dGrow'].forEach(id=>document.getElementById(id).addEventListener('input', runDemand));
document.getElementById('runDemandBtn').addEventListener('click', runDemand);

