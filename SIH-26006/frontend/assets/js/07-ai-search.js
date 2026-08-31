"use strict";
/* ---------- AI SEARCH ---------- */
const aiInput = document.getElementById('aiSearchInput');
const aiResults = document.getElementById('aiResults');
const placeholderQueries = [
  'e.g. Panamax for coking coal, Newcastle to Paradip, laycan next 15 days',
  'e.g. Capesize iron ore, Nacala to Gangavaram, next 30 days',
  'e.g. Supramax grain, US Gulf to Dhamra, flexible laycan',
];
let phIdx = 0;
if(!reduceMotion){
  setInterval(()=>{ phIdx = (phIdx+1)%placeholderQueries.length; aiInput.setAttribute('placeholder', placeholderQueries[phIdx]); }, 4200);
}

const mockFleet = {
  default: [
    {vclass:'Panamax', name:'MV Coral Horizon', info:'Open Newcastle · 02 Sep', rate:'$18.20/t', conf:'86% confidence'},
    {vclass:'Panamax', name:'MV Silver Meridian', info:'Open Gladstone · 04 Sep', rate:'$18.60/t', conf:'81% confidence'},
    {vclass:'Capesize', name:'MV Iron Cadence', info:'Open Nacala · 05 Sep', rate:'$21.60/t', conf:'89% confidence'},
  ],
  coal: [
    {vclass:'Panamax', name:'MV Coral Horizon', info:'Open Newcastle · 02 Sep · laycan fits', rate:'$18.20/t', conf:'88% confidence'},
    {vclass:'Panamax', name:'MV Steel Dawn', info:'Open Newcastle · 06 Sep', rate:'$18.75/t', conf:'82% confidence'},
    {vclass:'Kamsarmax', name:'MV Orion Pride', info:'Open Gladstone · 03 Sep', rate:'$19.10/t', conf:'79% confidence'},
  ],
  iron: [
    {vclass:'Capesize', name:'MV Iron Cadence', info:'Open Nacala · 05 Sep · laycan fits', rate:'$21.60/t', conf:'90% confidence'},
    {vclass:'Capesize', name:'MV Atlantic Forge', info:'Open Ponta da Madeira · 09 Sep', rate:'$22.10/t', conf:'84% confidence'},
  ],
  grain: [
    {vclass:'Supramax', name:'MV Bengal Trader', info:'Open Hampton Roads · 07 Sep', rate:'$24.40/t', conf:'77% confidence'},
    {vclass:'Supramax', name:'MV Gulf Aster', info:'Open New Orleans · 10 Sep', rate:'$25.10/t', conf:'75% confidence'},
  ],
  steel: [
    {vclass:'Handysize', name:'MV Coastal Vega', info:'Open Vostochny · 08 Sep', rate:'$19.40/t', conf:'83% confidence'},
    {vclass:'Handysize', name:'MV Cape Sentinel', info:'Open Durban · 11 Sep', rate:'$19.85/t', conf:'80% confidence'},
  ]
};
function pickFleet(q){
  q = q.toLowerCase();
  if(q.includes('coal')) return mockFleet.coal;
  if(q.includes('iron')) return mockFleet.iron;
  if(q.includes('grain')) return mockFleet.grain;
  if(q.includes('steel')) return mockFleet.steel;
  return mockFleet.default;
}
function runAiSearch(query){
  if(!query.trim()){ toast('Describe a cargo, route, or laycan to search.', true); return; }
  aiResults.classList.remove('hidden');
  aiResults.innerHTML = `<div class="skeleton"></div><div class="skeleton"></div><div class="skeleton"></div>`;
  setTimeout(()=>{
    const results = pickFleet(query);
    aiResults.innerHTML = results.map((r,i)=>`
      <div class="ai-result-row" style="animation-delay:${i*0.08}s">
        <span class="vclass mono">${r.vclass}</span>
        <div class="vinfo"><b>${r.name}</b><span>${r.info}</span></div>
        <div class="vrate"><b>${r.rate}</b><span>indicative</span></div>
        <span class="confidence">${r.conf}</span>
      </div>`).join('');
  }, 700);
}
aiInput.addEventListener('keydown', e=>{ if(e.key==='Enter') runAiSearch(aiInput.value); });
document.querySelectorAll('.ai-chip').forEach(chip=>{
  chip.addEventListener('click', ()=>{
    aiInput.value = chip.dataset.query;
    runAiSearch(chip.dataset.query);
  });
});
document.getElementById('heroAskAi').addEventListener('click', ()=>{
  document.getElementById('ai-search').scrollIntoView({behavior: reduceMotion?'auto':'smooth'});
  setTimeout(()=>aiInput.focus(), 400);
});

