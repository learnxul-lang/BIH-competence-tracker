(() => {
  "use strict";
  const mean = xs => xs.reduce((s,x)=>s+x,0)/xs.length;
  const sampleSD = xs => {
    const m=mean(xs);
    return Math.sqrt(xs.reduce((s,x)=>s+(x-m)**2,0)/(xs.length-1));
  };
  const extreme = document.querySelector("[data-ds201-extreme]");
  if (extreme) {
    const slider = extreme.querySelector("input[type=range]");
    const update = () => {
      const x=Number(slider.value), values=[2,4,4,5,5,6,8,x], m=mean(values);
      extreme.querySelector("[data-extreme-value]").textContent=String(x);
      extreme.querySelector("[data-extreme-mean]").textContent=m.toFixed(2)+" h";
      extreme.querySelector("[data-extreme-sd]").textContent=sampleSD(values).toFixed(2)+" h";
      extreme.querySelector("[data-extreme-dot]").setAttribute("cx",String(20+x*7.5));
      const line=extreme.querySelector("[data-extreme-mean-line]");
      line.setAttribute("x1",String(20+m*7.5)); line.setAttribute("x2",String(20+m*7.5));
    };
    slider.addEventListener("input",update); update();
  }
  const panel=document.querySelector("[data-ds201-z]");
  if (panel) {
    const slider=panel.querySelector("input[type=range]");
    const update=()=>{
      const x=Number(slider.value), z=(x-6)/Math.sqrt(94/7);
      panel.querySelector("[data-z-value]").textContent=x.toFixed(1);
      panel.querySelector("[data-z-result]").textContent=z.toFixed(2);
      panel.querySelector("[data-z-dot]").setAttribute("cx",String(145+z*50));
      panel.querySelector("[data-z-description]").textContent=z===0?"Equals the reference mean.":Math.abs(z).toFixed(2)+" sample standard deviations "+(z>0?"above":"below")+" the reference mean.";
    };
    slider.addEventListener("input",update); update();
  }
})();