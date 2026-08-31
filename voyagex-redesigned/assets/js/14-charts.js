"use strict";
/* ---------- CHARTS ---------- */
function themeColors(){
  const cs = getComputedStyle(document.documentElement);
  return {
    steel: cs.getPropertyValue('--steel').trim(),
    line: cs.getPropertyValue('--line').trim(),
    signal: cs.getPropertyValue('--signal').trim(),
    teal: cs.getPropertyValue('--teal').trim(),
    fog: cs.getPropertyValue('--fog').trim(),
  };
}
let forecastChart, portsChart;
function buildCharts(){
  const ctx1El = document.getElementById('chartForecast');
  const ctx2El = document.getElementById('chartPorts');
  if(!ctx1El && !ctx2El) return;
  const c = themeColors();
  const days = Array.from({length:12}, (_,i)=> 'D'+ (i*8+1));
  const actual = [17.8,18.0,17.6,18.2,18.4,18.1,null,null,null,null,null,null];
  const forecast = [null,null,null,null,18.4,18.6,18.9,19.1,18.8,19.3,19.6,19.4];
  const bandHigh = [null,null,null,null,18.4,19.3,19.8,20.2,20.0,20.6,21.1,21.0];
  const bandLow  = [null,null,null,null,18.4,17.9,18.0,18.1,17.7,18.0,18.1,17.9];

  if(ctx1El){
  const ctx1 = ctx1El;
  if(forecastChart) forecastChart.destroy();
  forecastChart = new Chart(ctx1, {
    type:'line',
    data:{ labels:days, datasets:[
      {label:'Confidence band', data:bandHigh, borderWidth:0, backgroundColor:'rgba(255,150,64,0.12)', fill:'+1', pointRadius:0, tension:.35},
      {label:'low', data:bandLow, borderWidth:0, backgroundColor:'rgba(255,150,64,0.12)', fill:false, pointRadius:0, tension:.35},
      {label:'Actual', data:actual, borderColor:c.teal, backgroundColor:c.teal, tension:.35, pointRadius:2, borderWidth:2},
      {label:'Forecast', data:forecast, borderColor:c.signal, backgroundColor:c.signal, borderDash:[5,4], tension:.35, pointRadius:2, borderWidth:2},
    ]},
    options:{
      responsive:true, maintainAspectRatio:true, aspectRatio:2.1,
      plugins:{ legend:{display:false}, tooltip:{ mode:'index', intersect:false } },
      scales:{
        x:{ grid:{color:c.line}, ticks:{color:c.steel, font:{family:'IBM Plex Mono', size:10}} },
        y:{ grid:{color:c.line}, ticks:{color:c.steel, font:{family:'IBM Plex Mono', size:10}, callback:v=>'$'+v} }
      }
    }
  });
  }

  if(ctx2El){
  const ctx2 = ctx2El;
  if(portsChart) portsChart.destroy();
  portsChart = new Chart(ctx2, {
    type:'bar',
    data:{ labels:['Gangavaram','Haldia','Paradip','Vizag','Gopalpur','Dhamra','Sagar–Sandheads'],
      datasets:[{ data:[4.1,2.9,3.2,1.8,2.4,2.0,1.6], backgroundColor:c.signal, borderRadius:5, maxBarThickness:26 }] },
    options:{
      responsive:true, maintainAspectRatio:true, aspectRatio:2.1,
      plugins:{ legend:{display:false} },
      scales:{
        x:{ grid:{display:false}, ticks:{color:c.steel, font:{family:'IBM Plex Mono', size:9.5}} },
        y:{ grid:{color:c.line}, ticks:{color:c.steel, font:{family:'IBM Plex Mono', size:10}, callback:v=>v+'d'} }
      }
    }
  });
  }
}
if(window.Chart){ buildCharts(); } else { window.addEventListener('load', buildCharts); }

/* Rebuild charts on theme change so colors stay in sync */
const themeObserver = new MutationObserver(()=>{ if(window.Chart) buildCharts(); });
themeObserver.observe(document.documentElement, {attributes:true, attributeFilter:['data-theme']});

