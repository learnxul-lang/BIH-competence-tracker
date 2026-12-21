"use strict";
(() => {
 const pct=x=>Number((100*x).toFixed(4)),round=x=>Number(x.toFixed(6));
 const seq=n=>Array.from({length:n},(_,i)=>i);
 function binomial(n,k,p){let c=1;for(let i=1;i<=k;i++)c=c*(n-i+1)/i;return c*p**k*(1-p)**(n-k);}
 function poisson(k,l){let v=Math.exp(-l);for(let i=1;i<=k;i++)v*=l/i;return v;}
 const exact=seq(11).slice(5).reduce((s,k)=>s+binomial(10,k,.3),0);
 const groups=(labels,values)=>labels.map((s,i)=>[s,values[i]]);
 const chart=(labels,values,x,y)=>({kind:"bars",labels,values,x,y});
 function model(id,v){
  switch(id.replace(/^prob-/,"")){
   case "purchase":{const b=v.both;return {rows:groups(["Either (%)","Both (%)","Neither (%)"],[75-b,b,25+b]),chart:chart(["Shirts only","Both","Hoodies only","Neither"],[40-b,b,35-b,25+b],"Customer group","Count"),note:"Count each customer once in the union."};}
   case "delivery":{const p=v.late/100,a=[(1-p)**2,2*p*(1-p),p*p].map(pct);return {rows:groups(["Both on time (%)","Exactly one late (%)","Both late (%)","At least one late (%)"],[...a,pct(1-(1-p)**2)]),chart:chart(["Both on time","One late","Both late"],a,"Delivery outcome","Probability (%)"),note:"Assumes independent delivery outcomes."};}
   case "bayes":{const fraud=v.prior*100,tp=.9*fraud,fn=fraud-tp,fp=(10000-fraud)*v.fpr/100,tn=10000-fraud-fp;return {rows:groups(["Fraudulent","Legitimate","True alerts","False alerts","Missed fraud","Correctly cleared","Fraud given alert (%)"],[fraud,10000-fraud,tp,fp,fn,tn,pct(tp/(tp+fp))]),chart:chart(["True alerts","False alerts"],[tp,fp],"Alert composition","Expected count"),note:"Sensitivity is fixed at 90%; the base rate and false-positive rate determine alert precision."};}
   case "binomial":{const p=v.p/100,a=seq(11).map(k=>binomial(10,k,p));return {rows:groups(["Expected defects","Exactly two (%)","At least three (%)"],[10*p,pct(a[2]),pct(a.slice(3).reduce((s,x)=>s+x,0))]),chart:{...chart(seq(11),a.map(x=>x*100),"Defects in 10 products","Probability (%)"),highlight:3},note:"Independent trials with identical defect probability."};}
   case "poisson":{const l=v.rate,a=seq(17).map(k=>poisson(k,l));return {rows:groups(["Zero orders (%)","At least seven (%)","Beyond plotted range (%)"],[pct(a[0]),pct(1-a.slice(0,7).reduce((s,x)=>s+x,0)),pct(1-a.reduce((s,x)=>s+x,0))]),chart:{...chart(seq(17),a.map(x=>x*100),"Orders in one hour","Probability (%)"),highlight:7},note:"Poisson support extends beyond the displayed range."};}
   case "normal":{const k=Number(v.k),p=[0,.682689492,.954499736,.997300204][k];return {rows:groups(["Lower tolerance (mm)","Upper tolerance (mm)","Accepted (%)","Rejected (%)"],[round(50-.2*k),round(50+.2*k),pct(p),pct(1-p)]),chart:{kind:"density",x:"Diameter (mm)",y:"Density (1/mm)",points:seq(161).map(i=>{const z=-4+i/20;return [50+.2*z,Math.exp(-z*z/2)/(.2*Math.sqrt(2*Math.PI))];}),low:50-.2*k,high:50+.2*k},note:"Area under the density is probability; validate the normal model."};}
   case "exponential":{const p=1-Math.exp(-.1*v.t);return {rows:groups(["Within threshold (%)","Longer than threshold (%)"],[pct(p),pct(1-p)]),chart:{kind:"density",x:"Wait (minutes)",y:"Density (1/min)",points:seq(121).map(i=>[i/4,.1*Math.exp(-i/40)]),low:0,high:v.t},note:"Time to next arrival, not time to resolve a request."};}
   case "inventory":{const q=Number(v.stock),d=[20,40,60],p=[.2,.5,.3],profit=(q,d)=>50*Math.min(q,d)+10*Math.max(q-d,0)-30*q,means=d.map(q=>d.reduce((s,x,i)=>s+p[i]*profit(q,x),0)),vals=d.map(x=>profit(q,x));return {rows:groups(["Profit if demand 20 (R)","Profit if demand 40 (R)","Profit if demand 60 (R)","Expected profit (R)","Probability of loss (%)"],[...vals,means[d.indexOf(q)],pct(vals.reduce((s,x,i)=>s+(x<0?p[i]:0),0))]),chart:{...chart(d,means,"Stock purchased","Expected profit (R)"),selected:d.indexOf(q)},note:"Compare only the three candidate quantities with these fixed prices and probabilities."};}
   case "supplier":{const a=v.supplier==="A",varn=a?1:4;return {rows:groups(["Mean (days)","Variance (days squared)","Standard deviation (days)"],[3,varn,Math.sqrt(varn)]),chart:chart([1,2,3,4,5],a?[0,50,0,50,0]:[50,0,0,0,50],"Delivery time (days)","Probability (%)"),note:"Equal mean does not imply equal risk."};}
   case "sampling":{const n=Number(v.n),ks=seq(n+1);return {rows:groups(["Expected conversion (%)","Standard error (percentage points)"],[30,pct(Math.sqrt(.21/n))]),chart:chart(ks.map(k=>round(100*k/n)),ks.map(k=>100*binomial(n,k,.3)),"Sample conversion (%)","Probability mass (%)"),note:"Exact binomial sampling distribution; larger independent samples reduce standard error."};}
   case "monte":{let seed=v.seed>>>0,n=Number(v.trials),counts=Array(11).fill(0);for(let i=0;i<n;i++){let d=0;for(let j=0;j<10;j++){seed=(Math.imul(1664525,seed)+1013904223)>>>0;if(seed/4294967296<.3)d++;}counts[d]++;}const hits=counts.slice(5).reduce((s,x)=>s+x,0);return {rows:groups(["Simulated stockout days","Simulated probability (%)","Exact probability (%)","Absolute error (percentage points)"],[hits,pct(hits/n),pct(exact),pct(Math.abs(hits/n-exact))]),chart:{...chart(seq(11),counts,"Demand per day","Simulated frequency"),highlight:5},note:"Seeded browser simulation; demand >4. The Python lab uses its specified Python random generator."};}
   case "threshold":{const data=[[.2,45,190],[.5,40,50],[.8,25,10]].map(([t,tp,fp])=>({t,tp,fp,fn:50-tp,tn:950-fp,cost:(tp+fp)*v.review+(50-tp)*v.miss})),i=data.findIndex(a=>a.t===Number(v.threshold)),r=data[i],best=data.reduce((a,b)=>a.cost<=b.cost?a:b);return {rows:groups(["TP","FP","TN","FN","Precision (%)","Recall (%)","Accuracy (%)","Total modelled cost (R)","Lowest-cost candidate threshold (%)"],[r.tp,r.fp,r.tn,r.fn,pct(r.tp/(r.tp+r.fp)),pct(r.tp/50),pct((r.tp+r.tn)/1000),r.cost,pct(best.t)]),chart:{...chart([20,50,80],data.map(x=>x.cost),"Threshold (%)","Modelled cost (R)"),selected:i},note:"Synthetic validation results; a real decision needs separate test evaluation and review safeguards."};}
   default:throw Error("Unknown probability demo");
  }
 }
 if(typeof module!=="undefined"&&module.exports)module.exports={model,binomial,poisson};
 if(typeof document==="undefined")return;
 const el=(tag,text)=>{const n=document.createElement(tag);if(text!==undefined)n.textContent=String(text);return n;};
 const s=(tag,attrs,text)=>{const n=document.createElementNS("http://www.w3.org/2000/svg",tag);Object.entries(attrs).forEach(([k,v])=>n.setAttribute(k,String(v)));if(text!==undefined)n.textContent=String(text);return n;};
 const fmt=x=>Number(x.toPrecision(4));
 function plot(c,title){
   const root=s("svg",{viewBox:"0 0 340 252",role:"img","aria-label":title,"data-probability-visual":""}),text=(x,y,t,a={})=>s("text",{x,y,"font-size":10,fill:"currentColor","text-anchor":"middle",...a},t),line=(x1,y1,x2,y2,a={})=>s("line",{x1,y1,x2,y2,stroke:"currentColor",...a});
   const left=46,right=328,bottom=184,top=16,maximum=Math.max(1e-10,...(c.kind==="density"?c.points.map(p=>p[1]):c.values)),Y=y=>bottom-(bottom-top)*y/maximum;
   for(let i=0;i<=4;i++){const val=maximum*i/4;root.append(line(left,Y(val),right,Y(val),{opacity:.15}),text(left-5,Y(val)+3,fmt(val),{"text-anchor":"end","font-size":9}));}
   root.append(line(left,top,left,bottom),line(left,bottom,right,bottom),text(185,248,c.x),text(9,100,c.y,{transform:"rotate(-90 9 100)","font-size":9}));
   if(c.kind==="density"){
     const min=c.points[0][0],max=c.points.at(-1)[0],X=x=>left+(right-left)*(x-min)/(max-min);
     const part=c.points.filter(p=>p[0]>=c.low-1e-9&&p[0]<=c.high+1e-9);
     if(part.length>1)root.append(s("polygon",{points:[[part[0][0],0],...part,[part.at(-1)[0],0]].map(([x,y])=>X(x)+","+Y(y)).join(" "),fill:"#0d9488",opacity:.25}));
     root.append(s("polyline",{points:c.points.map(([x,y])=>X(x)+","+Y(y)).join(" "),stroke:"#2563eb","stroke-width":2.5,fill:"none"}));
     for(let i=0;i<=4;i++){const x=min+(max-min)*i/4;root.append(text(X(x),201,fmt(x)));}
     [c.low,c.high].forEach(x=>root.append(line(X(x),top,X(x),bottom,{stroke:"#d97706","stroke-dasharray":"4 3"})));
   }else{
     const width=(right-left)/c.labels.length,skip=Math.max(1,Math.ceil(c.labels.length/11));
     c.labels.forEach((label,i)=>{const x=left+i*width+width*.12,w=width*.76,h=(bottom-top)*c.values[i]/maximum;
       root.append(s("rect",{x,y:bottom-h,width:w,height:h,rx:Math.min(3,w/3),fill:c.selected===i?"#0d9488":c.highlight!==undefined&&i>=c.highlight?"#d97706":"#2563eb"}));
       if(i%skip===0||i===c.labels.length-1){const name=String(label);if(name.length>8)root.append(text(x+w/2,bottom+14,name,{transform:"rotate(-30 "+(x+w/2)+" "+(bottom+14)+")","text-anchor":"end","font-size":9}));else root.append(text(x+w/2,bottom+14,name,{"font-size":9}));}
     });
   }
   return root;
 }
 for(const root of document.querySelectorAll("[data-ds101-probability]")){
   const config=JSON.parse(document.getElementById(root.dataset.ds101Probability).textContent),values={},controls=el("div"),art=el("div"),table=el("table"),body=el("tbody"),note=el("p"),reset=el("button","Reset");
   controls.className="ds101-probability-controls";art.className="ds101-visual";note.setAttribute("role","status");reset.type="button";table.append(body);
   const inputs=config.controls.map(c=>{values[c.key]=c.value;const wrap=el("label"),name=el("span",c.label),output=el("output",c.value),input=el(c.options?"select":"input");
     if(c.options)c.options.forEach(v=>{const option=el("option",v);option.value=v;input.append(option);});else{input.type="range";input.min=c.min;input.max=c.max;input.step=c.step;}
     input.value=c.value;wrap.append(name,output,input);controls.append(wrap);
     input.addEventListener(c.options?"change":"input",()=>{values[c.key]=c.options?input.value:Number(input.value);output.textContent=values[c.key];draw();});return {c,input,output};
   });
   function draw(){const r=model(config.id,values);art.replaceChildren(plot(r.chart,config.title));body.replaceChildren(...r.rows.map(([k,v])=>{const tr=el("tr"),th=el("th",k);th.scope="row";tr.append(th,el("td",v));return tr;}));note.textContent=r.note;}
   reset.addEventListener("click",()=>{inputs.forEach(({c,input,output})=>{values[c.key]=c.value;input.value=c.value;output.textContent=c.value;});draw();});
   root.append(controls,art,table,reset,note);
   if(config.id==="prob-monte"){const run=el("button","Run another simulation");run.type="button";run.addEventListener("click",()=>{const a=inputs.find(a=>a.c.key==="seed");values.seed=values.seed%100+1;a.input.value=values.seed;a.output.textContent=values.seed;draw();});root.append(run);}
   draw();
 }
})();
