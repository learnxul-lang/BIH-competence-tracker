"use strict";
(() => {
 const el=(tag,text)=>{const n=document.createElement(tag);if(text!==undefined)n.textContent=String(text);return n;};
 const s=(tag,attrs,text)=>{const n=document.createElementNS("http://www.w3.org/2000/svg",tag);Object.entries(attrs).forEach(([k,v])=>n.setAttribute(k,String(v)));if(text!==undefined)n.textContent=String(text);return n;};
 const colors=["#2563eb","#d97706","#0d9488","#7c3aed"];
 const fmt=v=>Number(v.toPrecision(4)).toString();
 function chart(config,state){
   const root=s("svg",{viewBox:"0 0 340 245",role:"img","aria-label":config.title+" — "+state.label,"data-calculus-visual":""});
   const points=state.series.flatMap(a=>a.points).concat(state.marker?[state.marker]:[]);
   let minX=Math.min(...points.map(p=>p[0])),maxX=Math.max(...points.map(p=>p[0])),minY=Math.min(0,...points.map(p=>p[1])),maxY=Math.max(0,...points.map(p=>p[1]));
   if(minX===maxX){minX-=1;maxX+=1;} if(minY===maxY){maxY+=1;}
   const X=x=>47+(x-minX)/(maxX-minX)*273,Y=y=>202-(y-minY)/(maxY-minY)*180;
   const txt=(x,y,t,extra={})=>s("text",{x,y,"font-size":10,fill:"currentColor","text-anchor":"middle",...extra},t);
   const line=(x1,y1,x2,y2,stroke,extra={})=>s("line",{x1,y1,x2,y2,stroke,"stroke-width":1,...extra});
   for(let i=0;i<=4;i++){const x=minX+(maxX-minX)*i/4,y=minY+(maxY-minY)*i/4;
     root.append(line(X(x),22,X(x),202,"currentColor",{opacity:.12}),line(47,Y(y),320,Y(y),"currentColor",{opacity:.12}),txt(X(x),216,fmt(x)),txt(40,Y(y)+3,fmt(y),{"text-anchor":"end"}));}
   root.append(line(47,22,47,202,"currentColor"),line(47,202,320,202,"currentColor"),txt(184,237,config.x_label),txt(11,113,config.y_label,{transform:"rotate(-90 11 113)","font-size":9}));
   if(config.id==="energy"){
     const t=state.marker[0],p=state.marker[1];
     root.append(s("polygon",{points:[[0,0],[0,2],[t,p],[t,0]].map(([x,y])=>X(x)+","+Y(y)).join(" "),fill:colors[0],opacity:.18}));
   }
   if(config.id==="trapezoid"){
     const a=state.series[1].points;
     for(let i=1;i<a.length;i++)root.append(s("polygon",{points:[[a[i-1][0],0],a[i-1],a[i],[a[i][0],0]].map(([x,y])=>X(x)+","+Y(y)).join(" "),fill:colors[1],opacity:.10,stroke:colors[1]}));
   }
   if(config.id==="allocation"){
     const wood=state.series[0].points[0][1],slots=state.series[1].points[0][1];
     const vertices=[[0,0],[Math.min(wood/2,slots),0]];
     if(wood>slots&&wood<2*slots)vertices.push([wood-slots,2*slots-wood]);
     vertices.push([0,Math.min(wood,slots)]);
     root.append(s("polygon",{points:vertices.map(([x,y])=>X(x)+","+Y(y)).join(" "),fill:colors[2],opacity:.20}));
   }
   state.series.forEach((a,i)=>{
     root.append(s("polyline",{points:a.points.map(([x,y])=>X(x)+","+Y(y)).join(" "),fill:"none",stroke:colors[i%colors.length],"stroke-width":2.4,"stroke-linejoin":"round"}));
     if(a.points.length<=17)a.points.forEach(([x,y])=>root.append(s("circle",{cx:X(x),cy:Y(y),r:2.6,fill:colors[i%colors.length]})));
   });
   if(config.id==="continuity")root.append(s("circle",{cx:X(150),cy:Y(30),r:4,fill:"var(--bih-surface, white)",stroke:colors[0],"stroke-width":2}));
   if(state.marker)root.append(s("circle",{cx:X(state.marker[0]),cy:Y(state.marker[1]),r:5,fill:colors[2],stroke:"currentColor","stroke-width":1}));
   return root;
 }
 for(const root of document.querySelectorAll("[data-ds101-calculus]")){
   const config=JSON.parse(document.getElementById(root.dataset.ds101Calculus).textContent);
   const label=el("label","Choose a scenario"),select=el("select"),art=el("div"),legend=el("div"),table=el("table"),body=el("tbody"),note=el("p"),nav=el("div"),prev=el("button","Previous"),next=el("button","Next"),reset=el("button","Reset");
   art.className="ds101-visual";legend.className="ds101-calculus-legend";nav.className="ds101-calculus-nav";note.setAttribute("role","status");
   config.states.forEach((a,i)=>{const option=el("option",a.label);option.value=i;select.append(option);});
   prev.type=next.type=reset.type="button";label.append(select);nav.append(prev,next,reset);table.append(body);
   function draw(){
     const i=Number(select.value),state=config.states[i];
     art.replaceChildren(chart(config,state));legend.replaceChildren(...state.series.map((a,j)=>{const span=el("span",a.name);span.style.borderLeft="4px solid "+colors[j%colors.length];return span;}));
     body.replaceChildren(...state.metrics.map(([key,v])=>{const row=el("tr"),th=el("th",key);th.scope="row";row.append(th,el("td",v));return row;}));
     note.textContent=state.note;prev.disabled=i===0;next.disabled=i===config.states.length-1;
   }
   function go(i){select.value=String(i);draw();}
   select.addEventListener("change",draw);prev.addEventListener("click",()=>go(Number(select.value)-1));next.addEventListener("click",()=>go(Number(select.value)+1));reset.addEventListener("click",()=>go(0));
   root.append(label,art,legend,table,nav,note);draw();
 }
})();
