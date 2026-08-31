"use strict";
/* ============================================================
   INTRO CONTROLLER
   Drives the splash sequence defined in 03-intro.css:
     0.0s  gradient/vignette/globe fade+scale in
     0.7s  ship starts sailing across the intro ocean
     1.9s  wordmark + slogan fade up
     4.6s  whole scene fades out, login gate takes over
   The permanent small globe badge in the nav bar
   (.nav-globe-badge .vx-globe--sm) needs no JS at all — it is
   pure CSS animation and is simply always present in the DOM.
   ============================================================ */
const introEl = document.getElementById('intro');
const introSkip = document.getElementById('introSkip');

function endIntro(){
  introEl.classList.add('hide');
  document.body.classList.remove('intro-active');
  setTimeout(()=>{ introEl.style.display = 'none'; }, 1000);
}

let introTimer = null;
function startIntro(){
  if(reduceMotion){ endIntro(); return; }
  introTimer = setTimeout(endIntro, 4600);
}

introSkip.addEventListener('click', ()=>{
  if(introTimer) clearTimeout(introTimer);
  endIntro();
});

/* startIntro() is NOT called here — the splash only plays once the
   login gate closes (see closeGate() in 15-login-gate.js), so a
   returning, already-signed-in visitor sees it immediately on load
   while a fresh visitor sees it right after they sign in. */
