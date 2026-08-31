"use strict";
/* ============================================================
   DEMO FORECASTING ENGINE — placeholder only.
   ------------------------------------------------------------
   This file is a seeded, deterministic stand-in so every screen
   in the app has believable numbers to render. It is NOT the
   real freight-forecasting model described in the problem
   statement (time-series / regression / ML on historical rates,
   port congestion, commodity trends, etc).

   INTEGRATION POINT: swap the body of forecastForward() (and the
   calls to generateFreightSeries/seedFromString across
   18-module-forecast.js, 19-module-demand.js and
   20-module-charter.js) for a real call to your model service —
   e.g. `await fetch('/api/forecast', {...})` — once that model is
   ready. Everything downstream (charts, cards, tables) already
   consumes the same {date, rate} / {low, mid, high} shape this
   file produces, so no other file needs to change.
   ============================================================ */
function seedFromString(str){
  let h = 1779033703 ^ str.length;
  for(let i=0;i<str.length;i++){ h = Math.imul(h ^ str.charCodeAt(i), 3432918353); h = (h<<13)|(h>>>19); }
  return function(){
    h = Math.imul(h ^ (h>>>16), 2246822507);
    h = Math.imul(h ^ (h>>>13), 3266489909);
    h ^= h>>>16;
    return (h>>>0) / 4294967296;
  };
}
const baseRateByClass = {Capesize:20, Panamax:22, Supramax:24, Handysize:27};
function generateFreightSeries(seedStr, baseRate, days, fuelPct, congPct, seasIdx){
  const rand = seedFromString(seedStr);
  const seasAmp = [0.5, 1.0, 1.7][seasIdx] ?? 1.0;
  const driftPerDay = (fuelPct/100 * baseRate) / 60 + (congPct-35)/100 * 0.01 * baseRate;
  const series = [];
  let val = baseRate * (1 - driftPerDay*30/baseRate*0); // start near base
  val = baseRate + (rand()-0.5)*1.2;
  for(let i=0;i<days;i++){
    const season = Math.sin((i/45)*Math.PI*2) * seasAmp;
    const noise = (rand()-0.5) * 0.6;
    val = val*0.94 + (baseRate + season)*0.06 + driftPerDay + noise*0.15;
    series.push(Math.max(6, val));
  }
  return {series, driftPerDay};
}
function forecastForward(series, driftPerDay, horizonDays, congPct){
  const n = series.length;
  const lastN = series.slice(-30);
  const avgLastN = lastN.reduce((a,b)=>a+b,0)/lastN.length;
  const xs = lastN.map((_,i)=>i);
  const ys = lastN;
  const xm = xs.reduce((a,b)=>a+b,0)/xs.length;
  const ym = ys.reduce((a,b)=>a+b,0)/ys.length;
  let num=0, den=0;
  xs.forEach((x,i)=>{ num += (x-xm)*(ys[i]-ym); den += (x-xm)*(x-xm); });
  const slope = den ? num/den : 0;
  const congestionDrag = (congPct/100) * 0.03 * avgLastN / 30;
  const dailyChange = slope*0.5 + driftPerDay*0.6 + congestionDrag;
  const forecast = [];
  let val = series[n-1];
  for(let i=1;i<=horizonDays;i++){
    val = val + dailyChange;
    const bandWidth = avgLastN * (0.02 + i*0.0035);
    forecast.push({ day:i, mean: Math.max(5,val), low: Math.max(5,val-bandWidth), high: val+bandWidth });
  }
  return { forecast, dailyChange, avgLastN, slopePctOver30: (dailyChange*30/avgLastN)*100 };
}

