"use strict";
(() => {
  const el=(tag,text)=>{const n=document.createElement(tag);if(text!==undefined)n.textContent=String(text);return n;};
  const s=(tag,attrs,text)=>{const n=document.createElementNS("http://www.w3.org/2000/svg",tag);for(const [k,v] of Object.entries(attrs))n.setAttribute(k,String(v));if(text!==undefined)n.textContent=String(text);return n;};
  const text=(x,y,value,extra={})=>s("text",{x,y,fill:"currentColor","font-size":11,"text-anchor":"middle",...extra},value);
  const labels={growth:["1","log₂ n","n","n log₂ n","n²"],nested:["One loop","Two loops"],benchmark:["Linear","Binary"]};
  const makeSvg=(height,label)=>s("svg",{viewBox:"0 0 340 "+height,role:"img","aria-label":label,"data-algorithm-visual":""});
  function visual(data,step){
    const vals=step.values,focused=new Set(step.focus),desc=step.label+": "+vals.join(", ")+". "+step.note;
    if(data.kind==="bars"){
      const named=labels[data.id],growth=data.id==="growth",max=Math.max(1,...vals),v=makeSvg(named?38+vals.length*32:172,desc);
      if(named){
        vals.forEach((n,i)=>{const y=8+i*32,w=176*(growth?Math.log2(n+1)/Math.log2(max+1):n/max);v.append(text(56,y+15,named[i]),s("rect",{x:113,y,width:176,height:22,rx:4,fill:"#94a3b8",opacity:.16}),s("rect",{x:113,y,width:w,height:22,rx:4,fill:"#2563eb"}),text(311,y+15,n));});
        v.append(text(170,vals.length*32+23,growth?"Log-scaled bar lengths · exact counts shown":"Relative operation counts"));return v;
      }
      v.append(s("path",{d:"M15 139H325",stroke:"currentColor",fill:"none"}));
      vals.forEach((n,i)=>{const w=300/vals.length,x=20+i*w,h=108*n/max;v.append(s("rect",{x:x+7,y:139-h,width:w-14,height:h,rx:5,fill:focused.has(i)?"#0d9488":"#60a5fa"}),text(x+w/2,131-h,n),text(x+w/2,155,i));});return v;
    }
    if(data.kind==="stack"){
      const v=makeSvg(155,desc);
      vals.forEach((n,i)=>{const y=118-i*36;v.append(s("rect",{x:95,y,width:150,height:30,rx:5,fill:focused.has(i)?"#ccfbf1":"#dbeafe",stroke:focused.has(i)?"#0d9488":"#2563eb"}),text(170,y+20,n,{fill:"#17233b"}));});v.append(text(275,138-(vals.length-1)*36,"Top"));return v;
    }
    const width=Math.min(100,320/Math.max(1,vals.length)),v=makeSvg(105,desc);
    vals.forEach((n,i)=>{const x=(340-width*vals.length)/2+i*width,y=20,divider=n==="|";if(divider){v.append(s("path",{d:"M"+(x+width/2)+" 12V71",stroke:"#94a3b8","stroke-dasharray":"4 3"}));return;}v.append(s("rect",{x:x+3,y,width:width-6,height:40,rx:5,fill:focused.has(i)?"#ccfbf1":"#dbeafe",stroke:focused.has(i)?"#0d9488":"#2563eb","stroke-width":focused.has(i)?2:1}),text(x+width/2,y+25,n,{fill:"#17233b","font-size":String(n).length>5?10:12}),text(x+width/2,76,i,{"font-size":10}));});v.append(text(170,99,data.id==="queue"?"Front → rear":"Current sequence"));return v;
  }
  for(const root of document.querySelectorAll("[data-ds101-algorithm]")){
    const data=JSON.parse(document.getElementById(root.dataset.ds101Algorithm).textContent);
    const label=el("label","Choose a step"),select=el("select"),art=el("div"),note=el("p"),nav=el("div"),prev=el("button","Previous"),next=el("button","Next"),reset=el("button","Reset");
    prev.type=next.type=reset.type="button";nav.className="ds101-algorithm-nav";art.className="ds101-visual";note.className="ds101-result";note.setAttribute("role","status");
    data.states.forEach((st,i)=>{const opt=el("option",st.label);opt.value=i;select.append(opt);});
    label.append(select);nav.append(prev,next,reset);root.append(label,art,nav,note);
    function draw(){const i=Number(select.value),st=data.states[i];art.replaceChildren(visual(data,st));note.textContent=(i+1)+"/"+data.states.length+" · "+st.note;prev.disabled=i===0;next.disabled=i===data.states.length-1;}
    function move(i){select.value=String(i);draw();}
    select.addEventListener("change",draw);prev.addEventListener("click",()=>move(Number(select.value)-1));next.addEventListener("click",()=>move(Number(select.value)+1));reset.addEventListener("click",()=>move(0));draw();
  }
})();
