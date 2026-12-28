/* Deterministic teaching models; no eval, remote data or network. */
(function(root) {
  "use strict";
  const sum = a => a.reduce((x,y)=>x+y,0);
  const fmt = n => typeof n === "number" ? String(Math.round(n*10000)/10000) : String(n);
  const list = a => a.length ? a.join(", ") : "None";
  function calculate(spec, value) {
    if (!spec || !spec.values.includes(value)) throw Error("Invalid model input");
    const p=spec.params, v=value, result={rows:[],bars:[]};
    const row=(label,val)=>result.rows.push([label,fmt(val)]);
    const bar=(label,val)=>result.bars.push([label,val]);
    const base=p.base||[];
    switch(spec.kind) {
      case "stats": {
        const a=[...base,v], b=[...a].sort((x,y)=>x-y), m=b.length;
        row("Observations",list(a));row("Total",sum(a));row("Mean",sum(a)/m);
        row("Median",m%2?b[(m-1)/2]:(b[m/2-1]+b[m/2])/2);
        a.forEach((n,i)=>bar(p.labels?.[i]||"Value "+(i+1),n));break;
      }
      case "revenue":row("Unit price (R)",p.price);row("Quantity",v);row("Revenue (R)",v*p.price);break;
      case "stock":row("Rule","stock < "+p.threshold);row("Condition",v<p.threshold?"True":"False");row("Action",v<p.threshold?"Reorder alert":"No alert");break;
      case "filter": {const a=base.filter(n=>n>v).sort((a,b)=>a-b);row("Input",list(base));row("Matching values (sorted)",list(a));row("Count",a.length);row("Sum",sum(a));break;}
      case "array":row("Input",list(base));row("Adjusted values",list(base.map(n=>n-v)));break;
      case "shape":row("Shape","("+v+", "+p.cols+")");row("Size",v*p.cols);result.matrix=Array.from({length:v},(_,r)=>Array.from({length:p.cols},(_,c)=>r*p.cols+c+1));break;
      case "broadcast":row("Row adjustments","0, "+v);row("Input shape","(2, 3)");result.matrix=p.base.map((r,i)=>r.map(n=>n+(i?v:0)));break;
      case "missing": {const a=[5,v?0:null,0], known=a.filter(n=>n!==null);row("Values",a.map(n=>n===null?"Missing":n).join(", "));row("Rows",a.length);row("Known values",known.length);row("Mean of known values",sum(known)/known.length);break;}
      case "pairs":row("Left rows per key",p.left);row("Right rows per key",v);row("Matching pairs",p.left*v);result.matrix=Array.from({length:p.left},(_,i)=>Array.from({length:v},(_,j)=>"L"+(i+1)+"–R"+(j+1)));break;
      case "join": {const a=v===0?p.left.filter(n=>p.right.includes(n)):v===1?p.left:[...new Set([...p.left,...p.right])];row("Join",["Inner","Left","Outer"][v]);row("Result IDs",list(a));result.matrix=a.map(n=>[n,p.left.includes(n)?"Present":"NULL",p.right.includes(n)?"Present":"NULL"]);break;}
      case "concat":row("January rows",p.jan);row("February rows",v);row("Combined rows",p.jan+v);break;
      case "histogram": {const max=Math.ceil((Math.max(...base)+1)/v)*v;for(let i=0;i<max;i+=v)bar(i+"–<"+(i+v),base.filter(n=>n>=i&&n<i+v).length);row("Observations",base.length);row("Bin width",v);break;}
      case "comparison":row("Difference",v-p.a);row("Relative change (%)",100*(v-p.a)/p.a);bar("Store A",p.a);bar("Store B",v);break;
      case "fence":{const i=p.q3-p.q1,l=p.q1-1.5*i,u=p.q3+1.5*i;row("IQR",i);row("Lower fence",l);row("Upper fence",u);row("Potential outlier",v<l||v>u?"Yes":"No");break;}
      case "denominator":row("Total",p.total);row("Calculated mean",p.total/v);row("Valid for three observations",v===3?"Yes":"No");break;
      case "range":row("Allowed interval",p.low+"–"+p.high);row("Validation",v>=p.low&&v<=p.high?"Pass":"Reject");break;
      case "rate":row("On-time deliveries",p.total-v);row("On-time rate (%)",100*(p.total-v)/p.total);bar("On time",p.total-v);bar("Late",v);break;
      case "running":{let t=0;const a=[...base,v].map(n=>t+=n);row("Running totals",list(a));a.forEach((n,i)=>bar("Order "+(i+1),n));break;}
      case "queue":row("Mode",v?"Stack (LIFO)":"Queue (FIFO)");row("Removal order",list(v?[...base].reverse():base));break;
      case "search":{let l=0,r=base.length-1,seen=[];while(l<=r){const m=Math.floor((l+r)/2);seen.push(base[m]);if(base[m]===v)break;if(base[m]<v)l=m+1;else r=m-1;}row("Inspected (binary)",list(seen));row("Comparisons",seen.length);row("Found",base.includes(v)?"Yes":"No");break;}
      case "sort":{const a=[["A",80],["B",90],["C",v]].sort((a,b)=>a[1]-b[1]);row("Stable ascending order",a.map(x=>x[0]+": "+x[1]).join(", "));break;}
      case "growth":row("Linear operations",v);row("Quadratic operations",v*v);bar("Linear",v);bar("Quadratic",v*v);break;
      case "vector":row("Original vector","("+p.x+", "+p.y+")");row("Scaled vector","("+v*p.x+", "+v*p.y+")");row("Scaled norm",Math.hypot(v*p.x,v*p.y));result.vector=[p.x,p.y,v*p.x,v*p.y];break;
      case "matrix":{const prices=[p.first,v];row("Prices",list(prices));result.matrix=p.matrix.map(r=>[...r,sum(r.map((n,i)=>n*prices[i]))]);row("Order totals",list(result.matrix.map(r=>r[2])));break;}
      case "systems":{const x=v-p.slots,y=p.slots-x;row("Tables",x);row("Chairs",y);row("Feasible",x>=0&&y>=0?"Yes":"No");break;}
      case "fit":{const residuals=p.x.map((x,i)=>p.y[i]-v*x);row("Residuals",residuals.map(fmt).join(", "));row("Squared error sum",sum(residuals.map(x=>x*x)));result.points=p.x.map((x,i)=>[x,p.y[i]]);result.line=[0,0,Math.max(...p.x),v*Math.max(...p.x)];break;}
      case "retention":{let a=p.active,b=0;for(let i=0;i<v;i++){[a,b]=[.8*a+.3*b,.2*a+.7*b];}row("Expected active",a);row("Expected inactive",b);bar("Active",a);bar("Inactive",b);break;}
      case "cost":row("Total cost (R)",500+10*v+.05*v*v);row("Marginal cost (R/unit)",10+.1*v);break;
      case "partial":row("Distance rate",3+.1*p.weight);row("Weight rate",2+.1*v);row("Total cost (R)",20+3*v+2*p.weight+.1*v*p.weight);break;
      case "loss":row("MAE",(Math.abs(p.first)+Math.abs(v))/2);row("MSE",(p.first*p.first+v*v)/2);break;
      case "descent":{const w=6*v;row("Initial loss",9);row("Updated parameter",w);row("Updated loss",(w-3)**2);bar("Before",9);bar("After",(w-3)**2);break;}
      case "profit":row("Demand",200-2*v);row("Profit (R)",(v-30)*(200-2*v)-500);row("Derivative",260-4*v);break;
      case "energy":row("Average power (kW)",(p.start+v)/2);row("Energy (kWh)",(p.start+v)/2*p.hours);result.line=[0,p.start,p.hours,v];break;
      case "complement":row("Purchase",v);row("No purchase",1-v);bar("Purchase",v);bar("No purchase",1-v);break;
      case "bayes":{const tp=.9*v,fp=.05*(10000-v);row("True alerts",tp);row("False alerts",fp);row("Precision (%)",100*tp/(tp+fp));bar("True",tp);bar("False",fp);break;}
      case "binomial":row("Expected defects",p.n*v);row("Variance",p.n*v*(1-v));break;
      case "risk":{const m=20*(1-v)+60*v;row("Expected demand",m);row("Variance",(1-v)*(20-m)**2+v*(60-m)**2);bar("Demand 20",1-v);bar("Demand 60",v);break;}
      case "threshold":{const flags=p.scores.map(s=>s>=v?1:0);row("Predicted labels",list(flags));row("True positives",flags.filter((x,i)=>x&&p.actual[i]).length);row("False positives",flags.filter((x,i)=>x&&!p.actual[i]).length);break;}
      default:throw Error("Unsupported model");
    }
    return result;
  }
  if(typeof module==="object"&&module.exports) module.exports={calculate};
  else root.BIHStudioModels={calculate};
})(typeof globalThis==="object"?globalThis:this);
