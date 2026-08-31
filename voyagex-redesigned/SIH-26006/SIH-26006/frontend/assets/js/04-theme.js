"use strict";
/* ---------- THEME ---------- */
function setTheme(mode){
  document.documentElement.setAttribute('data-theme', mode);
  document.querySelectorAll('[data-theme-btn]').forEach(b=>{
    b.classList.toggle('active', b.dataset.themeBtn === mode);
  });
}
const navThemeToggleEl = document.getElementById('navThemeToggle');
if (navThemeToggleEl) {
  navThemeToggleEl.addEventListener('click', ()=>{
    const cur = document.documentElement.getAttribute('data-theme');
    setTheme(cur === 'dark' ? 'light' : 'dark');
  });
}
document.querySelectorAll('[data-theme-btn]').forEach(b=>{
  b.addEventListener('click', ()=> setTheme(b.dataset.themeBtn));
});

