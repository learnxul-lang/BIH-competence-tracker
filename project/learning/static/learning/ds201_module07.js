(() => {
  "use strict";
  const practical=document.querySelector("[data-ds201-practical-threshold]");
  if(practical){const input=practical.querySelector("[data-threshold]");const update=()=>{const t=Number(input.value),x=30+t*40;
    practical.querySelector("[data-threshold-line]").setAttribute("d","M"+x+" 15 V98");
    practical.querySelector("[data-threshold-out]").textContent=t.toFixed(1)+" points";
    practical.querySelector("[data-conclusion]").textContent=t<.206742?"Entire interval exceeds the threshold under the assumptions.":t>5.793258?"Entire interval falls below the threshold under the assumptions.":"Practical improvement remains uncertain: the interval contains the threshold.";
  };input.addEventListener("input",update);update();}
  const chart=document.querySelector("[data-ds201-chart-baseline]");
  if(chart){const select=chart.querySelector("[data-baseline]");const update=()=>{const base=Number(select.value);
    [80,84].forEach((score,i)=>{const h=(score-base)/(100-base)*160,y=178-h,bar=chart.querySelector('[data-bar="'+i+'"]');
      bar.setAttribute("height",String(h));bar.setAttribute("y",String(y));chart.querySelector('[data-scorelabel="'+i+'"]').setAttribute("y",String(y-10));
    });for(let i=0;i<5;i++){chart.querySelector('[data-tick="'+i+'"]').textContent=Number((base+(100-base)*i/4).toFixed(2))+"%";}
    chart.querySelector("[data-chart-warning]").textContent=base===0?"Zero baseline: proportionate bar lengths. Observed difference = 4 points.":"Truncated baseline: visually exaggerated bar lengths. Observed difference remains 4 points.";
  };select.addEventListener("change",update);update();}
})();