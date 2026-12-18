(()=>{"use strict";
const body=document.body,button=document.querySelector("[data-pc-focus]");
if(!button)return;button.hidden=false;
const original=document.querySelector(".fv-sidebar>details,.df-course-menu"),contents=document.querySelector("[data-pc-contents]"),dialog=document.querySelector("[data-pc-contents-dialog]");
if(original&&contents&&dialog&&typeof dialog.showModal==="function"){
 const slot=dialog.querySelector("[data-pc-contents-body]");
 const modules=[...original.children].filter(el=>el.matches("[data-course-module]"));
 if(modules.length){slot.append(...modules);(original.closest(".fv-sidebar")||original).hidden=true;body.classList.add("pc-icon-nav-ready");contents.hidden=false;
 contents.addEventListener("click",()=>{dialog.showModal();dialog.querySelector("[data-pc-contents-close]").focus();});
 dialog.querySelector("[data-pc-contents-close]").addEventListener("click",()=>dialog.close());
 dialog.addEventListener("close",()=>contents.focus());
 }
}else if(original&&matchMedia("(max-width:900px)").matches)original.open=false;
const account=document.querySelector(".pc-account");
if(account){document.addEventListener("click",e=>{if(!account.contains(e.target))account.open=false;});}
function set(on){body.classList.toggle("pc-focused",on);button.setAttribute("aria-pressed",String(on));button.setAttribute("aria-label",on?"Exit focus":"Focus mode");button.querySelector("[data-pc-focus-label]").textContent=on?"Exit focus":"Focus";document.dispatchEvent(new CustomEvent("pc-focus-change",{detail:on}));}
button.addEventListener("click",()=>set(button.getAttribute("aria-pressed")!=="true"));
document.addEventListener("keydown",e=>{if(e.key!=="Escape"||document.querySelector("dialog[open]"))return;if(account?.open){account.open=false;account.querySelector("summary").focus();return;}if(button.getAttribute("aria-pressed")==="true"){set(false);button.focus();}});
})();