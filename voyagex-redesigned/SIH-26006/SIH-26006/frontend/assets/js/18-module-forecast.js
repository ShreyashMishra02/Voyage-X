"use strict";
/* ---------- MODULE 1: FREIGHT FORECAST PAGE ---------- */
let forecastRan = false;
let chartForecastMain, lastForecastResult;
async function runForecast(){
  forecastRan = true;
  const origin = document.getElementById('fOrigin').value;
  const dest = document.getElementById('fDest').value;
  const cargo = document.getElementById('fCargo').value;
  const vclass = document.getElementById('fVessel').value;
  const fuel = +document.getElementById('fFuel').value;
  const cong = +document.getElementById('fCong').value;
  const seas = +document.getElementById('fSeas').value;
  let apiForecast = null;
  try{
    const response = await fetch('/api/forecast', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({origin, destination:dest, cargo, vessel_class:vclass, fuel_change:fuel, congestion:cong, seasonality:seas})});
    if(!response.ok) throw new Error('Forecast service unavailable');
    apiForecast = await response.json();
  }catch(error){ console.warn('Using browser forecast fallback:', error); }
  document.getElementById('fFuelVal').textContent = (fuel>=0?'+':'')+fuel+'%';
  document.getElementById('fCongVal').textContent = cong+'%';
  document.getElementById('fSeasVal').textContent = ['Low','Normal','High'][seas];
  document.getElementById('fChartTitle').textContent = `${vclass} · ${origin.split(',')[0]} → ${dest}`;

  const seedStr = origin+dest+cargo+vclass;
  const base = baseRateByClass[vclass];
  const {series, driftPerDay} = apiForecast ? {series:apiForecast.series, driftPerDay:apiForecast.drift_per_day} : generateFreightSeries(seedStr, base, 90, fuel, cong, seas);
  const {forecast, slopePctOver30} = apiForecast ? {forecast:apiForecast.forecast, slopePctOver30:apiForecast.slope_pct_over_30} : forecastForward(series, driftPerDay, 90, cong);
  lastForecastResult = {series, forecast, slopePctOver30, origin, dest, cargo, vclass, base};

  const c = themeColors();
  const histLabels = series.map((_,i)=>'D-'+(90-i));
  const foreLabels = forecast.map(f=>'D+'+f.day);
  const labels = histLabels.concat(foreLabels);
  const histData = series.concat(Array(forecast.length).fill(null));
  const foreData = Array(series.length-1).fill(null).concat([series[series.length-1]]).concat(forecast.map(f=>f.mean));
  const bandHigh = Array(series.length).fill(null).concat(forecast.map(f=>f.high));
  const bandLow = Array(series.length).fill(null).concat(forecast.map(f=>f.low));

  const ctx = document.getElementById('chartForecastMain');
  if(chartForecastMain) chartForecastMain.destroy();
  chartForecastMain = new Chart(ctx, {
    type:'line',
    data:{ labels, datasets:[
      {label:'Confidence band', data:bandHigh, borderWidth:0, backgroundColor:'rgba(255,150,64,0.12)', fill:'+1', pointRadius:0, tension:.3},
      {label:'low', data:bandLow, borderWidth:0, backgroundColor:'rgba(255,150,64,0.12)', fill:false, pointRadius:0, tension:.3},
      {label:'Historical', data:histData, borderColor:c.teal, backgroundColor:c.teal, tension:.3, pointRadius:0, borderWidth:2},
      {label:'Forecast', data:foreData, borderColor:c.signal, borderDash:[5,4], backgroundColor:c.signal, tension:.3, pointRadius:0, borderWidth:2},
    ]},
    options:{ responsive:true, maintainAspectRatio:true, aspectRatio:2.4,
      plugins:{ legend:{display:false}, tooltip:{mode:'index', intersect:false} },
      scales:{ x:{ grid:{color:c.line}, ticks:{color:c.steel, maxTicksLimit:8, font:{family:'IBM Plex Mono', size:10}} },
        y:{ grid:{color:c.line}, ticks:{color:c.steel, font:{family:'IBM Plex Mono', size:10}, callback:v=>'$'+v.toFixed(0)} } } }
  });

  const routeLabel = `${origin.split(',')[0]} → ${dest}`;
  const today = new Date();
  const checkpoints = [0, 14, 29, 59, 89];
  const rows = checkpoints.map(d=>{
    const date = new Date(today); date.setDate(date.getDate()+d);
    const cur = series[series.length-1];
    const pred = d===0 ? cur : forecast[Math.min(d,forecast.length)-1].mean;
    return `<tr><td>${date.toLocaleDateString('en-IN',{month:'short',day:'numeric'})}</td><td>${routeLabel}</td><td>$${cur.toFixed(2)}/t</td><td>$${pred.toFixed(2)}/t</td></tr>`;
  });
  document.getElementById('forecastTableBody').innerHTML = rows.join('');

  const dir = slopePctOver30 >= 0 ? 'up' : 'down';
  document.getElementById('forecastAnswer').innerHTML = `
    <div class="answer-card"><span>Current rate</span><b>$${series[series.length-1].toFixed(2)}/t</b><small>${vclass}, today</small></div>
    <div class="answer-card"><span>30-day forecast</span><b class="${dir==='up'?'up':'down'}" style="color:var(--${dir==='up'?'good':'danger'})">$${forecast[29].mean.toFixed(2)}/t</b><small>${dir==='up'?'▲':'▼'} ${Math.abs(slopePctOver30).toFixed(1)}% projected</small></div>
    <div class="answer-card"><span>90-day forecast</span><b>$${forecast[89].mean.toFixed(2)}/t</b><small>confidence narrows with time, band shown on chart</small></div>
    <div class="answer-card"><span>Model factors</span><b style="font-size:13px;">Fuel ${fuel>=0?'+':''}${fuel}% · Congestion ${cong}% · Season ${['Low','Normal','High'][seas]}</b><small>adjustable on the left</small></div>`;
}
['fOrigin','fDest','fCargo','fVessel'].forEach(id=>{ const el=document.getElementById(id); if(el) el.addEventListener('change', runForecast); });
['fFuel','fCong','fSeas'].forEach(id=>{ const el=document.getElementById(id); if(el) el.addEventListener('input', runForecast); });
const runForecastBtnEl = document.getElementById('runForecastBtn');
if(runForecastBtnEl) runForecastBtnEl.addEventListener('click', runForecast);

