"use strict";
/* ---------- NEWSLETTER ---------- */
const newsletterFormEl = document.getElementById('newsletterForm');
if (newsletterFormEl) {
  newsletterFormEl.addEventListener('submit', e=>{
    e.preventDefault();
    toast('Subscribed — first digest lands Friday.');
    e.target.reset();
  });
}

