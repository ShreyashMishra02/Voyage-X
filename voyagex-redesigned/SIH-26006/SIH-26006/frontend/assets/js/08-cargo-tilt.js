"use strict";
/* ---------- CARGO TILT ---------- */
document.querySelectorAll('[data-tilt]').forEach(card=>{
  const stage = card.querySelector('.cargo-stage');
  card.addEventListener('mousemove', e=>{
    const r = card.getBoundingClientRect();
    const x = (e.clientX - r.left) / r.width - 0.5;
    const y = (e.clientY - r.top) / r.height - 0.5;
    stage.style.transform = `rotateY(${x*22}deg) rotateX(${-y*22}deg)`;
  });
  card.addEventListener('mouseleave', ()=>{ stage.style.transform = 'rotateY(0) rotateX(0)'; });
});

