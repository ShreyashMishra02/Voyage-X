"use strict";
/* ---------- PORTS STATS (used by Leaflet map click) ---------- */
const portStats = {
  'Gangavaram':{state:'Andhra Pradesh · Deep-water port', wait:'1.8 days', draft:'20.2 m', anchorage:'Deep-water berths', rail:'Yes', cargo:['Coal','Iron ore','Limestone']},
  'Haldia':{state:'West Bengal · Major port', wait:'2.9 days', draft:'11.5 m', anchorage:'Sandheads', rail:'Yes', cargo:['Coal','Liquid bulk','Containers']},
  'Paradip':{state:'Odisha · Major port', wait:'3.2 days', draft:'18.1 m', anchorage:'Outer roads', rail:'Yes', cargo:['Iron ore','Coking coal','Limestone']},
  'Visakhapatnam':{state:'Andhra Pradesh · Major port', wait:'1.8 days', draft:'17.0 m', anchorage:'Inner harbour', rail:'Yes', cargo:['Iron ore','Coal','Steel']},
  'Gopalpur':{state:'Odisha · Intermediate port', wait:'2.6 days', draft:'14.5 m', anchorage:'Outer anchorage', rail:'Limited', cargo:['Coal','Bauxite','Alumina']},
  'Dhamra':{state:'Odisha · Deep-water port', wait:'1.6 days', draft:'18.5 m', anchorage:'Deep-water channel', rail:'Yes', cargo:['Coal','Iron ore pellets','Limestone']},
  'Sagar–Sandheads':{state:'West Bengal · Pilot / transshipment point', wait:'4.5 days', draft:'9.0 m', anchorage:'Sandheads pilot station', rail:'No — lighterage only', cargo:['Coal','Bagged cargo','Project cargo']},
};
const portDetail = document.getElementById('portDetail');
function selectPort(name){
  const p = portStats[name];
  if(!p){ portDetail.innerHTML = `<div class="pd-name">${name}</div><div class="pd-state mono">Overseas load port</div><p style="color:var(--steel);font-size:13.5px;margin-top:10px;">Click its marker on the map for live weather. Berth/draft stats shown here are tracked for East Coast India discharge ports.</p>`; return; }
  portDetail.innerHTML = `
    <div class="pd-name">${name}</div>
    <div class="pd-state mono">${p.state}</div>
    <div class="pd-stats">
      <div class="pd-stat"><span>Berth wait</span><b>${p.wait}</b></div>
      <div class="pd-stat"><span>Max draft</span><b>${p.draft}</b></div>
      <div class="pd-stat"><span>Anchorage</span><b>${p.anchorage}</b></div>
      <div class="pd-stat"><span>Rail evacuation</span><b>${p.rail}</b></div>
    </div>
    <div class="pd-cargo">${p.cargo.map(c=>`<span>${c}</span>`).join('')}</div>`;
}
selectPort('Paradip');

