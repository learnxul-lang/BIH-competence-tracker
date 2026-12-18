(()=>{"use strict";
const header=document.querySelector("[data-pc-lesson-heading] h1");
const article=document.querySelector(".fv-teaching>article,.academic-note");
if(!header||!article)return;
const normalize=s=>s.normalize("NFKC").toLowerCase().trim().replace(/^(?:df\d{3}|\d+(?:\.\d+)*)(?:\s*[.—–:-]\s*|\s+)/,"").replace(/\s+/g," ").trim();
const first=article.querySelector("h1,h2,h3,h4,h5,h6");
if(!first||first.closest(".v22-demo,.df-card,.df-prof-card,.sql-visual,.bilm,.dn-card,.v4-integrated-demo,.demo,.fv-trace,.chat-sim,[data-sim-layout]"))return;
// Only suppress the first exact duplicate, never a distinct subsection or simulation title.
// Preserve anchor targets and accessible names of explicitly labelled regions.
if(normalize(first.textContent)!==normalize(header.textContent))return;
if(first.id||first.querySelector("a,button,input,select,textarea")||first.closest("[aria-labelledby]"))return;
first.dataset.pcRepeatedTitle="";first.hidden=true;
})();