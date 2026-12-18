/* Public classroom settings. Local storage only; no learning-record writes. */
(()=>{
"use strict";
const body=document.body,dialog=document.querySelector("[data-rp-dialog]"),open=document.querySelector("[data-rp-open]");
if(!body.classList.contains("public-classroom-v13")||!dialog||!open||typeof dialog.showModal!=="function")return;
const KEY="bih-learning-reading-v15";
const defaults={theme:"light",size:17,font:"inter",spacing:"comfortable",width:"standard",contrast:false,motion:false,links:false,focusRing:false,lite:false,focused:false};
const choices={theme:["light","dark","paper"],font:["inter","arial","georgia","mono"],spacing:["compact","comfortable","relaxed"],width:["narrow","standard","wide"]};
function sanitize(raw){const out={...defaults};for(const key of Object.keys(defaults)){const value=raw?.[key];if(choices[key]?.includes(value))out[key]=value;else if(key==="size"&&Number.isInteger(value)&&value>=14&&value<=24)out[key]=value;else if(typeof defaults[key]==="boolean"&&typeof value==="boolean")out[key]=value;}return out;}
let state={...defaults};try{state=sanitize(JSON.parse(localStorage.getItem(KEY)||"null"));}catch{}
const fields=[...dialog.querySelectorAll("[data-rp-field]")],preset=dialog.querySelector("[data-rp-preset]");
function apply(save=true){
 for(const [key,value] of Object.entries(state))body.dataset["rp"+key[0].toUpperCase()+key.slice(1)]=String(value);
 body.style.setProperty("--rp-size",state.size+"px");
 for(const el of fields){const v=state[el.dataset.rpField];if(el.type==="checkbox")el.checked=v;else if(el.type==="radio")el.checked=el.value===v;else el.value=String(v);}
 dialog.querySelector("[data-rp-size]").textContent=state.size+" px";
 for(const img of document.querySelectorAll("img[data-rp-thumbnail]")){if(state.lite){img.removeAttribute("src");img.hidden=true;}else{img.hidden=false;if(!img.hasAttribute("src"))img.src=img.dataset.rpThumbnail;}}
 if(save)try{localStorage.setItem(KEY,JSON.stringify(state));}catch{}
}
for(const el of fields)el.addEventListener(el.type==="range"?"input":"change",()=>{if(el.type==="radio"&&!el.checked)return;const key=el.dataset.rpField;state=sanitize({...state,[key]:el.type==="checkbox"?el.checked:key==="size"?Number(el.value):el.value});preset.value="";apply();});
function focus(on){const btn=document.querySelector("[data-pc-focus]");if(btn&&(btn.getAttribute("aria-pressed")==="true")!==on)btn.click();}
preset.addEventListener("change",()=>{
 if(!preset.value)return;const mode=preset.value;state={...defaults,theme:state.theme,contrast:state.contrast,motion:state.motion,links:state.links,focusRing:state.focusRing};
 if(mode==="focus")Object.assign(state,{width:"narrow",spacing:"relaxed",size:19});
 if(mode==="developer")Object.assign(state,{width:"wide",font:"mono",size:16});
 if(mode==="lite")Object.assign(state,{lite:true,motion:true});
 state.focused=mode==="focus";focus(state.focused);apply();preset.value="";
});
dialog.querySelector("[data-rp-reset]").addEventListener("click",()=>{state={...defaults};preset.value="";focus(false);apply();});
for(const btn of dialog.querySelectorAll("[data-rp-close],[data-rp-done]"))btn.addEventListener("click",()=>dialog.close());
open.addEventListener("click",()=>{dialog.showModal();dialog.querySelector("[data-rp-close]").focus();});
dialog.addEventListener("close",()=>open.focus());
const focusButton=document.querySelector("[data-pc-focus]");
if(focusButton){focus(state.focused);document.addEventListener("pc-focus-change",e=>{state.focused=Boolean(e.detail);apply();});}
apply(false);open.hidden=false;
})();
