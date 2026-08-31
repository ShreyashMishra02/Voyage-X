"use strict";
/* ---------- PRICING TOGGLE ---------- */
document.querySelectorAll('.pricing-toggle button').forEach(btn=>{
  btn.addEventListener('click', ()=>{
    document.querySelectorAll('.pricing-toggle button').forEach(b=>b.classList.remove('active'));
    btn.classList.add('active');
    const period = btn.dataset.period;
    document.querySelectorAll('.price-num').forEach(el=>{
      const val = period === 'yearly' ? el.dataset.y : el.dataset.m;
      el.textContent = '$' + val;
    });
  });
});

