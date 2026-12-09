"use strict";
(() => {
 if(parent===window)return;
 const origin=new URL(location.href).origin, send=data=>parent.postMessage(data,origin);
 let worker=null,url=null;
 function stop(){worker?.terminate();worker=null;if(url)URL.revokeObjectURL(url);url=null;}
 const tags=new Set("h1 h2 h3 h4 h5 h6 p div span section article header footer main nav aside strong em b i u small pre code blockquote ul ol li table thead tbody tr th td caption label input button form select option textarea fieldset legend img a hr br figure figcaption details summary".split(" "));
 const attrs=new Set("id class title alt type value placeholder for name role aria-label aria-labelledby aria-describedby aria-hidden colspan rowspan scope checked disabled selected lang style".split(" "));
 function preview(data){
   const root=document.getElementById("preview"); root.replaceChildren();
   const source=data.language==="css"?"<h1>CSS preview</h1><div class='card'><p>Sample card</p><button>Button</button></div>":data.source;
   const parsed=new DOMParser().parseFromString(source,"text/html");
   const css=data.language==="css"?data.source:Array.from(parsed.querySelectorAll("style")).map(x=>x.textContent).join("\n");
   const tests=[
    {name:"Main heading",passed:parsed.querySelectorAll("h1").length===1,detail:"Exactly one h1"},
    {name:"Image alternatives",passed:[...parsed.querySelectorAll("img")].every(x=>x.hasAttribute("alt")),detail:"Every image has alt"},
    {name:"Input labels",passed:[...parsed.querySelectorAll("input:not([type=hidden]),textarea,select")].every(x=>x.getAttribute("aria-label")||x.closest("label")||[...parsed.querySelectorAll("label")].some(l=>x.id&&l.htmlFor===x.id)),detail:"Controls have labels"},
    {name:"Link text",passed:[...parsed.querySelectorAll("a")].every(x=>x.textContent.trim()||x.getAttribute("aria-label")),detail:"Links have names"}
   ];
   let count=0;
   function copy(node,dest,depth){
     if(++count>1500||depth>40)return;
     if(node.nodeType===3){dest.append(document.createTextNode(node.textContent));return;}
     if(node.nodeType!==1||!tags.has(node.localName))return;
     const el=document.createElement(node.localName);
     for(const a of node.attributes)if(attrs.has(a.name))el.setAttribute(a.name,a.value.slice(0,1000));
     if(el.localName==="button")el.type="button";
     if(el.localName==="input"&&!["text","number","checkbox","radio","email","password","date","range"].includes(el.type))el.type="text";
     if(el.localName==="form")el.addEventListener("submit",e=>e.preventDefault());
     dest.append(el);for(const child of node.childNodes)copy(child,el,depth+1);
   }
   const old=document.getElementById("user-css");old?.remove();
   const style=document.createElement("style");style.id="user-css";style.textContent=css.slice(0,16000);document.head.append(style);
   for(const child of parsed.body.childNodes)copy(child,root,0);
   send({type:"result",id:data.id,output:"Static preview (scripts, external assets and navigation disabled).",rows:data.mode==="test"&&data.language==="html"?tests:[],ok:true});
 }
 addEventListener("message",e=>{
   if(e.source!==parent||e.origin!==origin)return;
   const d=e.data;
   if(d?.type==="ping"){send({type:"ready"});return;}
   if(d?.type!=="run"||typeof d.id!=="string"||typeof d.source!=="string"||d.source.length>16000||!Array.isArray(d.cases)||d.cases.length>40)return;
   stop();
   if(d.language==="html"||d.language==="css"){try{preview(d);}catch(e){send({type:"result",id:d.id,output:String(e).slice(0,500),rows:[],ok:false});}return;}
   if(!["javascript","typescript","json","yaml","network"].includes(d.language))return;
   url=URL.createObjectURL(new Blob([workerSource],{type:"text/javascript"}));
   const w=new Worker(url);worker=w;
   w.onmessage=({data})=>{if(worker!==w||data?.id!==d.id)return;send({type:"result",id:d.id,output:String(data.output||"").slice(0,12000),rows:Array.isArray(data.rows)?data.rows.slice(0,40):[],ok:data.ok===true});stop();};
   w.onerror=()=>{send({type:"result",id:d.id,output:"Runtime error",rows:[],ok:false});stop();};
   w.postMessage(d);
 });
 addEventListener("pagehide",stop);
 send({type:"ready"});
})();
