"use strict";
/* ============================================================
   ROUTER (simplified — only the home page remains, no nav/menu)
   ============================================================ */
const pageEls = {
  home: document.getElementById('page-home'),
};
function showPage(name){
  Object.values(pageEls).forEach(el=>{ if(el) el.classList.add('hidden'); });
  (pageEls[name] || pageEls.home).classList.remove('hidden');
  window.scrollTo({top:0, behavior:'auto'});
}
function handleRoute(){
  const hash = location.hash || '#/home';
  showPage('home');
  setTimeout(initLeafletMap, 60);
  if(!hash.startsWith('#/')){
    // plain anchor like #ports or #hero
    const id = hash.slice(1);
    if(id){ setTimeout(()=>{ const el = document.getElementById(id); if(el) el.scrollIntoView({behavior: reduceMotion?'auto':'smooth'}); }, 80); }
  }
}
window.addEventListener('hashchange', handleRoute);
setTimeout(handleRoute, 0);
