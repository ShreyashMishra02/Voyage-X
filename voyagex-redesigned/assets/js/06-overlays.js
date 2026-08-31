"use strict";
/* ---------- OVERLAYS (command palette + auth) ---------- */
function openOverlay(el){ el.classList.remove('hidden'); requestAnimationFrame(()=>el.classList.add('open')); }
function closeOverlay(el){ el.classList.remove('open'); setTimeout(()=>el.classList.add('hidden'), 250); }

const cmdkOverlay = document.getElementById('cmdkOverlay');
const openCmdkEl = document.getElementById('openCmdk');
if (openCmdkEl) {
  openCmdkEl.addEventListener('click', ()=>{
    openOverlay(cmdkOverlay);
    setTimeout(()=>document.getElementById('cmdkInput').focus(), 60);
  });
}
cmdkOverlay.addEventListener('click', e=>{ if(e.target === cmdkOverlay) closeOverlay(cmdkOverlay); });
document.addEventListener('keydown', e=>{
  if((e.metaKey || e.ctrlKey) && e.key.toLowerCase()==='k'){
    e.preventDefault();
    cmdkOverlay.classList.contains('open') ? closeOverlay(cmdkOverlay) : (openOverlay(cmdkOverlay), setTimeout(()=>document.getElementById('cmdkInput').focus(),60));
  }
  if(e.key === 'Escape'){
    [cmdkOverlay, authOverlay].forEach(o=>{ if(o.classList.contains('open')) closeOverlay(o); });
  }
});
document.querySelectorAll('#cmdkList .cmdk-item').forEach(item=>{
  item.addEventListener('click', ()=>{
    if(item.hasAttribute('data-toggle-theme')){
      const cur = document.documentElement.getAttribute('data-theme');
      setTheme(cur==='dark'?'light':'dark');
    } else if(item.dataset.goto){
      closeOverlay(cmdkOverlay);
      setTimeout(()=>{ document.querySelector(item.dataset.goto).scrollIntoView({behavior: reduceMotion?'auto':'smooth'}); }, 150);
      return;
    }
    closeOverlay(cmdkOverlay);
  });
});

const authOverlay = document.getElementById('authOverlay');
const stepAuth = document.getElementById('stepAuth');
const stepOtp = document.getElementById('stepOtp');
function showAuthTab(tab){
  document.querySelectorAll('.auth-tabs button').forEach(b=>b.classList.toggle('active', b.dataset.tab===tab));
  document.getElementById('tabLogin').classList.toggle('hidden', tab!=='login');
  document.getElementById('tabSignup').classList.toggle('hidden', tab!=='signup');
}
document.querySelectorAll('.auth-tabs button').forEach(b=>b.addEventListener('click', ()=>showAuthTab(b.dataset.tab)));

function openAuth(tab){
  stepAuth.classList.add('active'); stepOtp.classList.remove('active');
  showAuthTab(tab);
  openOverlay(authOverlay);
}
document.getElementById('openLogin').addEventListener('click', ()=>openAuth('login'));
document.getElementById('openSignup').addEventListener('click', ()=>openAuth('signup'));
const ctaDemoBtn = document.getElementById('ctaDemo');
if (ctaDemoBtn) ctaDemoBtn.addEventListener('click', ()=>openAuth('signup'));
document.getElementById('authClose').addEventListener('click', ()=>closeOverlay(authOverlay));
authOverlay.addEventListener('click', e=>{ if(e.target===authOverlay) closeOverlay(authOverlay); });

document.getElementById('loginSubmit').addEventListener('click', ()=>{
  closeOverlay(authOverlay);
  toast('Signed in.');
});
document.getElementById('signupSubmit').addEventListener('click', ()=>{
  stepAuth.classList.remove('active');
  stepOtp.classList.add('active');
  setTimeout(()=>stepOtp.querySelector('input').focus(), 50);
});
document.getElementById('otpSubmit').addEventListener('click', ()=>{
  closeOverlay(authOverlay);
  toast('Verified — welcome to VoyageX.');
});
document.getElementById('resendOtp').addEventListener('click', (e)=>{ e.preventDefault(); toast('Code resent.'); });
document.getElementById('gotoForgot').addEventListener('click', (e)=>{ e.preventDefault(); toast('Password reset link sent.'); });

/* OTP auto-advance */
document.querySelectorAll('.otp-row input').forEach((inp,i,arr)=>{
  inp.addEventListener('input', ()=>{
    inp.value = inp.value.replace(/[^0-9]/g,'').slice(0,1);
    if(inp.value && arr[i+1]) arr[i+1].focus();
  });
  inp.addEventListener('keydown', e=>{
    if(e.key==='Backspace' && !inp.value && arr[i-1]) arr[i-1].focus();
  });
});

/* Password show/hide */
document.querySelectorAll('[data-toggle-pw]').forEach(btn=>{
  btn.addEventListener('click', ()=>{
    const input = document.getElementById(btn.dataset.togglePw);
    input.type = input.type === 'password' ? 'text' : 'password';
  });
});

/* Password strength */
const signupPw = document.getElementById('signupPw');
if(signupPw){
  signupPw.addEventListener('input', ()=>{
    const v = signupPw.value;
    let score = 0;
    if(v.length >= 8) score++;
    if(/[0-9]/.test(v)) score++;
    if(/[^A-Za-z0-9]/.test(v)) score++;
    if(/[A-Z]/.test(v) && /[a-z]/.test(v)) score++;
    const bars = document.querySelectorAll('.pw-strength i');
    const colors = ['var(--danger)','var(--signal)','var(--blue)','var(--good)'];
    bars.forEach((b,i)=>{ b.style.background = i < score ? colors[score-1] : 'var(--line-strong)'; });
    const hint = document.getElementById('pwHint');
    const labels = ['Too weak','Weak','Good','Strong'];
    hint.textContent = v ? labels[Math.max(score-1,0)] : 'Use 8+ characters with a number and symbol';
  });
}

