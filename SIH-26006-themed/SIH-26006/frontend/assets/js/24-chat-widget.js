"use strict";
/* ============================================================
   FLOATING AI ASSISTANT — lives outside the router, so it stays
   mounted and keeps its conversation no matter which page/route
   the person is on.
   ============================================================ */
const chatWidget = document.getElementById('chatWidget');
if(chatWidget){
  const chatToggleBtn = document.getElementById('chatToggleBtn');
  const chatCloseBtn = document.getElementById('chatCloseBtn');
  const chatBodyEl = document.getElementById('chatBody');
  const chatInput = document.getElementById('chatInput');
  const chatSendBtn = document.getElementById('chatSendBtn');
  const chatQuick = document.getElementById('chatQuick');
  const chatGreet = document.getElementById('chatGreet');
  const chatGreetClose = document.getElementById('chatGreetClose');
  const chatPing = document.getElementById('chatPing');

  const CHAT_STORE_KEY = 'voyagex_chat_history';
  const CHAT_GREET_KEY = 'voyagex_chat_greet_dismissed';
  let chatHistory = [];
  try{ chatHistory = JSON.parse(sessionStorage.getItem(CHAT_STORE_KEY) || '[]'); }catch(e){ chatHistory = []; }

  function chatSave(){ try{ sessionStorage.setItem(CHAT_STORE_KEY, JSON.stringify(chatHistory.slice(-40))); }catch(e){} }
  function chatScrollEnd(){ chatBodyEl.scrollTop = chatBodyEl.scrollHeight; }
  function chatEscape(s){ const d = document.createElement('div'); d.textContent = s; return d.innerHTML; }

  function chatGoRoute(hash){
    if(location.hash === hash) handleRoute(); else location.hash = hash;
    if(window.innerWidth < 760) chatClose();
  }
  function chatAction(route, label){ return { label, onClick: ()=>chatGoRoute(route) }; }

  function chatAddMessage(role, html, actions){
    const el = document.createElement('div');
    el.className = 'chat-msg ' + role;
    el.innerHTML = html;
    if(actions && actions.length){
      const wrap = document.createElement('div');
      wrap.className = 'chat-msg-actions';
      actions.forEach(a=>{
        const b = document.createElement('button');
        b.textContent = a.label;
        b.addEventListener('click', a.onClick);
        wrap.appendChild(b);
      });
      el.appendChild(wrap);
    }
    chatBodyEl.appendChild(el);
    chatScrollEnd();
  }

  const chatKB = [
    { test:/accura|error rate|how good/i,
      reply:"30-day forecasts run at roughly <b>4.8% average error</b> across covered routes, and every forecast ships with a confidence band rather than a single number.",
      actions:[chatAction('#/forecast','Open forecast tool')] },
    { test:/port|route.*cover|which route/i,
      reply:"We cover 40+ overseas load ports feeding all seven India East Coast discharge ports — Gangavaram, Haldia, Paradip, Visakhapatnam, Gopalpur, Dhamra and Sagar–Sandheads — across Capesize through Handysize.",
      actions:[chatAction('#/home','See live port map')] },
    { test:/data|sourc/i,
      reply:"The model runs on fixture reports, port authority throughput data, bunker price feeds and vessel position data — refreshed daily and reconciled against closed fixtures." },
    { test:/secur|encrypt|safe|privacy/i,
      reply:"Fleet and cargo data is encrypted in transit and at rest, with role-based access per desk. We're currently working through SOC 2 Type II." },
    { test:/\bapi\b/i,
      reply:"Full forecasting API access is included on the <b>Enterprise</b> plan — the same rate curves and confidence bands that power this dashboard, delivered to your own systems.",
      actions:[chatAction('#/contact','Talk to sales')] },
    { test:/price|pricing|cost|plan|seat/i,
      reply:"Three plans: <b>Analyst</b> ($149/seat/mo) for one analyst on 5 routes, <b>Desk</b> ($89/seat/mo, most used) for unlimited routes and alerts, and <b>Enterprise</b> (custom) with the full API and a dedicated freight economist.",
      actions:[{label:'See pricing', onClick:()=>{ chatGoRoute('#/home'); setTimeout(()=>document.getElementById('pricing')?.scrollIntoView({behavior: reduceMotion?'auto':'smooth'}), 260); }}] },
    { test:/demand|cargo/i,
      reply:"The cargo demand module projects import volumes by commodity into East Coast India, so you can see where tonnage is likely to move before it fixes.",
      actions:[chatAction('#/demand','Open demand forecast')] },
    { test:/charter|optimi[sz]e|vessel/i,
      reply:"The charter optimiser compares vessel classes on your route and cargo size and ranks them by landed cost, not just headline rate.",
      actions:[chatAction('#/charter','Open charter optimiser')] },
    { test:/contact|sales|demo|economist|talk to/i,
      reply:"Happy to connect you — a 15-minute walkthrough with a freight economist covers a route you actually charter.",
      actions:[chatAction('#/contact','Go to contact'), {label:'Start free trial', onClick:()=>{ chatClose(); openAuth('signup'); }}] },
    { test:/trial|sign\s*up|free/i,
      reply:"You can start a free trial right now — no card required for the demo.",
      actions:[{label:'Start free trial', onClick:()=>{ chatClose(); openAuth('signup'); }}] },
    { test:/log\s*in|sign\s*in/i,
      reply:"You can sign in from the top-right of the header — or I can open it for you now.",
      actions:[{label:'Open sign in', onClick:()=>{ chatClose(); openAuth('login'); }}] },
    { test:/^\s*(hi|hello|hey|yo)\b/i,
      reply:"Hey — I'm the VoyageX desk assistant. Ask me about forecasts, ports, charters, or pricing and I'll point you to the right tool." },
    { test:/thank/i,
      reply:"Anytime — I'm floating right here on every page if you need anything else on the desk." },
    { test:/who are you|what can you do/i,
      reply:"I'm VoyageX's AI assistant. I explain how the forecast, demand and charter tools work, point you to pricing, or connect you with the sales desk — from anywhere on the site." },
  ];
  function chatFindReply(q){
    for(const item of chatKB){ if(item.test.test(q)) return item; }
    return { reply:"I don't have a canned answer for that one yet — the desk can help directly.", actions:[chatAction('#/contact','Talk to the desk')] };
  }
  function chatRespondTo(q){
    const typing = document.createElement('div');
    typing.className = 'chat-typing';
    typing.innerHTML = '<span></span><span></span><span></span>';
    chatBodyEl.appendChild(typing);
    chatScrollEnd();
    const item = chatFindReply(q);
    setTimeout(()=>{
      typing.remove();
      chatAddMessage('bot', `<p>${item.reply}</p>`, item.actions);
      chatHistory.push({role:'bot', text:item.reply});
      chatSave();
    }, reduceMotion ? 120 : 620 + Math.random()*380);
  }
  function chatSend(text){
    const q = (text!==undefined ? text : chatInput.value).trim();
    if(!q) return;
    chatAddMessage('user', chatEscape(q));
    chatHistory.push({role:'user', text:q});
    chatSave();
    chatInput.value = '';
    chatRespondTo(q);
  }

  function chatOpen(){
    chatWidget.classList.add('open');
    chatToggleBtn.setAttribute('aria-expanded','true');
    chatHideGreet();
    if(chatPing) chatPing.style.display = 'none';
    setTimeout(()=>chatInput.focus(), 260);
  }
  function chatClose(){
    chatWidget.classList.remove('open');
    chatToggleBtn.setAttribute('aria-expanded','false');
  }
  function chatHideGreet(){ chatGreet.classList.remove('show'); }

  chatToggleBtn.addEventListener('click', ()=>{ chatWidget.classList.contains('open') ? chatClose() : chatOpen(); });
  chatCloseBtn.addEventListener('click', chatClose);
  chatGreetClose.addEventListener('click', e=>{
    e.stopPropagation(); chatHideGreet();
    try{ sessionStorage.setItem(CHAT_GREET_KEY,'1'); }catch(e){}
  });
  chatGreet.addEventListener('click', chatOpen);
  chatSendBtn.addEventListener('click', ()=>chatSend());
  chatInput.addEventListener('keydown', e=>{ if(e.key==='Enter') chatSend(); });
  chatQuick.querySelectorAll('button').forEach(b=>{
    b.addEventListener('click', ()=>chatSend(b.dataset.q));
  });
  document.addEventListener('keydown', e=>{
    if(e.key==='Escape' && chatWidget.classList.contains('open')) chatClose();
  });

  if(chatHistory.length){
    chatHistory.forEach(m=> chatAddMessage(m.role==='user'?'user':'bot', m.role==='user' ? chatEscape(m.text) : `<p>${m.text}</p>`));
  } else {
    chatAddMessage('bot', "<p>Hi, I'm VoyageX AI — your desk assistant on every page. Ask about forecasts, ports, charters or pricing.</p>");
  }

  let chatGreetDismissed = false;
  try{ chatGreetDismissed = sessionStorage.getItem(CHAT_GREET_KEY) === '1'; }catch(e){}
  if(!chatGreetDismissed){
    setTimeout(()=>{ if(!chatWidget.classList.contains('open')) chatGreet.classList.add('show'); }, reduceMotion ? 0 : 3200);
  }
}
