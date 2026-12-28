(() => {
  "use strict";
  const quality=document.querySelector("[data-ds201-eda-quality]");
  if(quality){const stage=quality.querySelector("[data-stage]");const update=()=>{const clean=stage.value==="clean";
    quality.querySelector("[data-rows]").textContent=clean?"12":"13";
    quality.querySelector("[data-duplicates]").textContent=clean?"0":"1";
    quality.querySelector("[data-invalid]").textContent=clean?"0":"1";
    quality.querySelector("[data-missing]").textContent=clean?"2":"1";
    quality.querySelector("[data-summary]").textContent=clean?"Verified duplicate removed; invalid score marked missing pending verification.":"One duplicate, one missing actual-hours value and one invalid review score.";
  };stage.addEventListener("change",update);update();}
  const outlier=document.querySelector("[data-ds201-eda-outlier]");
  if(outlier){const input=outlier.querySelector("[data-include]");
    const hours=[9,14,8,10,11,17,12,7,8,30,10];
    const update=()=>{const selected=(input.checked?hours:hours.filter((_,i)=>i!==9)).slice().sort((a,b)=>a-b);
      const n=selected.length,mean=selected.reduce((a,b)=>a+b,0)/n,median=(selected[Math.floor((n-1)/2)]+selected[Math.floor(n/2)])/2;
      outlier.querySelector("[data-n]").textContent=String(n);
      outlier.querySelector("[data-mean]").textContent=mean.toFixed(2)+" h";
      outlier.querySelector("[data-median]").textContent=median.toFixed(2)+" h";
    };input.addEventListener("change",update);update();}
})();