"use strict";
/* ============================================================
   UTILS + TOASTS
   reduceMotion is read once and reused by every other script on
   the page (all scripts below share this top-level scope).
   ============================================================ */
const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

function toast(msg, isErr){
  const region = document.getElementById('toast-region');
  const el = document.createElement('div');
  el.className = 'toast' + (isErr ? ' err' : '');
  el.innerHTML = `<svg viewBox="0 0 24 24" fill="none"><path d="M5 13l4 4L19 7" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg><span>${msg}</span>`;
  region.appendChild(el);
  setTimeout(()=>{ el.classList.add('leaving'); setTimeout(()=>el.remove(),320); }, 3200);
}
