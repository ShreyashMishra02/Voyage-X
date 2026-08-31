"use strict";
/* ============================================================
   SIGN UP / SIGN IN GATE
   Demo auth — any name/email/password combination is accepted.
   "Continue as guest" skips straight through. Session is kept in
   sessionStorage (default) or localStorage ("keep me signed in"),
   so returning visitors don't see the gate again.
   ============================================================ */
const loginGate   = document.getElementById('loginGate');
const gateForm    = document.getElementById('gateForm');
const gateError   = document.getElementById('gateError');
const gateNameField = document.getElementById('gateNameField');
const gateName    = document.getElementById('gateName');
const tabSignup   = document.getElementById('tabSignup');
const tabSignin   = document.getElementById('tabSignin');
const gateTitle   = document.getElementById('gateTitle');
const gateSub     = document.getElementById('gateSub');
const gateSubmit  = document.getElementById('gateSubmit');
const gateSwitchLink = document.getElementById('gateSwitchLink');
const gateSwitchQ = document.getElementById('gateSwitchQ');
const gatePwToggle = document.getElementById('gatePwToggle');
const gatePw = document.getElementById('gatePw');

let gateMode = 'signup';

function setGateMode(mode){
  gateMode = mode;
  const isSignup = mode === 'signup';
  tabSignup.classList.toggle('active', isSignup);
  tabSignin.classList.toggle('active', !isSignup);
  tabSignup.setAttribute('aria-selected', isSignup);
  tabSignin.setAttribute('aria-selected', !isSignup);
  gateNameField.classList.toggle('hidden', !isSignup);
  gateTitle.textContent = isSignup ? 'Create your desk account' : 'Welcome back';
  gateSub.textContent = isSignup
    ? 'Set up access to live freight forecasts and port intelligence.'
    : 'Sign in to pick up right where you left off.';
  gateSubmit.textContent = isSignup ? 'Create account' : 'Sign in';
  gateSwitchQ.textContent = isSignup ? 'Already have an account?' : 'New to VoyageX?';
  gateSwitchLink.textContent = isSignup ? 'Sign in' : 'Create an account';
  gateError.classList.remove('show');
}

tabSignup.addEventListener('click', ()=> setGateMode('signup'));
tabSignin.addEventListener('click', ()=> setGateMode('signin'));
gateSwitchLink.addEventListener('click', e=>{ e.preventDefault(); setGateMode(gateMode === 'signup' ? 'signin' : 'signup'); });

gatePwToggle.addEventListener('click', ()=>{
  const show = gatePw.type === 'password';
  gatePw.type = show ? 'text' : 'password';
  gatePwToggle.setAttribute('aria-label', show ? 'Hide password' : 'Show password');
});

function closeGate(){
  loginGate.classList.add('hide');
  document.body.classList.remove('gate-active');
  setTimeout(()=>{ loginGate.style.display = 'none'; }, 600);
}

if(sessionStorage.getItem('voyagex_session') || localStorage.getItem('voyagex_session')){
  loginGate.style.display = 'none';
  document.body.classList.remove('gate-active');
}

gateForm.addEventListener('submit', e=>{
  e.preventDefault();
  const name = gateName.value.trim();
  const email = document.getElementById('gateEmail').value.trim();
  const pw = gatePw.value;

  if(gateMode === 'signup' && !name){
    gateError.textContent = 'Enter your full name to continue.';
    gateError.classList.add('show');
    return;
  }
  if(!email || !pw){
    gateError.textContent = 'Enter an email and password to continue.';
    gateError.classList.add('show');
    return;
  }
  if(!/^\S+@\S+\.\S+$/.test(email)){
    gateError.textContent = "That email address doesn't look right.";
    gateError.classList.add('show');
    return;
  }
  if(pw.length < 4){
    gateError.textContent = 'Password should be at least 4 characters.';
    gateError.classList.add('show');
    return;
  }
  gateError.classList.remove('show');
  const remember = document.getElementById('gateRemember').checked;
  (remember ? localStorage : sessionStorage).setItem('voyagex_session', email);
  if(name) (remember ? localStorage : sessionStorage).setItem('voyagex_name', name);
  closeGate();
  const welcomeName = name ? name.split(' ')[0] : email;
  setTimeout(()=>toast(gateMode === 'signup' ? ('Account created — welcome, ' + welcomeName + '.') : ('Signed in as ' + email)), 1200);
});

document.getElementById('gateGuest').addEventListener('click', ()=>{
  sessionStorage.setItem('voyagex_session', 'guest@voyagex.demo');
  closeGate();
  setTimeout(()=>toast('Continuing as guest.'), 1200);
});

document.getElementById('gateForgot').addEventListener('click', e=>{
  e.preventDefault();
  toast('Password reset link sent (demo).');
});
