(() => {
  "use strict";
  const ns = "http://www.w3.org/2000/svg";
  const sample = document.querySelector("[data-ds201-sample-size]");
  if (sample) {
    const range=sample.querySelector("input[type=range]");
    const update=()=>{
      const n=Number(range.value), se=20/Math.sqrt(n), me=1.96*se;
      sample.querySelector("[data-n]").textContent=String(n);
      sample.querySelector("[data-se]").textContent=se.toFixed(2);
      sample.querySelector("[data-margin]").textContent=me.toFixed(2);
      const bar=sample.querySelector("[data-margin-bar]");
      bar.setAttribute("x",String(170-me*7.5));bar.setAttribute("width",String(me*15));
    };
    range.addEventListener("input",update);update();
  }
  const clt=document.querySelector("[data-ds201-clt]");
  if (clt) {
    const select=clt.querySelector("select");
    const update=()=>{
      const n=Number(select.value);
      if (![1,2,4,8,20].includes(n)) return;
      let p=[1];
      for(let k=0;k<n;k++){
        const next=Array(p.length+4).fill(0);
        for(let j=0;j<p.length;j++) for(let i=0;i<5;i++) next[j+i]+=p[j]/5;
        p=next;
      }
      const g=clt.querySelector("[data-clt-bars]");
      g.replaceChildren();
      const w=Math.min(16,280/(p.length-1)*.8);
      for(let i=0;i<p.length;i++){
        const rect=document.createElementNS(ns,"rect");
        rect.setAttribute("x",String(40+i*280/(p.length-1)-w/2));
        rect.setAttribute("y",String(175-p[i]*700));
        rect.setAttribute("width",String(w));rect.setAttribute("height",String(p[i]*700));
        rect.setAttribute("fill","#2563eb");g.append(rect);
      }
      clt.querySelector("[data-clt-se]").textContent=Math.sqrt(8/n).toFixed(3);
      clt.querySelector("[data-clt-total]").textContent=p.reduce((a,b)=>a+b,0).toFixed(3);
    };
    select.addEventListener("change",update);update();
  }
  const ci=document.querySelector("[data-ds201-ci]");
  if(ci){
    const fields=["mean","sd","n","level"].map(key=>ci.querySelector("[data-ci-"+key+"]"));
    const [mean,sd,n,level]=fields;
    const output=ci.querySelector("[data-ci-message]");
    const endpoints=["lower","centre","upper"].map(key=>ci.querySelector("[data-ci-"+key+"]"));
    const update=()=>{
      const [m,s,count,c]=fields.map(field=>Number(field.value));
      if(fields.some(field=>field.value.trim()==="")||!Number.isFinite(m)||!Number.isFinite(s)||s<=0||!Number.isSafeInteger(count)||count<=0||![90,95,99].includes(c)){
        output.textContent="Enter a finite mean, positive SD, positive integer sample size and confidence level.";
        endpoints.forEach(el=>el.textContent="—");return;
      }
      const crit={90:1.644853626951,95:1.95996398454,99:2.57582930355}[c];
      const me=crit*s/Math.sqrt(count),l=m-me,u=m+me;
      if(![me,l,u].every(Number.isFinite)){output.textContent="Values exceed the calculator's numerical range.";endpoints.forEach(el=>el.textContent="—");return;}
      output.textContent=c+"% interval: "+l.toFixed(2)+"–"+u.toFixed(2)+"; margin of error: "+me.toFixed(2)+".";
      [l,m,u].forEach((v,i)=>endpoints[i].textContent=v.toFixed(2));
    };
    fields.forEach(field=>field.addEventListener("input",update));update();
  }
})();