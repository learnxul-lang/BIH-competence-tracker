"use strict";
(() => {
 const workspace=document.querySelector("[data-foundation-workspace]");
 if(!workspace)return;
 const contents=workspace.querySelector("[data-fv-contents]");
 if(contents&&matchMedia("(max-width: 760px)").matches)contents.open=false;
 // Deterministic teaching animations; no code execution and no automatic motion.
 workspace.querySelectorAll("[data-fv-trace]").forEach(root=>{
   const frames=[...root.querySelectorAll("[data-fv-frame]")];
   const controls=root.querySelector("[data-fv-controls]");
   const prev=root.querySelector("[data-fv-prev]"),next=root.querySelector("[data-fv-next]");
   const play=root.querySelector("[data-fv-play]"),position=root.querySelector("[data-fv-position]");
   const baskets=[...root.querySelectorAll("[data-fv-basket]")];
   const running=root.querySelector("[data-fv-running]");
   let index=0,timer=null;
   function pause(){
     if(timer!==null)clearInterval(timer);
     timer=null;play.textContent="Play";play.setAttribute("aria-pressed","false");
   }
   function show(){
     frames.forEach((frame,i)=>{frame.hidden=i!==index;});
     prev.disabled=index===0;next.disabled=index===frames.length-1;
     position.textContent="Step "+(index+1)+" of "+frames.length;
     if(baskets.length){
       const counts=[3,5,2,4,6],seen=Math.min(index,counts.length);
       baskets.forEach((basket,i)=>{
         basket.classList.toggle("fv-basket-done",i<seen);
         basket.classList.toggle("fv-basket-current",index>0&&index<=counts.length&&i===index-1);
       });
       running.textContent="Running total: "+counts.slice(0,seen).reduce((a,b)=>a+b,0);
     }
   }
   prev.addEventListener("click",()=>{pause();index=Math.max(0,index-1);show();});
   next.addEventListener("click",()=>{pause();index=Math.min(frames.length-1,index+1);show();});
   root.querySelector("[data-fv-restart]").addEventListener("click",()=>{pause();index=0;show();});
   play.addEventListener("click",()=>{
     if(timer!==null){pause();return;}
     if(index===frames.length-1){index=0;show();}
     play.textContent="Pause";play.setAttribute("aria-pressed","true");
     timer=setInterval(()=>{index=Math.min(frames.length-1,index+1);show();if(index===frames.length-1)pause();},1800);
   });
   window.addEventListener("pagehide",pause);
   controls.hidden=false;show();
 });
 const demo=workspace.querySelector("[data-fv-demo]");
 if(demo){
   const code=demo.querySelector("[data-fv-demo-code]"), lines=code.textContent.split("\n");
   const status=demo.querySelector("[data-fv-step-status]"), next=demo.querySelector("[data-fv-step]");
   let step=1;
   const render=()=>{code.textContent=lines.slice(0,step).join("\n");status.textContent="Line "+step+" / "+lines.length;next.disabled=step>=lines.length;};
   next.addEventListener("click",()=>{step=Math.min(lines.length,step+1);render();});
   demo.querySelector("[data-fv-reset]").addEventListener("click",()=>{step=1;render();});render();
 }
 const split=workspace.querySelector("[data-fv-split]");
 if(split)split.addEventListener("click",()=>{const ref=workspace.querySelector("[data-fv-reference]");ref.hidden=!ref.hidden;split.closest(".fv-panel").classList.toggle("fv-split-active",!ref.hidden);});
 const form=workspace.querySelector("[data-fv-draft]");
 if(!form)return;
 const status=form.querySelector("[data-fv-save-status]");
 let dirty=false,timer=null,chain=Promise.resolve(true),leaving=false,pending=0;
 const save=()=>{
   clearTimeout(timer);
   pending++;
   chain=chain.catch(()=>false).then(async()=>{
     if(!dirty)return true;
     const body=new FormData(form);body.set("action","draft");
     dirty=false;status.textContent="Saving…";
     try{
       const response=await fetch(location.pathname,{method:"POST",body,credentials:"same-origin",headers:{"X-Foundation-Autosave":"1"}});
       const result=await response.json();
       if(!response.ok||!result.saved)throw Error(result.error||"Save failed");
       status.textContent=dirty?"Unsaved changes":"Draft saved";return true;
     }catch(e){dirty=true;status.textContent="Draft not saved — use Save draft.";return false;}
   }).finally(()=>{pending--;});
   return chain;
 };
 form.addEventListener("input",event=>{if(!["answer","evidence_url","practice_report"].includes(event.target.name))return;dirty=true;status.textContent="Unsaved changes";clearTimeout(timer);timer=setTimeout(save,900);});
 // Serialize autosaves before changing stages or posting the final submission.
 workspace.addEventListener("click",async e=>{
   const a=e.target.closest("a[href]");
   if(!a||e.ctrlKey||e.metaKey||e.shiftKey||e.altKey||a.target||(!dirty&&!pending))return;
   if(new URL(a.href,location.href).origin!==location.origin)return;
   e.preventDefault();if(await save()&&!dirty){leaving=true;location.assign(a.href);}
 });
 form.addEventListener("submit",async e=>{
   if(leaving)return;
   e.preventDefault();const button=e.submitter;
   clearTimeout(timer);await chain;
   leaving=true;form.requestSubmit(button||undefined);
 });
 window.addEventListener("beforeunload",e=>{if((dirty||pending)&&!leaving){e.preventDefault();e.returnValue="";}});
})();
