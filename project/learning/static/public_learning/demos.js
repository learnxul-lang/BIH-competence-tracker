"use strict";
(() => {
 const sum = a => a.reduce((x,y)=>x+y,0);
 const mean = a => a.length ? sum(a)/a.length : null;
 const median = a => {const v=[...a].sort((x,y)=>x-y),i=Math.floor(v.length/2);return v.length%2?v[i]:(v[i-1]+v[i])/2;};
 const fmt = x => Array.isArray(x) || (x && typeof x==="object") ? JSON.stringify(x) : String(x);
 const values=[10,20,30,40], marks=[50,75,80,40], latencies=[80,65,90,95,70];
 const classify=n=>n>=90?"Critical":n>=75?"Warning":"Normal";
 const results=(id,n)=>{
  switch(id){
   case "customers": {const a=[120,150,135,180,n];return ["Daily counts: "+fmt(a),"Total: "+sum(a),"Mean: "+mean(a)];}
   case "discrete": return ["Whole items: "+n,"Next possible count: "+(n+1)];
   case "continuous": return ["Recorded: "+n.toFixed(2)+" °C"];
   case "precision-compare": return ["Underlying model: "+n.toFixed(3),"0 decimals: "+n.toFixed(0),"1 decimal: "+n.toFixed(1),"2 decimals: "+n.toFixed(2)];
   case "stock": return ["Initial stock = 20","stock = 20 - "+n,"Updated stock = "+(20-n)];
   case "types": return ['Text: "'+n+'" + "2" = "'+n+'2"',"Integer: "+n+" + 2 = "+(n+2)];
   case "packing": return ["Full boxes: "+Math.floor(n/6),"Remaining items: "+n%6,"Boxes needed: "+Math.ceil(n/6)];
   case "precedence": return ["2 + 4 * "+n+" = "+(2+4*n),"(2 + 4) * "+n+" = "+6*n];
   case "conditional": return ["cpu >= 90: "+(n>=90),"cpu >= 75: "+(n>=75),"Output: "+classify(n)];
   case "logic": {const a=Boolean(n&2),b=Boolean(n&1);return ["A="+a+"; B="+b,"A AND B = "+(a&&b),"A OR B = "+(a||b),"NOT A = "+(!a)];}
   case "branch-order": return ["Critical first: "+classify(n),"Warning first: "+(n>=75?"Warning":n>=90?"Critical":"Normal")];
   case "index": return ["List: "+fmt(values),"Value at index "+n+": "+values[n<0?n+4:n]];
   case "slice": return ["List: "+fmt(values),"values[0:"+n+"] = "+fmt(values.slice(0,n))];
   case "set-operations": {const a=[1,2,3],b=[...new Set([2,4,n])];return ["A = "+fmt(a),"B = "+fmt(b),"Intersection: "+fmt(a.filter(x=>b.includes(x))),"Union: "+fmt([...new Set([...a,...b])].sort()),"A - B: "+fmt(a.filter(x=>!b.includes(x)))];}
   case "dict-lookup": {const row=[{id:"A",stock:5},{id:"B",stock:8},{id:"C",stock:3}][n];return ["Record: "+fmt(row),'record["stock"] = '+row.stock];}
   case "loop": {const a=[100,250,150,300];return ["Processed: "+fmt(a.slice(0,n)),"Accumulator: "+sum(a.slice(0,n)),"Remaining: "+fmt(a.slice(n))];}
   case "loop-count": return ["Marks: "+fmt(marks),"Matching: "+fmt(marks.filter(x=>x>=n)),"Count: "+marks.filter(x=>x>=n).length];
   case "attendance": return ["attendance("+n+",20)","Return: "+(n/20*100).toFixed(1)+"%"];
   case "function-trace": return ["revenue(units="+n+", price=25)","units * price = "+(n*25),"Return: R"+(n*25)];
   case "numpy-multiply": return ["List repetition: "+fmt(Array.from({length:n},()=>[1,2,3]).flat()),"Array multiplication: "+fmt([1,2,3].map(x=>x*n))];
   case "shape-reshape": return [12%n===0?"Valid shape: ("+n+", "+12/n+")":"Invalid shape: 12 is not divisible by "+n];
   case "tolerance": {const a=[9.7,9.9,10,10.2,10.5];return ["Readings: "+fmt(a),"Mask: "+fmt(a.map(x=>Math.abs(x-10)<=n+1e-9)),"Selected: "+fmt(a.filter(x=>Math.abs(x-10)<=n+1e-9))];}
   case "mask-trace": return ["Mask: "+fmt(values.map(x=>x>=n)),"Selected: "+fmt(values.filter(x=>x>=n))];
   case "broadcast": return ["Original: "+fmt([[10,20],[30,40]]),"Result: "+fmt([[10+n,20+n],[30+n,40+n]])];
   case "axis": return ["Array: [[10,20],[30,40]]","Mean along axis "+n+": "+fmt(n===0?[20,30]:[15,35])];
   case "spread": return ["Readings: "+fmt([100-n,100,100+n]),"Mean: 100","Population SD: "+Math.sqrt(2*n*n/3).toFixed(2)];
   case "filter": return ["Attendance: "+fmt(latencies),"Selected: "+fmt(latencies.filter(x=>x>=n))];
   case "loc-iloc": return ["Labels: [101,205,310]","iloc["+n+"] = loc["+[101,205,310][n]+"] → "+["A","B","C"][n]];
   case "group": {const fn=[sum,mean,a=>a.length][n];return ["A: [2,4]; B: [3,6,9]","A: "+fn([2,4]),"B: "+fn([3,6,9])];}
   case "weighted-groups": return ["First group: 2 at mean 50","Second group: "+n+" at mean 100","Overall mean: "+((100+n*100)/(2+n)).toFixed(2)];
   case "missing": {const a=n===0?[80,100]:n===1?[80,0,100]:[80,90,100];return ["Values used: "+fmt(a),"Mean: "+mean(a),"Observed records: 2 of 3"]; }
   case "dedup": {const a=n?[10,20,30]:[10,20,20,30];return ["Rows: "+fmt(a),"Count: "+a.length,"Total: "+sum(a)];}
   case "normalize": return ["Original: "+JSON.stringify([" Data Science ","data science","DataScience","unknown"][n]),"Normalized: "+(n===3?"missing":"Data Science")];
   case "cleaning-rules": return ["Raw value: "+n,"Cleaned: "+(n>=0&&n<=100?n:"missing")];
   case "joins": {const keys=[[2],[1,2],[2,3],[1,2,3]][n];return ["Left keys [1,2]; right keys [2,3]","Result keys: "+fmt(keys),"Unmatched keys: "+fmt(keys.filter(x=>x!==2))];}
   case "multiplicity": return ["Left matches: 2","Right matches: "+n,"Output rows: "+2*n];
   case "bars": return ["Product A: "+"█".repeat(4)+" 40","Product B: "+"█".repeat(7)+" 70","Product C: "+"█".repeat(Math.round(n/10))+" "+n];
   case "line": return ["Day 1 → 4: "+fmt([20,35,45,n]),"Last change: "+(n-45)];
   case "hist": {const a=[52,56,62,68,73,78,84,91,96];const bins={};for(const v of a){const k=Math.floor(v/n)*n;bins[k]=(bins[k]||0)+1;}return Object.entries(bins).map(([k,v])=>k+"–<"+(Number(k)+n)+": "+v+" "+"█".repeat(v));}
   case "chart-scale": return ["Values 80 and 90","Axis minimum: "+n,"Displayed lengths: "+(80-n)+" and "+(90-n),"Difference remains 10"];
   case "outlier-mean": {const a=[3000,3500,4000,4500,n];return ["Mean: "+mean(a).toFixed(2),"Median: "+median(a)];}
   case "stats-reinforce": {const a=[2,2,6,n];return ["Values: "+fmt(a),"Mean: "+mean(a),"Median: "+median(a),"Range: "+(Math.max(...a)-Math.min(...a))];}
   case "iqr": {const a=[10,15,20,25,30,n].sort((x,y)=>x-y),q1=median(a.slice(0,3)),q3=median(a.slice(3)),iqr=q3-q1;return ["Q1: "+q1+"; Q3: "+q3,"IQR: "+iqr,"Fences: "+(q1-1.5*iqr)+" and "+(q3+1.5*iqr),"Flagged: "+fmt(a.filter(x=>x<q1-1.5*iqr||x>q3+1.5*iqr))];}
   case "validator": return ["Attendance: "+n,"Valid range: "+(n>=0&&n<=100)];
   case "tests": {const a=[[10,20,30],[20],[]][n];return ["Input: "+fmt(a),"Wrong fixed /3: "+sum(a)/3,"Correct mean or empty error: "+(a.length?mean(a):"ValueError")];}
   case "test-boundary": return ["Input: "+n,"Expected: "+(n>=0&&n<=100?"accepted":"rejected")];
   default:return ["Demonstration unavailable"];
  }
 };
 if(typeof module!=="undefined"&&module.exports){module.exports={results};return;}
 for(const root of document.querySelectorAll("[data-v4-demo]")){
  const field=root.querySelector("input"),out=root.querySelector("output"),reset=root.querySelector("button");
  if(!field||!out||!reset)continue;
  const id=root.dataset.v4Demo, label=root.querySelector("label");
  const readout=document.createElement("output");
  readout.className="chat-sim-input-value";readout.setAttribute("aria-hidden","true");
  if(label){const row=document.createElement("div");row.className="chat-sim-control-label";label.before(row);row.append(label,readout);}
  const visual=document.createElement("div");visual.className="chat-sim-visual";visual.setAttribute("data-chat-visual","");
  if(label)root.querySelector(".chat-sim-control-label").before(visual);else field.before(visual);
  out.classList.add("chat-sim-output");reset.classList.add("chat-sim-reset");
  const rect=(x,y,w,h,fill,stroke="#cbd5e1",rx=5)=>'<rect x="'+x+'" y="'+y+'" width="'+w+'" height="'+h+'" rx="'+rx+'" fill="'+fill+'" stroke="'+stroke+'"/>';
  const text=(x,y,v,size=12)=>'<text x="'+x+'" y="'+y+'" text-anchor="middle" font-size="'+size+'" fill="#334155">'+v+"</text>";
  function illustration(n){
   let art="",height=115;
   if(id==="discrete"){art=Array.from({length:20},(_,i)=>{const x=10+i%10*32,y=8+Math.floor(i/10)*53,on=i<n;return rect(x,y,27,36,on?"#f1d2a9":"#f8fafc",on?"#a16207":"#e2e8f0")+(on?'<path d="M'+(x+13)+' '+y+'v36" stroke="#b45309" stroke-width="3" opacity=".45"/>':'')+text(x+13,y+46,i+1,9);}).join("");}
   else if(id==="continuous"||id==="precision-compare"){height=150;const y=112-(n-10)/30*76;art=rect(137,8,66,125,"#f1f5f9")+rect(163,19,14,94,"#fff","#94a3b8",7)+rect(165,y,10,113-y,"#dc2626","#dc2626")+'<circle cx="170" cy="120" r="14" fill="#dc2626"/>'+[10,20,30,40].map(t=>{const z=112-(t-10)/30*76;return '<path d="M180 '+z+'h9" stroke="#64748b"/>'+text(213,z+4,t+"°",11);}).join("")+text(77,67,n.toFixed(id==="continuous"?2:3)+" °C",16);}
   else if(id==="stock"){height=112;art=Array.from({length:20},(_,i)=>{const x=10+i%10*32,y=8+Math.floor(i/10)*51;return rect(x,y,27,37,i<20-n?"#dbeafe":"#f1f5f9",i<20-n?"#2563eb":"#cbd5e1")+text(x+13,y+25,i<20-n?"📦":"✓",14);}).join("");}
   else if(id==="packing"){const count=Math.ceil(n/6);if(!count)return "";const cols=Math.min(6,count),w=310/cols;height=10+Math.ceil(count/cols)*57;art=Array.from({length:count},(_,i)=>{const x=15+i%cols*w,y=5+Math.floor(i/cols)*57;return rect(x,y,w-5,48,"#fef3c7","#a16207")+text(x+(w-5)/2,y+19,"📦",18)+text(x+(w-5)/2,y+37,Math.min(6,n-i*6)+"/6");}).join("");}
   else if(id==="conditional"||id==="branch-order"){height=115;art=rect(37,7,266,80,"#17233b","#475569")+rect(48,18,244,58,"#e0edff","#93c5fd")+rect(62,45,216,14,"#e2e8f0")+rect(62,45,216*n/100,14,n>=90?"#dc2626":n>=75?"#d97706":"#16a34a","none")+text(170,37,"CPU "+n+"%",15)+'<path d="M155 87v13h-28m58-13v13h28" stroke="#64748b" stroke-width="5" fill="none"/>';}
   else if(id==="index"||id==="slice"||id==="loop"){const a=id==="loop"?[100,250,150,300]:values;art=a.map((v,i)=>{const x=12+i*79,on=id==="index"?i===(n<0?n+4:n):i<n;return rect(x,15,70,64,on?"#dbeafe":"#f1f5f9",on?"#2563eb":"#cbd5e1")+text(x+35,39,id==="loop"?"📦":"["+i+"]",16)+text(x+35,63,v,15);}).join("");height=90;}
   else if(id==="dict-lookup"){const r=[["A",5],["B",8],["C",3]];art=r.map(([key,stock],i)=>{const x=12+i*107;return rect(x,12,99,82,i===n?"#dbeafe":"#f1f5f9",i===n?"#2563eb":"#cbd5e1")+text(x+49,34,"📦",20)+text(x+49,57,"ID: "+key)+text(x+49,77,"Stock: "+stock);}).join("");height=106;}
   return art?'<svg viewBox="0 0 340 '+height+'" role="img" aria-label="Visual representation of the selected input" xmlns="http://www.w3.org/2000/svg">'+art+"</svg>":"";
  }
  const show=()=>{const n=Number(field.value);readout.textContent=field.value;visual.innerHTML=illustration(n);const title=document.createElement("span");title.className="chat-sim-result-label";title.textContent="Output";out.replaceChildren(title);for(const line of results(id,n)){const item=document.createElement("span");item.className="chat-sim-result-line";item.textContent=line;out.append(document.createTextNode("\n"),item);}};
  field.addEventListener("input",show);reset.addEventListener("click",()=>{field.value=field.defaultValue;show();});show();
 }
})();
