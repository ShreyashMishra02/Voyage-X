"use strict";
/* ---------- TICKER ---------- */
const tickerData = [
  {label:'VFI Capesize', val:'1,842', dir:'up', chg:'▲2.1%'},
  {label:'VFI Panamax', val:'1,320', dir:'down', chg:'▼0.6%'},
  {label:'VFI Supramax', val:'1,104', dir:'up', chg:'▲0.9%'},
  {label:'Paradip berth wait', val:'3.2 days', dir:null},
  {label:'Vizag berth wait', val:'1.8 days', dir:null},
  {label:'Newcastle → Paradip C/T', val:'$18.40', dir:'up', chg:'▲'},
  {label:'Nacala → Gangavaram C/T', val:'$21.60', dir:'down', chg:'▼'},
  {label:'Bunker VLSFO Singapore', val:'$612/t', dir:'up', chg:'▲1.2%'},
];
function buildTicker(){
  const track = document.getElementById('tickerTrack');
  let html = '';
  for(let r=0;r<2;r++){
    tickerData.forEach(t=>{
      const dirClass = t.dir==='up' ? 'ticker-up' : t.dir==='down' ? 'ticker-down' : '';
      html += `<span class="ticker-item">${t.label} <b class="mono">${t.val}</b> ${t.chg?`<span class="${dirClass}">${t.chg}</span>`:''}</span>`;
    });
  }
  track.innerHTML = html;
}
buildTicker();

