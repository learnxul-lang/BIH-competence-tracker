"use strict";
(() => {
  const q=(root,selector)=>root.querySelector(selector);
  const all=(root,selector)=>Array.from(root.querySelectorAll(selector));
  const on=(node,event,fn)=>node?.addEventListener(event,fn);
  const copy=async(root,text)=>{
    const status=q(root,"[data-bilm-status]");
    try { await navigator.clipboard.writeText(text); status.textContent="Copied."; }
    catch (_) { const field=document.createElement("textarea");field.value=text;field.readOnly=true;field.setAttribute("aria-label","Select and copy");root.append(field);field.focus();field.select();status.textContent="Select and copy the text below."; }
  };
  for(const root of all(document,"[data-bilm]")){
    switch(root.dataset.bilm){
      case "weighted-score":{
        const inputs=all(root,"[data-bilm-weight]");
        const update=()=>{let score=0;inputs.forEach(i=>{q(i.parentNode,"output").textContent=i.value;score+=Number(i.value)*Number(i.dataset.bilmWeight);});score/=100;
          q(root,"[data-bilm-score]").textContent=score.toFixed(2)+" / 100";q(root,"[data-bilm-scorebar]").value=score;
          q(root,"[data-bilm-class]").textContent=score>=80?"High Potential":score>=65?"Promising":score>=50?"Requires Development":"Major Revision Required";};
        inputs.forEach(i=>on(i,"input",update));on(q(root,"[data-bilm-reset]"),"click",()=>{inputs.forEach(i=>i.value=i.defaultValue);update();});update();break;
      }
      case "project-heatmap":{
        for(const cell of all(root,"[data-bilm-heat]")){const n=Number(cell.dataset.bilmHeat);cell.style.backgroundColor="hsl(216,70%,"+(95-(n-50)*1.15)+"%)";cell.style.color=n>=84?"#fff":"#142b4a";}break;
      }
      case "participant-table":{
        const rows=all(root,"tbody tr"),filter=q(root,"[data-bilm-filter]");
        on(filter,"input",()=>{const needle=filter.value.trim().toLowerCase();rows.forEach(r=>r.hidden=!r.textContent.toLowerCase().includes(needle));});
        on(q(root,"[data-bilm-copy]"),"click",()=>{const cell=s=>'"'+s.replaceAll('"','""')+'"';copy(root,all(root,"table tr").map(r=>all(r,"th,td").map(c=>cell(c.textContent.trim())).join(",")).join("\n"));});break;
      }
      case "cleaning-log":{
        const log=q(root,"[data-bilm-log]");
        const renumber=()=>all(log,"fieldset").forEach((x,i)=>q(x,"legend").textContent="Decision "+(i+1));
        on(q(root,"[data-bilm-add]"),"click",()=>{if(log.children.length>=20)return;const field=log.firstElementChild.cloneNode(true);all(field,"input").forEach(i=>{i.value="";i.defaultValue="";});q(field,"[data-remove]")?.remove();const button=document.createElement("button");button.type="button";button.dataset.remove="";button.textContent="Remove decision";on(button,"click",()=>{field.remove();renumber();});field.append(button);log.append(field);renumber();q(field,"input").focus();});
        on(q(root,"[data-bilm-copy]"),"click",()=>copy(root,all(log,"fieldset").map((f,i)=>"Decision "+(i+1)+"\n"+all(f,"[data-log-key]").map(x=>x.dataset.logKey+": "+x.value).join("\n")).join("\n\n")));break;
      }
      case "eda-scatter":{
        const records=all(root,"[data-bilm-record]"),points=all(root,"[data-bilm-point]");
        const update=()=>records.forEach((r,i)=>{const a=q(r,"[data-bilm-attendance]"),p=q(r,"[data-bilm-projects]");q(a.parentNode,"output").textContent=a.value;q(p.parentNode,"output").textContent=p.value;points[i].setAttribute("cx",42+Number(a.value)*2.8);points[i].setAttribute("cy",190-Number(p.value)*34);});
        all(root,"input[type=range]").forEach(i=>on(i,"input",update));on(q(root,"[data-bilm-reset]"),"click",()=>{all(root,"input[type=range]").forEach(i=>i.value=i.defaultValue);update();});update();break;
      }
      case "lesson-completion":{
        const count=q(document,"[data-check-count]"),progress=q(document,"[data-check-progress]");
        const update=()=>{const n=progress?Number(progress.value):0,total=progress?Number(progress.max):0,pct=total?Math.round(100*n/total):0;q(root,"[data-bilm-ring]").setAttribute("stroke-dasharray",pct+" 100");q(root,"[data-bilm-ring]").style.visibility=pct>0?"visible":"hidden";q(root,"[data-bilm-percent]").textContent=total?pct+"%":"—";q(root,"[data-bilm-progress-text]").textContent=total?(pct+"% complete"):"Preview";};
        if(count)new MutationObserver(update).observe(count,{childList:true,characterData:true,subtree:true});if(progress)new MutationObserver(update).observe(progress,{attributes:true,attributeFilter:["value","max"]});update();break;
      }
    }
  }
})();
