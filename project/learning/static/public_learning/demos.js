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
  const show=()=>{out.textContent=results(root.dataset.v4Demo,Number(field.value)).join("\n");};
  field.addEventListener("input",show);reset.addEventListener("click",()=>{field.value=field.defaultValue;show();});show();
 }
})();
