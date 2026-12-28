(() => {
  "use strict";
  const pdf=x=>Math.exp(-x*x/2)/Math.sqrt(2*Math.PI);
  // Standard normal CDF approximation: absolute error about 7.5e-8.
  const cdf=x=>{const a=Math.abs(x),t=1/(1+.2316419*a);
    const tail=pdf(a)*t*(.319381530+t*(-.356563782+t*(1.781477937+t*(-1.821255978+t*1.330274429))));
    return x<0?tail:1-tail;};
  const allocation=document.querySelector("[data-ds201-randomize]");
  if(allocation){
    const students=Array.from({length:20},(_,i)=>({id:i+1,score:45+((i*17+9)%46)}));
    const render=(el,group)=>{el.replaceChildren();for(const student of group){const span=document.createElement("span");span.textContent=String(student.id);span.title="Baseline "+student.score+"%";el.append(span);}};
    const mean=group=>group.reduce((sum,x)=>sum+x.score,0)/group.length;
    allocation.querySelector("[data-shuffle]").addEventListener("click",()=>{
      const order=[...students];for(let i=order.length-1;i>0;i--){const j=Math.floor(Math.random()*(i+1));[order[i],order[j]]=[order[j],order[i]];}
      const a=order.slice(0,10),b=order.slice(10);
      render(allocation.querySelector("[data-control]"),a);render(allocation.querySelector("[data-treatment]"),b);
      allocation.querySelector("[data-mean-control]").textContent=mean(a).toFixed(1)+"%";
      allocation.querySelector("[data-mean-treatment]").textContent=mean(b).toFixed(1)+"%";
      allocation.querySelector("[data-difference]").textContent=Math.abs(mean(a)-mean(b)).toFixed(1)+" points";
    });
  }
  const ab=document.querySelector("[data-ds201-ab]");
  if(ab){const input=ab.querySelector("[data-conversions]");
    const update=()=>{const x=Number(input.value),a=.10,b=x/1000,p=(100+x)/2000;
      const diff=b-a,z=diff/Math.sqrt(p*(1-p)*.002),value=Math.min(1,2*cdf(-Math.abs(z)));
      const me=1.96*Math.sqrt((a*(1-a)+b*(1-b))/1000),lo=diff-me,hi=diff+me;
      const fmt=v=>(100*v).toFixed(2);
      ab.querySelector("[data-b-count]").textContent=String(x);
      ab.querySelector("[data-b-rate]").textContent=(100*b).toFixed(1)+"%";
      ab.querySelector("[data-b-bar]").style.width=(65*b)+"%";
      ab.querySelector("[data-uplift]").textContent=fmt(diff)+" points";
      ab.querySelector("[data-relative]").textContent=(100*diff/a).toFixed(1)+"%";
      ab.querySelector("[data-p]").textContent=value<.00001?"<0.00001":value.toFixed(5);
      ab.querySelector("[data-ci]").textContent="["+fmt(lo)+", "+fmt(hi)+"] points";
      ab.querySelector("[data-decision]").textContent=value<=.05?"Reject H₀":"Fail to reject H₀";
      ab.querySelector("[data-practical]").textContent=lo>.02?"Interval above 2 points":"Not established";
    };input.addEventListener("input",update);update();
  }
  const size=document.querySelector("[data-ds201-ab-size]");
  if(size){const mde=size.querySelector("[data-mde]"),power=size.querySelector("[data-power]");
    const update=()=>{const a=.10,b=a+Number(mde.value)/100,p=(a+b)/2,zPower=power.value==="0.9"?1.2815515655:.8416212336;
      const n=Math.ceil((1.9599639845*Math.sqrt(2*p*(1-p))+zPower*Math.sqrt(a*(1-a)+b*(1-b)))**2/(b-a)**2);
      size.querySelector("[data-target]").textContent=(100*b).toFixed(1)+"%";
      size.querySelector("[data-per-arm]").textContent=n.toLocaleString("en-US");
      size.querySelector("[data-total]").textContent=(2*n).toLocaleString("en-US");
    };mde.addEventListener("input",update);power.addEventListener("change",update);update();
  }
})();