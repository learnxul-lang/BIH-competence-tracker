"use strict";
(() => {
  const form = document.getElementById("gateway-practical-form");
  if (!form) return;
  const status = document.getElementById("gateway-save-status");
  const revision = form.elements.revision;
  const buttons = [...form.querySelectorAll("button[name=action]")];
  const tabs = [...form.querySelectorAll("[data-gateway-tab]")];
  const panels = [...form.querySelectorAll("[data-gateway-task]")];
  let change = 0, saved = 0, busy = false, locked = false, leaving = false;
  function show(key) {
    panels.forEach(p => { p.hidden = p.dataset.gatewayTask !== key; });
    tabs.forEach(t => { if (t.dataset.gatewayTab === key) t.setAttribute("aria-current","true"); else t.removeAttribute("aria-current"); });
  }
  tabs.forEach(t => t.addEventListener("click", e => {e.preventDefault(); show(t.dataset.gatewayTab); history.replaceState(null,"","#task-"+t.dataset.gatewayTab);}));
  const initial=location.hash.replace("#task-","");
  show(tabs.some(t=>t.dataset.gatewayTab===initial)?initial:tabs[0].dataset.gatewayTab);
  form.addEventListener("input",e=>{if(e.target.matches("textarea[name]")){change++;status.textContent="Unsaved changes";}});
  async function autosave() {
    if (locked || busy || leaving || change===saved) return;
    busy=true; const generation=change; buttons.forEach(b=>b.disabled=true);
    status.textContent="Saving…";
    const body=new FormData(form);body.set("action","autosave");
    try {
      const res=await fetch(location.pathname,{method:"POST",body,credentials:"same-origin",cache:"no-store",redirect:"error"});
      if(res.status===409){locked=true;status.textContent="Attempt changed in another tab or time ended. Copy unsaved text if needed and reload; the server has not accepted it.";return;}
      if(!res.ok)throw new Error("Save rejected");
      const data=await res.json();
      if(!Number.isInteger(data.revision)||data.revision<=Number(revision.value))throw new Error("Invalid acknowledgement");
      revision.value=String(data.revision);saved=generation;
      status.textContent=change===saved?"Saved on server.":"Saved earlier changes; newer changes pending.";
    }catch(_){status.textContent="Not saved. Connection interrupted or session unavailable; retry or use Save all responses.";}
    finally{busy=false;buttons.forEach(b=>b.disabled=locked);}
  }
  setInterval(autosave,10000);
  form.addEventListener("submit",event=>{
    if(busy||locked){event.preventDefault();return;}
    if(event.submitter?.value==="submit"&&!window.confirm("Submit all four tasks? This permanently locks the attempt.")){event.preventDefault();return;}
    leaving=true;
  });
  window.addEventListener("beforeunload",event=>{if(!leaving&&change!==saved){event.preventDefault();event.returnValue="";}});
})();
