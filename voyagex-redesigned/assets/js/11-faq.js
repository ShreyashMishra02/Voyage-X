"use strict";
/* ---------- FAQ ---------- */
document.querySelectorAll('.faq-item').forEach(item=>{
  const q = item.querySelector('.faq-q');
  const a = item.querySelector('.faq-a');
  function sync(){ a.style.maxHeight = item.classList.contains('open') ? a.scrollHeight + 'px' : '0'; }
  sync();
  q.addEventListener('click', ()=>{
    const willOpen = !item.classList.contains('open');
    document.querySelectorAll('.faq-item').forEach(i=>{ i.classList.remove('open'); i.querySelector('.faq-a').style.maxHeight='0'; });
    if(willOpen){ item.classList.add('open'); sync(); }
  });
});
window.addEventListener('resize', ()=>{
  const open = document.querySelector('.faq-item.open');
  if(open) open.querySelector('.faq-a').style.maxHeight = open.querySelector('.faq-a').scrollHeight + 'px';
});

