(() => {
"use strict";
const root=document.querySelector("[data-cdf-mock]");if(!root)return;
const work=root.querySelector("[data-cdf-mock-work]"),q=JSON.parse(document.getElementById("cdf-mock-questions").textContent);
let deadline=0,timer=null,index=0,answers=Array(q.length).fill(""),marks=Array(q.length).fill(false),review=false;
const el=(tag,txt,cls)=>{const n=document.createElement(tag);if(txt!==undefined)n.textContent=txt;if(cls)n.className=cls;return n};
const button=(txt,action)=>{const n=el("button",txt,"reader-action");n.type="button";n.addEventListener("click",action);return n};
function score(){return marks.filter(Boolean).length}
function finish(){clearInterval(timer);timer=null;review=true;index=0;render()}
function render(){
  const item=q[index],headline=el("h3",(review?"Review ":"Question ")+(index+1)+" of "+q.length),status=el("p",item.domain+" · "+item.type);
  const progress=el("progress");progress.max=q.length;progress.value=index+1;progress.setAttribute("aria-label","Question position");
  const prompt=el("p",item.prompt),bar=el("div",undefined,"cdf-mock-links");
  const prev=button("Previous",()=>{index--;render()});prev.disabled=index===0;
  const next=button("Next",()=>{index++;render()});next.disabled=index===q.length-1;
  bar.append(prev,next);
  const jump=el("select");jump.setAttribute("aria-label","Jump to question");
  q.forEach((_,i)=>{const o=el("option","Question "+(i+1)+(answers[i].trim()?" · answered":""));o.value=i;jump.append(o)});jump.value=index;jump.addEventListener("change",()=>{index=Number(jump.value);render()});bar.append(jump);
  work.replaceChildren(headline,status,progress,prompt);
  if(review){
    const result=el("p","Self-reviewed score: "+score()+" / "+q.length+" (mark only fully correct answers).");
    const original=el("pre",answers[index]||"No answer entered"),model=el("p",item.answer),label=el("label"),check=el("input");
    check.type="checkbox";check.checked=marks[index];check.addEventListener("change",()=>{marks[index]=check.checked;result.textContent="Self-reviewed score: "+score()+" / "+q.length+" (mark only fully correct answers).";});
    label.append(check,document.createTextNode(" My answer meets the model answer"));work.append(el("h4","Your response"),original,el("h4","Model answer"),model,label,result,bar,button("Restart mock",()=>{clearInterval(timer);answers.fill("");marks.fill(false);review=false;index=0;start()}));
  }else{
    const clock=el("p");clock.dataset.cdfClock="";clock.setAttribute("aria-label","Time remaining");const label=el("label","Your answer");const input=el("textarea");input.rows=6;input.maxLength=3000;input.value=answers[index];input.addEventListener("input",()=>{answers[index]=input.value;});label.append(input);
    const submit=button("Finish and review",()=>{const unanswered=answers.filter(x=>!x.trim()).length;if(unanswered&&!window.confirm(unanswered+" questions unanswered. Finish mock?"))return;finish()});
    work.append(clock,label,bar,submit);tick();
  }
}
function tick(){if(review)return;const remaining=Math.max(0,Math.ceil((deadline-Date.now())/1000)),clock=work.querySelector("[data-cdf-clock]");if(clock)clock.textContent="Time remaining: "+Math.floor(remaining/60)+":"+String(remaining%60).padStart(2,"0");if(!remaining)finish()}
function start(){deadline=Date.now()+90*60*1000;render();timer=setInterval(tick,1000)}
root.querySelector("[data-cdf-start]").addEventListener("click",start);
window.addEventListener("pagehide",()=>clearInterval(timer));
})();