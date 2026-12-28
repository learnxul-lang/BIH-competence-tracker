(() => {
  "use strict";
  const reg=document.querySelector("[data-ds201-regression]");
  if(reg){const intercept=reg.querySelector("[data-intercept]"), slope=reg.querySelector("[data-slope]");
    const points=[[1,52],[2,55],[3,61],[4,64],[5,68]],y=v=>204-(v-30)*3;
    const update=()=>{const a=Number(intercept.value),b=Number(slope.value);
      reg.querySelector("[data-fit]").setAttribute("y1",String(y(a)));
      reg.querySelector("[data-fit]").setAttribute("y2",String(y(a+5.25*b)));
      points.forEach(([x],i)=>reg.querySelector('[data-residual="'+i+'"]').setAttribute("y2",String(y(a+b*x))));
      reg.querySelector("[data-intercept-out]").textContent=a.toFixed(1);
      reg.querySelector("[data-slope-out]").textContent=b.toFixed(1);
      reg.querySelector("[data-sse]").textContent=points.reduce((s,[x,z])=>s+(z-a-b*x)**2,0).toFixed(2);
    };intercept.addEventListener("input",update);slope.addEventListener("input",update);
    reg.querySelector("[data-reset]").addEventListener("click",()=>{intercept.value="47.7";slope.value="4.1";update();});update();}
  const multi=document.querySelector("[data-ds201-multiple]");
  if(multi){const h=multi.querySelector("[data-hours]"),s=multi.querySelector("[data-sessions]"),m=multi.querySelector("[data-mentored]");
    const update=()=>{multi.querySelector("[data-hours-out]").textContent=h.value;multi.querySelector("[data-sessions-out]").textContent=s.value;
      multi.querySelector("[data-score]").textContent=(40+3*Number(h.value)+2*Number(s.value)+(m.checked?5:0))+"%";};
    h.addEventListener("input",update);s.addEventListener("input",update);m.addEventListener("change",update);update();}
  const omitted=document.querySelector("[data-ds201-omitted]");
  if(omitted){const select=omitted.querySelector("[data-model]");const update=()=>{const adjusted=select.value==="adjusted",v=adjusted?5:17;
      omitted.querySelector("[data-coeff]").textContent=v+" points";
      const bar=omitted.querySelector("[data-coeff-bar]");bar.style.width=(v*5)+"%";bar.style.background=adjusted?"#15803d":"#b45309";bar.textContent=String(v);
      omitted.querySelector("[data-explanation]").textContent=adjusted?"The model includes prior experience; other confounders may remain.":"The crude coefficient mixes mentorship and experience differences.";
    };select.addEventListener("change",update);update();}
  const vif=document.querySelector("[data-ds201-vif]");
  if(vif){const input=vif.querySelector("[data-correlation]");const update=()=>{const r=Number(input.value),v=1/(1-r*r);
      vif.querySelector("[data-r]").textContent=r.toFixed(2);vif.querySelector("[data-vif]").textContent=v.toFixed(2);
      vif.querySelector("[data-inflation]").textContent=Math.sqrt(v).toFixed(2)+"×";
    };input.addEventListener("input",update);update();}
})();