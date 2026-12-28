(() => {
  "use strict";
  const pdf = x => Math.exp(-x*x/2)/Math.sqrt(2*Math.PI);
  // Standard normal CDF approximation (absolute error about 7.5e-8).
  const cdf = x => { const a=Math.abs(x), t=1/(1+.2316419*a);
    const tail=pdf(a)*t*(.319381530+t*(-.356563782+t*(1.781477937+t*(-1.821255978+t*1.330274429))));
    return x<0?tail:1-tail; };
  const xcoord=x=>40+(x+5)*28;
  const curve=(shift,a=-5,b=5,area=false)=>{
    let d="";
    for(let i=0;i<=100;i++){const x=a+(b-a)*i/100;d+=(i?" L":"M")+xcoord(x).toFixed(2)+" "+(160-310*pdf(x-shift)).toFixed(2);}
    return area?d+" L"+xcoord(b)+" 160 L"+xcoord(a)+" 160 Z":d;
  };
  const p=document.querySelector("[data-ds201-pvalue]");
  if(p){const z=p.querySelector("[data-z]"),alpha=p.querySelector("[data-alpha]");
    const update=()=>{const v=Number(z.value),lev=Number(alpha.value),pv=Math.min(1,2*cdf(-v));
      const critical={"0.10":1.6448536,"0.05":1.959964,"0.01":2.575829}[alpha.value];
      p.querySelector("[data-z-result]").textContent=v.toFixed(2);
      p.querySelector("[data-p-result]").textContent=pv.toFixed(4);
      p.querySelector("[data-decision]").textContent=pv<=lev?"Reject H₀":"Fail to reject H₀";
      p.querySelector("[data-tail-left]").setAttribute("d",curve(0,-5,-v,true));
      p.querySelector("[data-tail-right]").setAttribute("d",curve(0,v,5,true));
      p.querySelector("[data-critical]").setAttribute("d","M"+xcoord(-critical)+" 30 V160 M"+xcoord(critical)+" 30 V160");
    };z.addEventListener("input",update);alpha.addEventListener("change",update);update();}
  const power=document.querySelector("[data-ds201-power]");
  if(power){const n=power.querySelector("[data-n]"),delta=power.querySelector("[data-delta]");
    const update=()=>{const count=Number(n.value),shift=Number(delta.value),l=shift*Math.sqrt(count)/10,c=1.959964;
      const value=cdf(-c-l)+cdf(l-c);
      power.querySelector("[data-n-result]").textContent=String(count);
      power.querySelector("[data-delta-result]").textContent=shift.toFixed(2);
      power.querySelector("[data-power-result]").textContent=(100*value).toFixed(2)+"%";
      power.querySelector("[data-alternative]").setAttribute("d",curve(l));
      power.querySelector("[data-power-left]").setAttribute("d",curve(l,-5,-c,true));
      power.querySelector("[data-power-right]").setAttribute("d",curve(l,c,5,true));
    };n.addEventListener("input",update);delta.addEventListener("input",update);update();}
  const multi=document.querySelector("[data-ds201-multiplicity]");
  if(multi){const n=multi.querySelector("input");const update=()=>{const count=Number(n.value);
    multi.querySelector("[data-tests]").textContent=String(count);
    multi.querySelector("[data-risk]").textContent=(100*(1-.95**count)).toFixed(2)+"%";
    multi.querySelector("[data-threshold]").textContent=(.05/count).toFixed(5);
  };n.addEventListener("input",update);update();}
})();
