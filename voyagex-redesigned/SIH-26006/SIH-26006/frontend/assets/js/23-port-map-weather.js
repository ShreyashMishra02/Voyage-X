"use strict";
/* ============================================================
   LEAFLET MAP + REAL WEATHER
   ============================================================ */
let leafletInited = false, leafletMapObj;
const portCoords = [
  {name:'Paradip', lat:20.2648, lng:86.6947, type:'discharge'},
  {name:'Visakhapatnam', lat:17.6868, lng:83.2185, type:'discharge'},
  {name:'Gangavaram', lat:17.6167, lng:83.2500, type:'discharge'},
  {name:'Gopalpur', lat:19.2648, lng:84.9161, type:'discharge'},
  {name:'Dhamra', lat:20.7833, lng:86.9833, type:'discharge'},
  {name:'Sagar–Sandheads', lat:21.6500, lng:88.0500, type:'discharge'},
  {name:'Haldia', lat:22.0333, lng:88.0667, type:'discharge'},
  {name:'Newcastle, AU', lat:-32.9283, lng:151.7817, type:'load'},
  {name:'Port Hedland, AU', lat:-20.3103, lng:118.5966, type:'load'},
  {name:'Hampton Roads, US', lat:36.9468, lng:-76.3300, type:'load'},
  {name:'Nacala, MZ', lat:-14.5624, lng:40.6720, type:'load'},
  {name:'Vostochny, RU', lat:42.7333, lng:133.0833, type:'load'},
  {name:'Taboneo, ID', lat:-3.3833, lng:114.5833, type:'load'},
];
function initLeafletMap(){
  const el = document.getElementById('leafletMap');
  if(!el || leafletInited || typeof L === 'undefined') return;
  leafletInited = true;
  leafletMapObj = L.map('leafletMap', {scrollWheelZoom:false}).setView([15, 60], 3);
  L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
    attribution: '&copy; OpenStreetMap contributors', maxZoom: 8
  }).addTo(leafletMapObj);
  portCoords.forEach(p=>{
    const icon = L.divIcon({className:'', html:`<div style="width:12px;height:12px;border-radius:50%;background:${p.type==='discharge'?'#39E9E1':'#4FC8E8'};border:2px solid #04141A;"></div>`, iconSize:[12,12]});
    const marker = L.marker([p.lat,p.lng], {icon}).addTo(leafletMapObj);
    marker.bindPopup(`<b>${p.name}</b><br>${p.type==='discharge'?'India East Coast · discharge':'Overseas · load port'}<br><span id="wx-${p.name.replace(/[^a-z]/gi,'')}">Loading weather…</span>`);
    marker.on('click', ()=>{ fetchPortWeather(p); selectPort(p.name); });
  });
}
async function fetchPortWeather(p){
  const elId = 'wx-' + p.name.replace(/[^a-z]/gi,'');
  try{
    const res = await fetch(`https://api.open-meteo.com/v1/forecast?latitude=${p.lat}&longitude=${p.lng}&current_weather=true`);
    const data = await res.json();
    const w = data.current_weather;
    setTimeout(()=>{
      const target = document.getElementById(elId);
      if(target && w) target.innerHTML = `${w.temperature}°C · wind ${w.windspeed} km/h`;
    }, 150);
  }catch(err){
    setTimeout(()=>{ const target = document.getElementById(elId); if(target) target.textContent = 'Weather unavailable (offline?)'; }, 150);
  }
}
if(!pageEls.home.classList.contains('hidden')) setTimeout(initLeafletMap, 300);

