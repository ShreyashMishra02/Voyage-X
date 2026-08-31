"use strict";
/* ---------- MODULE 3: CHARTER OPTIMIZATION PAGE ---------- */
let charterRan = false;
async function runCharter(){
  charterRan = true;
  const routeStr = document.getElementById('cRoute').value;
  const volume = +document.getElementById('cVolume').value || 150000;
  const horizon = +document.getElementById('cHorizon').value;
  const [origin, dest] = routeStr.split(' → ');
  let apiCharter = null;
  try{
    const response = await fetch('/api/charter/optimise', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({route:routeStr, volume, horizon})});
    if(!response.ok) throw new Error('Charter service unavailable');
    apiCharter = await response.json();
  }catch(error){ console.warn('Using browser charter fallback:', error); }

  const classes = ['Capesize','Panamax','Supramax','Handysize'];
  const rows = apiCharter ? apiCharter.options.map(r=>({vclass:r.vessel_class, rateAtHorizon:r.rate_at_horizon, transitDays:r.transit_days, totalCost:r.total_cost, slopePctOver30:r.slope_pct_over_30, voyages:r.voyages})) : classes.map(vclass=>{
    const seedStr = routeStr+vclass;
    const base = baseRateByClass[vclass];
    const {series, driftPerDay} = generateFreightSeries(seedStr, base, 90, 4, 35, 1);
    const {forecast, slopePctOver30} = forecastForward(series, driftPerDay, 90, 35);
    const idx = Math.min(horizon, forecast.length)-1;
    const rateAtHorizon = forecast[idx].mean;
    const distanceNm = 3000 + (seedFromString(seedStr)()*5000);
    const transitDays = Math.round(distanceNm/380);
    const portCharges = volume * 0.35;
    const totalCost = rateAtHorizon*volume + portCharges;
    return {vclass, rateAtHorizon, transitDays, totalCost, slopePctOver30, series};
  }).sort((a,b)=>a.totalCost-b.totalCost);

  document.getElementById('vesselCompareBody').innerHTML = rows.map((r,i)=>`
    <tr><td class="${i===0?'best':''}">${r.vclass} · ${origin} → ${dest}${i===0?' ★':''}</td><td>${r.vclass}</td>
    <td>${r.transitDays}d</td><td>$${r.rateAtHorizon.toFixed(2)}/t</td>
    <td class="${i===0?'best':''}">$${(r.totalCost/1e6).toFixed(2)}M</td></tr>`).join('');

  const primary = rows.find(r=>r.vclass==='Panamax') || rows[0];
  const slope = primary.slopePctOver30;
  const banner = document.getElementById('recommendBanner');
  const reasons = document.getElementById('recommendReasons');
  let cls, title, sub, reasonList;
  if(slope >= 6){
    cls='go'; title='🟢 CHARTER NOW';
    sub = `Rates are projected to rise ~${slope.toFixed(1)}% over the next ${horizon} days — lock in before it gets worse.`;
    reasonList = [`Forecast shows a ${slope.toFixed(1)}% increase over ${horizon} days on the primary route.`,
      `Waiting exposes the full ${volume.toLocaleString('en-IN')}t position to a rising curve.`,
      `Recommendation: charter 100% of the position now.`];
  } else if(slope <= -6){
    cls='wait'; title='🔴 WAIT';
    sub = `Rates are projected to fall ~${Math.abs(slope).toFixed(1)}% over the next ${horizon} days — holding off likely saves money.`;
    reasonList = [`Forecast shows a ${Math.abs(slope).toFixed(1)}% decrease over ${horizon} days on the primary route.`,
      `Booking today would lock in a rate above where the curve is heading.`,
      `Recommendation: delay chartering, re-check the forecast weekly.`];
  } else {
    cls='partial';
    const pct = Math.max(30, Math.min(80, Math.round(50 + slope*3)));
    title=`🟡 PARTIAL CHARTER`;
    sub = `Charter ${pct}% capacity now, keep ${100-pct}% flexible — the ${horizon}-day trend is mixed (${slope>=0?'+':''}${slope.toFixed(1)}%).`;
    reasonList = [`Forecast trend is inside the ±6% neutral band (${slope.toFixed(1)}% over ${horizon} days) — not decisive either way.`,
      `Splitting the position caps downside if rates fall, without missing all of a rise.`,
      `Recommendation: charter ${pct}% of ${volume.toLocaleString('en-IN')}t now, hold ${100-pct}% for a follow-up fixture.`];
  }
  banner.className = 'recommend-banner ' + cls;
  document.getElementById('recommendTitle').textContent = title;
  document.getElementById('recommendSub').textContent = sub;
  reasons.innerHTML = '<ul style="padding-left:18px;">' + reasonList.map(r=>`<li style="margin-bottom:6px;">${r}</li>`).join('') + '</ul>';

  document.getElementById('charterAnswer').innerHTML = `
    <div class="answer-card"><span>Q: When to buy cargo?</span><b style="font-size:14px;">${slope<=-6?'Wait — buy after the dip':'Buy on schedule, do not delay'}</b></div>
    <div class="answer-card"><span>Q: How much to buy?</span><b style="font-size:14px;">${volume.toLocaleString('en-IN')} t this cycle</b><small>see Module 2 for month-by-month split</small></div>
    <div class="answer-card"><span>Q: When to charter?</span><b style="font-size:14px;">${title.replace(/^[^ ]+ /,'')}</b></div>
    <div class="answer-card"><span>Q: Most economical option?</span><b style="font-size:14px;">${rows[0].vclass}</b><small>$${(rows[0].totalCost/1e6).toFixed(2)}M total, incl. port charges</small></div>
    <div class="answer-card"><span>Q: Future transport cost?</span><b style="font-size:14px;">$${primary.rateAtHorizon.toFixed(2)}/t</b><small>Panamax, in ${horizon} days</small></div>`;
}
['cRoute','cVolume','cHorizon'].forEach(id=>document.getElementById(id).addEventListener('change', runCharter));
document.getElementById('runCharterBtn').addEventListener('click', runCharter);

