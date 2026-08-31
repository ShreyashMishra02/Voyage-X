"use strict";
/* ============================================================
   PAGE TRANSITION — 3D cargo/container ship wipe, sign-in/up → home

   The exit animation is intentionally self-contained here:
     1. Auth page builds the overlay only when navigation starts.
     2. A dimensional cargo/container ship crosses the screen.
     3. The camera zooms into one blue container.
     4. The exact same blue container surface is used on index.html
        so the two pages visually join without a colour jump.
     ============================================================ */
(function(){

  var SHIP_SVG =
    '<svg class="vxt-ship-svg" viewBox="0 0 360 210" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">' +
      '<defs>' +
        '<linearGradient id="vxtHullTop" x1="0" y1="0" x2="0" y2="1">' +
          '<stop offset="0" stop-color="#143D49"/>' +
          '<stop offset="1" stop-color="#071A22"/>' +
        '</linearGradient>' +
        '<linearGradient id="vxtHullSide" x1="0" y1="0" x2="1" y2="1">' +
          '<stop offset="0" stop-color="#123641"/>' +
          '<stop offset=".55" stop-color="#081F28"/>' +
          '<stop offset="1" stop-color="#04131A"/>' +
        '</linearGradient>' +
        '<linearGradient id="vxtDeck" x1="0" y1="0" x2="1" y2="0">' +
          '<stop offset="0" stop-color="#1A4F5A"/>' +
          '<stop offset="1" stop-color="#0B2A34"/>' +
        '</linearGradient>' +
        '<linearGradient id="vxtBridge" x1="0" y1="0" x2="1" y2="1">' +
          '<stop offset="0" stop-color="#285C66"/>' +
          '<stop offset="1" stop-color="#0D2F38"/>' +
        '</linearGradient>' +
        '<linearGradient id="vxtContainerBlue" x1="0" y1="0" x2="1" y2="1">' +
          '<stop offset="0" stop-color="#78E1F5"/>' +
          '<stop offset=".52" stop-color="#37B7E4"/>' +
          '<stop offset="1" stop-color="#1E74AE"/>' +
        '</linearGradient>' +
        '<linearGradient id="vxtContainerBlueSide" x1="0" y1="0" x2="1" y2="1">' +
          '<stop offset="0" stop-color="#2C9CCD"/>' +
          '<stop offset="1" stop-color="#15527E"/>' +
        '</linearGradient>' +
        '<linearGradient id="vxtContainerWarm" x1="0" y1="0" x2="1" y2="1">' +
          '<stop offset="0" stop-color="#FFC56A"/>' +
          '<stop offset="1" stop-color="#D86D2D"/>' +
        '</linearGradient>' +
        '<linearGradient id="vxtContainerRed" x1="0" y1="0" x2="1" y2="1">' +
          '<stop offset="0" stop-color="#FF8B82"/>' +
          '<stop offset="1" stop-color="#BB3E46"/>' +
        '</linearGradient>' +
        '<linearGradient id="vxtContainerGreen" x1="0" y1="0" x2="1" y2="1">' +
          '<stop offset="0" stop-color="#5BE6C5"/>' +
          '<stop offset="1" stop-color="#1F8D78"/>' +
        '</linearGradient>' +
        '<linearGradient id="vxtWater" x1="0" y1="0" x2="1" y2="0">' +
          '<stop offset="0" stop-color="#39E9E1" stop-opacity="0"/>' +
          '<stop offset=".45" stop-color="#6BE9FF" stop-opacity=".5"/>' +
          '<stop offset="1" stop-color="#39E9E1" stop-opacity="0"/>' +
        '</linearGradient>' +
        '<filter id="vxtSoftGlow" x="-50%" y="-50%" width="200%" height="200%">' +
          '<feGaussianBlur stdDeviation="4" result="blur"/>' +
          '<feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge>' +
        '</filter>' +
      '</defs>' +

      '<ellipse cx="180" cy="180" rx="154" ry="15" fill="#000" opacity=".25"/>' +
      '<path d="M15 145 C40 140 57 130 79 130 L309 130 C333 131 344 143 346 158 L327 177 L65 177 C40 174 24 163 15 145Z" fill="url(#vxtHullSide)" stroke="#07141A" stroke-width="2"/>' +
      '<path d="M30 139 L321 139 L341 151 L326 160 L47 160 Z" fill="url(#vxtHullTop)" stroke="#1C4D58" stroke-width="1.5"/>' +
      '<path d="M48 160 L326 160 L314 172 L64 172 Z" fill="#06171E" opacity=".85"/>' +
      '<path d="M63 173 L314 173" stroke="#39E9E1" stroke-width="2.2" opacity=".48"/>' +
      '<path d="M83 178 C92 183 109 186 132 187 H274 C294 187 310 183 323 176" fill="none" stroke="url(#vxtWater)" stroke-width="3" filter="url(#vxtSoftGlow)"/>' +

      '<path d="M59 128 L294 128 L314 139 L40 139 Z" fill="url(#vxtDeck)" stroke="#1E5260" stroke-width="1.4"/>' +
      '<path d="M70 127 L282 127" stroke="#5DD6E2" stroke-width="1" opacity=".38"/>' +

      /* far/back row */
      '<g>' +
        '<path d="M69 92 L101 92 L110 98 L77 98Z" fill="#3E7E89" opacity=".92"/>' +
        '<rect x="69" y="98" width="33" height="29" rx="2" fill="url(#vxtContainerWarm)"/>' +
        '<path d="M102 98 L110 103 L110 130 L102 127Z" fill="#A85128"/>' +
        '<path d="M69 98 L77 103 L110 103" fill="none" stroke="#FFD797" stroke-width="1.2" opacity=".55"/>' +

        '<path d="M107 83 L139 83 L148 89 L115 89Z" fill="#3E7E89" opacity=".92"/>' +
        '<rect x="107" y="89" width="33" height="38" rx="2" fill="url(#vxtContainerRed)"/>' +
        '<path d="M140 89 L148 94 L148 130 L140 127Z" fill="#8F3037"/>' +

        '<path d="M146 92 L178 92 L187 98 L154 98Z" fill="#3E7E89" opacity=".92"/>' +
        '<rect x="146" y="98" width="33" height="29" rx="2" fill="url(#vxtContainerGreen)"/>' +
        '<path d="M179 98 L187 103 L187 130 L179 127Z" fill="#166C5B"/>' +

        '<path d="M185 84 L217 84 L226 90 L193 90Z" fill="#3E7E89" opacity=".92"/>' +
        '<rect x="185" y="90" width="33" height="37" rx="2" fill="url(#vxtContainerBlue)"/>' +
        '<path d="M218 90 L226 95 L226 130 L218 127Z" fill="url(#vxtContainerBlueSide)"/>' +
      '</g>' +

      /* front row: the zoom target is the blue box at x=132..178, y=80..127 */
      '<g>' +
        '<path d="M61 80 L99 80 L108 87 L70 87Z" fill="#496F78"/>' +
        '<rect x="61" y="87" width="38" height="40" rx="2.5" fill="url(#vxtContainerWarm)"/>' +
        '<path d="M99 87 L108 93 L108 133 L99 127Z" fill="#B2552C"/>' +

        '<path d="M103 70 L141 70 L150 77 L112 77Z" fill="#496F78"/>' +
        '<rect x="103" y="77" width="38" height="50" rx="2.5" fill="url(#vxtContainerRed)"/>' +
        '<path d="M141 77 L150 83 L150 133 L141 127Z" fill="#8D2E36"/>' +

        '<path d="M150 73 L188 73 L197 80 L159 80Z" fill="#6BE5F5" opacity=".95"/>' +
        '<rect x="150" y="80" width="38" height="47" rx="2.5" fill="url(#vxtContainerBlue)" stroke="#A6F1FA" stroke-width=".8"/>' +
        '<path d="M188 80 L197 86 L197 133 L188 127Z" fill="url(#vxtContainerBlueSide)"/>' +
        '<path d="M159 84 V124 M168 84 V124 M177 84 V124" stroke="#B8F6FF" stroke-width="1" opacity=".32"/>' +

        '<path d="M196 83 L232 83 L241 89 L205 89Z" fill="#496F78"/>' +
        '<rect x="196" y="89" width="36" height="38" rx="2.5" fill="url(#vxtContainerGreen)"/>' +
        '<path d="M232 89 L241 95 L241 133 L232 127Z" fill="#176E5D"/>' +

        '<path d="M238 94 L272 94 L281 100 L247 100Z" fill="#496F78"/>' +
        '<rect x="238" y="100" width="34" height="27" rx="2.5" fill="url(#vxtContainerWarm)"/>' +
        '<path d="M272 100 L281 106 L281 133 L272 127Z" fill="#A24E28"/>' +
      '</g>' +

      /* bridge + funnel at stern */
      '<path d="M283 68 L315 68 L329 80 L329 130 L283 130Z" fill="url(#vxtBridge)" stroke="#39717A" stroke-width="1.2"/>' +
      '<path d="M291 77 L307 77 L320 88 L320 100 L291 100Z" fill="#0B232B" stroke="#71DDE8" stroke-width="1" opacity=".94"/>' +
      '<path d="M298 79 L298 99 M307 79 L307 99 M316 83 L316 99" stroke="#71DDE8" stroke-width=".8" opacity=".5"/>' +
      '<rect x="304" y="47" width="13" height="21" rx="2" fill="#163941" stroke="#4B8F98" stroke-width="1"/>' +
      '<rect x="306" y="51" width="9" height="4" rx="1" fill="#FF6B6B" opacity=".72"/>' +
      '<path d="M298 47 L298 34 L315 34 L319 47Z" fill="#153844" stroke="#3B707A" stroke-width="1"/>' +
      '<path d="M303 31 L311 31" stroke="#39E9E1" stroke-width="2" opacity=".5"/>' +
      '<path d="M305 27 L305 14 M305 14 L316 18 L305 20Z" fill="#39E9E1" opacity=".8"/>' +
      '<path d="M286 66 H316" stroke="#85E6ED" stroke-width="1.4" opacity=".55"/>' +

      /* deck fittings / cranes */
      '<g stroke="#6E9EA4" stroke-width="1.4" fill="none" opacity=".72">' +
        '<path d="M53 127 L53 66 L75 66 L75 127"/>' +
        '<path d="M53 73 L82 95"/>' +
        '<path d="M75 66 L82 95"/>' +
        '<path d="M250 126 L250 61 L274 61 L274 126"/>' +
        '<path d="M250 68 L282 87"/>' +
        '<path d="M274 61 L282 87"/>' +
      '</g>' +

      /* side markings */
      '<circle cx="93" cy="146" r="4" fill="#D8FCFF" opacity=".38"/>' +
      '<circle cx="116" cy="146" r="4" fill="#D8FCFF" opacity=".22"/>' +
      '<circle cx="139" cy="146" r="4" fill="#D8FCFF" opacity=".18"/>' +
      '<path d="M21 146 H61" stroke="#D8FCFF" stroke-width="1.5" opacity=".24"/>' +
      '<path d="M284 147 H334" stroke="#D8FCFF" stroke-width="1.5" opacity=".16"/>' +
    '</svg>';

  var overlay = null;
  var navigating = false;

  function buildExitOverlay(){
    var el = document.createElement('div');
    el.className = 'vxt-overlay';
    el.id = 'vxtOverlay';
    el.setAttribute('aria-hidden', 'true');
    el.innerHTML =
      '<div class="vxt-wipe"></div>' +
      '<div class="vxt-ship-wake"></div>' +
      '<div class="vxt-ship-wrap">' +
        SHIP_SVG +
        '<div class="vxt-zoom-box vxt-blue-surface"></div>' +
      '</div>';
    document.body.appendChild(el);
    return el;
  }

  window.vxNavigate = function(url){
    if(navigating) return;
    if(reduceMotion){ window.location.href = url; return; }
    navigating = true;

    if(!overlay) overlay = buildExitOverlay();
    var zoomBox = overlay.querySelector('.vxt-zoom-box');

    document.documentElement.classList.add('vxt-transition-lock');
    document.body.classList.add('vxt-transition-lock');
    overlay.classList.add('vxt-active');

    requestAnimationFrame(function(){
      requestAnimationFrame(function(){
        overlay.classList.add('vxt-run');

        setTimeout(function(){
          overlay.classList.add('vxt-zoom');

          var finished = false;
          function finish(){
            if(finished) return;
            finished = true;
            try{ sessionStorage.setItem('vxt_incoming', '1'); }catch(e){}
            window.location.href = url;
          }
          zoomBox.addEventListener('transitionend', function onEnd(e){
            if(e.target !== zoomBox || (e.propertyName && e.propertyName !== 'transform')) return;
            zoomBox.removeEventListener('transitionend', onEnd);
            finish();
          });
          setTimeout(finish, 1500);
        }, 1350);
      });
    });
  };

  window.addEventListener('pageshow', function(e){
    if(!e.persisted) return;
    document.documentElement.classList.remove('vxt-transition-lock');
    document.body.classList.remove('vxt-transition-lock');
    if(overlay) overlay.classList.remove('vxt-active', 'vxt-run', 'vxt-zoom');
    navigating = false;
  });

  var entryOverlay = document.getElementById('vxtEntryOverlay');
  if(entryOverlay && entryOverlay.classList.contains('vxt-show')){
    if(reduceMotion){
      entryOverlay.remove();
    } else {
      setTimeout(function(){
        entryOverlay.classList.add('vxt-fade');
        entryOverlay.addEventListener('transitionend', function onEnd(e){
          if(e.target !== entryOverlay) return;
          entryOverlay.remove();
        }, {once:true});
        setTimeout(function(){ if(entryOverlay.parentNode) entryOverlay.remove(); }, 900);
      }, 160);
    }
  } else if(entryOverlay){
    entryOverlay.remove();
  }

})();
