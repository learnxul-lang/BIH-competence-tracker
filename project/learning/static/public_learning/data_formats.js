"use strict";
(() => {
 const records=[["101","Ayanda","Data Science","3"],["102","Sipho","Data Engineering","5"],["103","Lerato","Networking","2"]];
 for(const root of document.querySelectorAll("[data-format-csv]")){
  const controls=root.querySelector("[data-csv-controls]");
  const raw=root.querySelector("[data-csv-raw]");
  const fields=[...root.querySelectorAll("[data-csv-field]")];
  const buttons=[...root.querySelectorAll("[data-csv-record]")];
  if(!controls||!raw||fields.length!==4||buttons.length!==3)continue;
  for(const button of buttons)button.addEventListener("click",()=>{
   const row=records[Number(button.dataset.csvRecord)];if(!row)return;
   raw.textContent=row.join(",");fields.forEach((field,i)=>field.textContent=row[i]);
   buttons.forEach(other=>other.setAttribute("aria-pressed",String(other===button)));
  });
  controls.hidden=false;
 }
 for(const root of document.querySelectorAll("[data-format-converter]")){
  const controls=root.querySelector("[data-format-controls]"),meta=root.querySelector("[data-format-meta]"),count=root.querySelector("[data-format-count]"),copy=root.querySelector("[data-format-copy]"),status=root.querySelector("[data-format-status]");
  const panels=[...root.querySelectorAll("[data-format-panel]")],buttons=[...root.querySelectorAll("[data-format-choice]")];
  if(!controls||!meta||!count||!copy||!status||panels.length!==3||buttons.length!==3)continue;
  let current=null;
  function select(format){
   const panel=panels.find(p=>p.dataset.formatPanel===format);if(!panel)return;
   current=panel.querySelector("code");if(!current)return;
   panels.forEach(p=>p.hidden=p!==panel);buttons.forEach(b=>b.setAttribute("aria-pressed",String(b.dataset.formatChoice===format)));
   count.textContent=String(current.textContent.length);status.textContent="";
  }
  buttons.forEach(button=>button.addEventListener("click",()=>select(button.dataset.formatChoice)));
  copy.addEventListener("click",async()=>{
   if(!current)return;
   try{await navigator.clipboard.writeText(current.textContent);status.textContent="Example copied.";}
   catch(_){const range=document.createRange();range.selectNodeContents(current);const selection=window.getSelection();if(selection){selection.removeAllRanges();selection.addRange(range);}status.textContent="Clipboard unavailable. Example selected; copy it using your device.";}
  });
  select("csv");controls.hidden=false;meta.hidden=false;
 }
})();
