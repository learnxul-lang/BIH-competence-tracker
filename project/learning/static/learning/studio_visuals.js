/* Synchronized lesson scenes; DOM text nodes only; no external calls. */
(function(root) {
  "use strict";
  const ns="http://www.w3.org/2000/svg";
  function el(tag,text,parent) {const e=document.createElement(tag);if(text!==undefined)e.textContent=text;if(parent)parent.append(e);return e;}
  function svg(tag,attrs,parent) {const e=document.createElementNS(ns,tag);for(const [k,v] of Object.entries(attrs))e.setAttribute(k,String(v));if(parent)parent.append(e);return e;}
  function label(parent,x,y,text,anchor="middle") {const e=svg("text",{x,y,"text-anchor":anchor,fill:"currentColor","font-size":10},parent);e.textContent=text;}
  function chart(parent,bars) {
    if(!bars.length)return;
    const s=svg("svg",{viewBox:"0 0 320 170",role:"img","aria-label":"Bar chart. Exact labelled values are listed below."},parent);
    const max=Math.max(1e-9,...bars.map(b=>b[1])), dx=280/bars.length;
    svg("line",{x1:20,y1:130,x2:300,y2:130,stroke:"currentColor"},s);
    bars.forEach(([name,n],i)=>{const x=20+i*dx,h=Math.max(0,n/max*100);svg("rect",{x:x+dx*.15,y:130-h,width:dx*.7,height:h,fill:"#337ab7"},s);if(bars.length<=8)label(s,x+dx/2,145,name);label(s,x+dx/2,Math.max(12,126-h),String(Math.round(n*100)/100));});
    const ul=el("ul",undefined,parent);ul.className="studio-chart-values";bars.forEach(([name,n])=>el("li",name+": "+Math.round(n*10000)/10000,ul));
  }
  function plot(parent, result, kind) {
    if(!result.vector&&!result.line)return;
    const points=result.points||[], line=result.vector?[0,0,result.vector[2],result.vector[3]]:result.line;
    const maxX=Math.max(1,line[0],line[2],...points.map(p=>p[0])),maxY=Math.max(1,line[1],line[3],...points.map(p=>p[1]));
    const X=x=>35+260*x/maxX,Y=y=>140-120*y/maxY;
    const s=svg("svg",{viewBox:"0 0 320 175",role:"img","aria-label":kind==="vector"?"Vector coordinate plot":kind==="energy"?"Power versus time":"Observed points and line through origin"},parent);
    svg("path",{d:"M35 20 V140 H295",fill:"none",stroke:"currentColor"},s);
    label(s,31,153,"0");label(s,295,153,String(maxX));label(s,30,20,String(maxY),"end");
    label(s,165,170,kind==="energy"?"Time (h)":"x");label(s,8,12,kind==="energy"?"kW":"y","start");
    if(kind==="energy")svg("polygon",{points:[X(line[0])+","+Y(0),X(line[0])+","+Y(line[1]),X(line[2])+","+Y(line[3]),X(line[2])+","+Y(0)].join(" "),fill:"#337ab7","fill-opacity":".25"},s);
    svg("line",{x1:X(line[0]),y1:Y(line[1]),x2:X(line[2]),y2:Y(line[3]),stroke:"#337ab7","stroke-width":3},s);
    if(result.vector){svg("line",{x1:X(0),y1:Y(0),x2:X(result.vector[0]),y2:Y(result.vector[1]),stroke:"#cc7a00","stroke-width":3,"stroke-dasharray":"4 3"},s);svg("circle",{cx:X(line[2]),cy:Y(line[3]),r:4,fill:"#337ab7"},s);el("p","Dashed line: original vector. Solid line: scaled vector.",parent);}
    points.forEach(([x,y])=>svg("circle",{cx:X(x),cy:Y(y),r:4,fill:"#cc7a00"},s));
  }
  function showResult(parent,spec,value) {
    parent.replaceChildren();
    const result=root.BIHStudioModels.calculate(spec,value);
    const dl=el("dl",undefined,parent);dl.className="studio-metrics";
    result.rows.forEach(([k,v])=>{el("dt",k,dl);el("dd",v,dl);});
    if(result.matrix){const table=el("table",undefined,parent);table.className="studio-matrix";el("caption",spec.kind==="matrix"?"Quantity columns followed by order total":spec.kind==="join"?"ID, left match, right match":"Array or matching pairs",table);const tbody=el("tbody",undefined,table);result.matrix.forEach(r=>{const tr=el("tr",undefined,tbody);r.forEach(v=>el("td",String(v),tr));});}
    chart(parent,result.bars);plot(parent,result,spec.kind);
  }
  function mount(container,data,scene,stop) {
    container.replaceChildren();
    if(scene==="chart" && data.simulation) {
      const spec=data.simulation;
      el("h2",spec.title,container);
      el("p","Synthetic illustration — change the input to compare results.",container);
      const lab=el("label",spec.label+" ",container), select=el("select",undefined,lab);
      select.setAttribute("aria-label",spec.label);
      spec.values.forEach(v=>{const opt=el("option",String(v),select);opt.value=String(v);});
      select.value=String(spec.initial);
      const result=el("div",undefined,container);result.setAttribute("aria-live","polite");
      function update(){showResult(result,spec,Number(select.value));}
      select.addEventListener("change",()=>{stop();update();});update();
    } else {
      el("h2","Explore the worked example",container);
      const steps=data.visual, list=el("ol",undefined,container);list.className="visual-steps";
      let cursor=0;
      const controls=el("div",undefined,container);controls.className="controls";
      const prev=el("button","Previous step",controls),next=el("button","Next step",controls), counter=el("p",undefined,container);counter.setAttribute("role","status");
      prev.type=next.type="button";
      function draw(){list.replaceChildren();steps.slice(0,cursor+1).forEach(s=>el("li",s,list));counter.textContent="Step "+(cursor+1)+" of "+steps.length;prev.disabled=cursor===0;next.disabled=cursor===steps.length-1;}
      prev.addEventListener("click",()=>{stop();cursor=Math.max(0,cursor-1);draw();});next.addEventListener("click",()=>{stop();cursor=Math.min(steps.length-1,cursor+1);draw();});draw();
    }
  }
  root.BIHStudioVisuals={mount};
})(window);
