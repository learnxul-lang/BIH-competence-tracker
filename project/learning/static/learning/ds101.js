/* DS101 public demonstrations. No network requests, private data or grade writes. */
(() => {
  "use strict";
  const mean = a => a.reduce((s,x)=>s+x,0)/a.length;
  const shuffled = (n,seed) => {
    const a=Array.from({length:n},(_,i)=>i);
    let state=seed>>>0;
    for(let i=n-1;i>0;i--){state=(Math.imul(state,1664525)+1013904223)>>>0;const j=Math.floor(state/4294967296*(i+1));[a[i],a[j]]=[a[j],a[i]];}
    return a;
  };
  const fmt=(x,d=2)=>Number(x).toFixed(d);
  const el=(tag,text,cls)=>{const node=document.createElement(tag);if(text!==undefined)node.textContent=text;if(cls)node.className=cls;return node;};
  const bar=(label,value,max)=>{const row=el("div",undefined,"ds101-bar");row.append(el("span",label+": "+fmt(value,1)));const meter=document.createElement("meter");meter.min=0;meter.max=Math.max(1,max);meter.value=value;meter.setAttribute("aria-label",label);row.append(meter);return row;};
  const grid=(n,active,bad=[])=>{const g=el("div",undefined,"ds101-grid");g.setAttribute("aria-hidden","true");for(let i=0;i<n;i++){const dot=el("span",bad.includes(i)?"×":"•");if(active.includes(i))dot.classList.add("selected");if(bad.includes(i))dot.classList.add("defect");g.append(dot);}return g;};
  const scatter=(xs,ys,maxX)=>{const svg=document.createElementNS("http://www.w3.org/2000/svg","svg");svg.setAttribute("viewBox","0 0 320 190");svg.setAttribute("role","img");svg.setAttribute("aria-label","Scatter plot of demand against selected variable");const line=document.createElementNS(svg.namespaceURI,"path");line.setAttribute("d","M30 10 V160 H310");line.setAttribute("stroke","currentColor");line.setAttribute("fill","none");svg.append(line);xs.forEach((x,i)=>{const c=document.createElementNS(svg.namespaceURI,"circle");c.setAttribute("cx",30+280*x/maxX);c.setAttribute("cy",160-150*ys[i]/5);c.setAttribute("r",5);c.setAttribute("fill","#2563eb");const t=document.createElementNS(svg.namespaceURI,"title");t.textContent=x+", "+ys[i]+" kW";c.append(t);svg.append(c);});return svg;};
  const configs={
    1:{controls:[["T","Temperature (°C)",0,35,10,1],["N","Households",50,500,100,10]],calc:({T,N})=>{const p=1.2+.18*Math.max(0,20-T);return {text:"Per household: "+fmt(p)+" kW · Total: "+fmt(N*p,1)+" kW",visual:[bar("Household demand (kW)",p,5),bar("Total demand (kW)",N*p,2400)]};}},
    2:{choices:[["axis","Horizontal axis",["Temperature","Hour"]]],calc:({axis})=>{const xs=axis==="Temperature"?[5,10,15,20,25,30]:[6,14,8,19,10,16],ys=[4.1,3.1,2.3,1.4,1.3,1.5],mx=mean(xs),my=mean(ys);const r=xs.reduce((s,x,i)=>s+(x-mx)*(ys[i]-my),0)/Math.sqrt(xs.reduce((s,x)=>s+(x-mx)**2,0)*ys.reduce((s,y)=>s+(y-my)**2,0));return {text:"Pearson r = "+fmt(r,3)+"; association is not causation.",visual:[scatter(xs,ys,axis==="Temperature"?35:24)]};}},
    3:{controls:[["g","Expected growth (%)",-30,50,10,1]],calc:({g})=>{const f=500*(1+g/100);return {text:"Saturday forecast: "+fmt(f,0)+" units",visual:[320,350,390,420,500,f].map((v,i)=>bar(["Mon","Tue","Wed","Thu","Fri","Sat forecast"][i],v,800))};}},
    4:{controls:[["S","Stock",0,500,200,10],["D","Demand",0,1000,500,10],["Q","Order quantity",0,1000,250,10]],calc:({S,D,Q})=>{const h=Math.max(0,D-S-Q),e=Math.max(0,S+Q-D);return {text:"Shortage: "+h+" · Surplus: "+e+" · Penalty: R"+(15*h+5*e)+" · Optimal order: "+Math.max(0,D-S),visual:[bar("Shortage",h,1500),bar("Surplus",e,1500)]};}},
    5:{controls:[["n","Sample size",5,100,20,1]],shuffle:true,calc:({n,seed})=>{const p=Array.from({length:100},(_,i)=>40+(i*37%61)),idx=shuffled(100,seed).slice(0,n),a=mean(p),b=mean(idx.map(i=>p[i]));return {text:"Population mean: "+fmt(a)+" · Sample mean: "+fmt(b)+" · Signed error: "+fmt(b-a),visual:[grid(100,idx)]};}},
    6:{controls:[["d","Defective bottles",0,20,5,1],["n","Sample size",5,50,10,1]],shuffle:true,calc:({d,n,seed})=>{const bad=Array.from({length:d},(_,i)=>(i*17+3)%50),idx=shuffled(50,seed).slice(0,n),k=idx.filter(i=>bad.includes(i)).length;return {text:"Actual: "+fmt(100*d/50,1)+"% · Estimated: "+fmt(100*k/n,1)+"% · Found: "+k+" defects",visual:[grid(50,idx,bad),el("small","Outlined = sampled; × = defective.")]};}},
    7:{controls:[["N","Total deliveries",50,200,100,1],["L","Late deliveries",0,200,12,1],["t","Target (%)",0,100,95,1]],calc:({N,L,t})=>{L=Math.min(L,N);const on=N-L,r=100*on/N,a=Math.max(0,Math.ceil(N*t/100)-on);return {text:"On time: "+fmt(r)+"% · Additional needed within fixed batch: "+a,visual:[bar("On time (%)",r,100),bar("Late (%)",100-r,100)]};}},
    8:{controls:[["a","Before (%)",0,100,65,1],["b","After (%)",0,100,85,1]],calc:({a,b})=>({text:"Percentage-point change: "+(b-a)+" pp · Relative change: "+(a?fmt(100*(b-a)/a)+"%":"Undefined"),visual:[bar("Before (%)",a,100),bar("After (%)",b,100)]})},
    9:{controls:[["w","Completers in survey (%)",0,100,80,1]],calc:({w})=>{const r=.85*w+.45*(100-w);return {text:"Population: 65% · Survey: "+fmt(r,1)+"% · Bias: "+fmt(r-65,1)+" pp",visual:[bar("Population completer share (%)",50,100),bar("Survey completer share (%)",w,100),bar("Observed satisfaction (%)",r,100)]};}},
    10:{controls:[["m","Actual mass (g)",100,1000,500,10],["b","Offset (g)",-100,100,20,1]],calc:({m,b})=>({text:"Measured: "+(m+b)+" g · Signed error: "+fmt(100*b/m)+"% · Corrected: "+m+" g",visual:[bar("Actual mass (g)",m,1100),bar("Measured mass (g)",m+b,1100)]})},
    11:{choices:[["view","Data view",["Original","Pseudonymised","Aggregated"]]],calc:({view})=>{const table=el("table"),head=el("thead"),body=el("tbody"),tr=el("tr");const original=view==="Original",agg=view==="Aggregated";const headers=agg?["Count","Mean mark"]:original?["Name","ID","Mark"]:["ID","Mark"];headers.forEach(x=>{const th=el("th",x);th.scope="col";tr.append(th);});head.append(tr);const rows=agg?[[3,"83%"]]:[82,76,91].map((m,i)=>[...(original?["Synthetic "+["A","B","C"][i]]:[]),"L0"+(i+1),m+"%"]);rows.forEach(r=>{const t=el("tr");r.forEach(x=>t.append(el("td",x)));body.append(t);});table.append(head,body);return {text:agg?"Individual marks hidden; small-group disclosure remains possible.":original?"Synthetic direct identifiers visible.":"Names removed; re-identification may still be possible.",visual:[table]};}}
  };
  document.querySelectorAll("[data-ds101]").forEach(root=>{
    const config=configs[Number(root.dataset.ds101)];if(!config)return;
    const state={seed:1},inputs={};
    const controls=el("div",undefined,"ds101-controls"),visual=el("div",undefined,"ds101-visual"),result=el("output",undefined,"ds101-result");result.setAttribute("aria-live","polite");
    const draw=()=>{if(inputs.L){inputs.L.max=state.N;state.L=Math.min(state.L,state.N);inputs.L.value=state.L;inputs.L.parentNode.querySelector("span").textContent="Late deliveries: "+state.L;}const r=config.calc(state);visual.replaceChildren(...r.visual);result.textContent=r.text;};
    (config.controls||[]).forEach(([key,label,min,max,value,step])=>{state[key]=value;const l=el("label"),caption=el("span",label+": "+value),input=el("input");input.type="range";input.min=min;input.max=max;input.step=step;input.value=value;inputs[key]=input;input.addEventListener("input",()=>{state[key]=Number(input.value);caption.textContent=label+": "+state[key];draw();});l.append(caption,input);controls.append(l);});
    (config.choices||[]).forEach(([key,label,options])=>{state[key]=options[0];const l=el("label",label),select=el("select");options.forEach(x=>{const opt=el("option",x);opt.value=x;select.append(opt);});select.addEventListener("change",()=>{state[key]=select.value;draw();});l.append(select);controls.append(l);});
    if(config.shuffle){const button=el("button","Draw another sample");button.type="button";button.addEventListener("click",()=>{state.seed++;draw();});controls.append(button);}
    root.append(el("h4","Explore"),controls,visual,result);draw();
  });
})();
