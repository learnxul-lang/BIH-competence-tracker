"use strict";
(() => {
 const form=document.querySelector("[data-v4-consented]");
 if(!form)return;
 let sent=false;
 for(const field of document.querySelectorAll("[data-v4-demo] input")){
  field.addEventListener("input",()=>{
   if(sent)return;sent=true;
   const body=new FormData(form);body.set("action","simulation");
   fetch(form.action,{method:"POST",body,credentials:"same-origin",keepalive:true}).then(r=>{if(!r.ok)sent=false;}).catch(()=>{sent=false;});
  });
 }
})();
