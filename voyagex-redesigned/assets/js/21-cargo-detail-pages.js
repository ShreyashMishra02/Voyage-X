"use strict";
/* ============================================================
   CARGO DETAIL PAGES
   ============================================================ */
const cargoData = {
  'steel':{ title:'Steel coils', stage:'coil', desc:'Hot- and cold-rolled steel coil, one of the highest-value bulk cargoes moved into India\'s East Coast — chocked and lashed on dunnage to control shift in a seaway.',
    facts:[['Typical vessel class','Handysize – Panamax'],['Common load ports','Vostochny, Vung Tau, Busan'],['Typical discharge','Dhamra, Visakhapatnam'],['Handling note','Anti-shift lashing, moisture-sensitive']] },
  'boxed-steel':{ title:'Packaged & boxed steel', stage:'boxes', desc:'Bundled bar, rod, and plate, strapped and palletised, stacked to keep weight distribution even across the hold.',
    facts:[['Typical vessel class','Handysize'],['Common load ports','Jebel Ali, Busan, Durban'],['Typical discharge','Dhamra, Gangavaram'],['Handling note','Palletised, strapped, stackable']] },
  'coal':{ title:'Thermal & coking coal', stage:'coal', desc:'Bulk-loaded and trimmed level to prevent shift, with moisture content checked pre-stow — the largest single cargo category into East Coast India.',
    facts:[['Typical vessel class','Capesize – Panamax'],['Common load ports','Newcastle, Gladstone, Vostochny'],['Typical discharge','Paradip, Visakhapatnam, Sagar–Sandheads'],['Handling note','Trimmed, moisture-checked']] },
  'grain':{ title:'Grain & agribulk', stage:'grain', desc:'Wheat and soybean, fumigated and loaded to IMO grain-stability rules, typically moving from the US Gulf and Black Sea.',
    facts:[['Typical vessel class','Supramax – Panamax'],['Common load ports','Hampton Roads, New Orleans, Constanta'],['Typical discharge','Dhamra, Gopalpur'],['Handling note','IMO grain-stability rules, fumigated']] },
};
function renderCargoDetail(key){
  const d = cargoData[key] || cargoData['steel'];
  document.getElementById('cargoCrumb').textContent = d.title;
  document.getElementById('cargoDetailTitle').textContent = d.title;
  document.getElementById('cargoDetailDesc').textContent = d.desc;
  const stageMap = {
    coil:'<div class="coil"><div class="coil-ring"></div><div class="coil-ring"></div><div class="coil-ring"></div><div class="coil-ring"></div></div>',
    boxes:'<div class="boxes"><div class="box3d box-a"><div class="f front"></div><div class="f back"></div><div class="f left"></div><div class="f right"></div><div class="f top"></div></div><div class="box3d box-b"><div class="f front"></div><div class="f back"></div><div class="f left"></div><div class="f right"></div><div class="f top"></div></div><div class="box3d box-c"><div class="f front"></div><div class="f back"></div><div class="f left"></div><div class="f right"></div><div class="f top"></div></div></div>',
    coal:'<div class="coal"><div class="coal-pile"></div><div class="coal-shine"></div></div>',
    grain:'<div class="grain"><div class="grain-cone"></div><div class="grain-body"></div><div class="grain-top"></div></div>',
  };
  document.getElementById('cargoDetailStage').innerHTML = stageMap[d.stage];
  document.getElementById('cargoDetailFacts').innerHTML = d.facts.map(([k,v])=>`<div class="answer-card"><span>${k}</span><b style="font-size:14.5px;">${v}</b></div>`).join('');
}

