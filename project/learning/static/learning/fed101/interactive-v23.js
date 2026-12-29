/* All V2.3 teaching state is local and ungraded. Scripts execute only in a sandbox. */
(() => {
  "use strict";
  const make=(tag,text)=>{const el=document.createElement(tag);if(text!==undefined)el.textContent=text;return el};
  const root=document.querySelector("[data-v23-studio]");
  if(root){
    const data=JSON.parse(document.getElementById("fed-v23-studio-data").textContent), css=data.mode==="css";
    const q=s=>root.querySelector(s), fields=Object.fromEntries([...root.querySelectorAll("[data-v23-code]")].map(e=>[e.dataset.v23Code,e]));
    const selector=q("#fed-v23-experiment"), preview=q("[data-v23-preview]"), status=q("[data-v23-status]"), live=q("[data-v23-live]");
    const controlRoot=q("[data-v23-controls]"), consoleEl=q("[data-v23-console]"), traceEl=q("[data-v23-trace]");
    let index=0, frame=null, ready=false, seq=0, requested=0, timer=null, pending=null, outputs=[], traces=new Map();
    const drafts=data.experiments.map(e=>({html:e.html,css:e.css,js:e.js}));
    const current=()=>({html:fields.html.value,css:fields.css.value,js:fields.js?.value||""});
    const measure=m=>{for(const el of root.querySelectorAll("[data-v23-measure]"))el.textContent=m&&typeof m[el.dataset.v23Measure]==="string"?m[el.dataset.v23Measure].slice(0,100):"—"};
    function clearOutput(){outputs=[];traces.clear();if(consoleEl)consoleEl.textContent="";if(traceEl)traceEl.replaceChildren();measure(null)}
    function close(){clearTimeout(timer);if(frame)frame.remove();frame=null;ready=false;pending=null;status.textContent="Preview closed."}
    function create(){
      frame=document.createElement("iframe");
      frame.setAttribute("sandbox","allow-scripts");
      frame.setAttribute("referrerpolicy","no-referrer");
      frame.title=css?"Live CSS Studio preview":"JavaScript Studio local preview";
      frame.src=css?root.dataset.cssRunner:root.dataset.jsRunner;
      preview.append(frame);
    }
    function deliver(){
      if(!frame||!ready||!pending)return;
      const code=pending;pending=null;
      if(css){
        requested=++seq;
        frame.contentWindow.postMessage({type:"html-studio-render",sequence:requested,source:"<!doctype html><html lang=\"en\"><head><title>CSS Studio</title></head><body>"+code.html+"</body></html>",css:code.css},"*");
      }else frame.contentWindow.postMessage({type:"js-studio-run",code},"*");
    }
    function run(){
      clearTimeout(timer);
      const code=current();
      if(code.html.length>6000||code.css.length>4000||code.js.length>6000){status.textContent="Code exceeds the editor limits.";return}
      if(!css){close();clearOutput();create()}else if(!frame){create()}
      pending=code;status.textContent=css?"Updating CSS…":"Running JavaScript…";deliver();
    }
    function schedule(){
      clearTimeout(timer);
      if(live.checked){status.textContent="Updating after you pause…";timer=setTimeout(run,css?150:700)}
      else status.textContent="Code changed. Run to update the preview.";
    }
    function addLog(level,text){
      if(!consoleEl||outputs.length>=100)return;
      outputs.push("["+String(level).slice(0,10)+"] "+text.slice(0,1000));
      consoleEl.textContent=outputs.join("\n");
    }
    function addTrace(label,value){
      if(!traceEl||(!traces.has(label)&&traces.size>=30))return;
      traces.set(label.slice(0,80),value.slice(0,500));
      traceEl.replaceChildren(...[...traces].map(([name,value])=>{const div=make("div");div.append(make("dt",name),make("dd",value));return div}));
    }
    window.addEventListener("message",event=>{
      if(!frame||event.source!==frame.contentWindow||event.origin!=="null"||!event.data)return;
      const d=event.data;
      if(css){
        if(d.type==="html-studio-ready"){ready=true;deliver()}
        if(d.sequence!==requested)return;
        if(d.type==="html-studio-rendered")status.textContent="CSS preview updated locally.";
        if(d.type==="css-studio-measurement")measure(d.measurement);
        if(d.type==="html-studio-error")status.textContent=String(d.message).slice(0,300);
      }else{
        if(d.type==="js-studio-ready"){ready=true;deliver()}
        if(d.type==="js-studio-log"&&typeof d.text==="string")addLog(d.level,d.text);
        if(d.type==="js-studio-trace"&&typeof d.label==="string"&&typeof d.value==="string")addTrace(d.label,d.value);
        if(d.type==="js-studio-complete")status.textContent=d.failed?"JavaScript error. See console.":"JavaScript preview running locally.";
      }
    });
    function variableRegex(name){return new RegExp("("+name+"\\s*:\\s*)([^;{}]+)(?=;|})")}
    function syncControls(){
      if(!controlRoot)return;
      for(const input of controlRoot.querySelectorAll("[data-v23-variable]")){
        const control=data.experiments[index].controls.find(c=>c.var===input.dataset.v23Variable), match=fields.css.value.match(variableRegex(control.var));
        input.disabled=!match;
        if(!match)continue;
        const raw=match[2].trim();
        if(control.kind==="range"){
          const n=Number(raw.endsWith(control.unit)?raw.slice(0,-control.unit.length):NaN);
          if(Number.isFinite(n)&&n>=control.min&&n<=control.max)input.value=String(n);
        }else if(control.kind==="color"&&/^#[0-9a-fA-F]{6}$/.test(raw))input.value=raw;
        else if(control.kind==="choice"&&control.options.includes(raw))input.value=raw;
        const output=input.parentElement.querySelector("output");if(output)output.textContent=raw;
      }
    }
    function renderControls(){
      if(!controlRoot)return;
      controlRoot.replaceChildren();
      for(const control of data.experiments[index].controls){
        const label=make("label",control.label), input=make(control.kind==="choice"?"select":"input"), output=make("output");
        input.dataset.v23Variable=control.var;input.setAttribute("aria-label",control.label);
        if(control.kind==="choice"){for(const item of control.options){const opt=make("option",item);opt.value=item;input.append(opt)}}
        else{input.type=control.kind;if(control.kind==="range"){input.min=control.min;input.max=control.max;input.step=control.step}}
        input.value=String(control.value);
        label.append(input,output);controlRoot.append(label);
        input.addEventListener("input",()=>{
          const value=input.value+(control.kind==="range"?control.unit:""), regex=variableRegex(control.var);
          if(!regex.test(fields.css.value))return;
          fields.css.value=fields.css.value.replace(regex,(_,prefix)=>prefix+value);
          output.textContent=value;schedule();
        });
        if(control.kind==="choice")input.addEventListener("change",()=>{const regex=variableRegex(control.var);if(regex.test(fields.css.value)){fields.css.value=fields.css.value.replace(regex,(_,prefix)=>prefix+input.value);output.textContent=input.value;schedule()}});
      }
      syncControls();
    }
    function load(){
      const exp=data.experiments[index];const draft=drafts[index];
      for(const key of Object.keys(fields))fields[key].value=draft[key];
      q("[data-v23-task]").textContent=exp.task;q("[data-v23-expected]").textContent=exp.expected;
      close();clearOutput();renderControls();
      if(css||live.checked)run();else status.textContent="Run JavaScript to see output.";
    }
    selector.addEventListener("change",()=>{drafts[index]=current();index=Number(selector.value);load()});
    for(const input of Object.values(fields)){input.addEventListener("input",()=>{syncControls();schedule()});input.addEventListener("keydown",event=>{if((event.ctrlKey||event.metaKey)&&event.key==="Enter"){event.preventDefault();run()}})}
    q("[data-v23-run]").addEventListener("click",run);q("[data-v23-stop]").addEventListener("click",()=>{live.checked=false;close()});
    q("[data-v23-reset]").addEventListener("click",()=>{const e=data.experiments[index];drafts[index]={html:e.html,css:e.css,js:e.js};load()});
    live.addEventListener("change",()=>{if(live.checked)run();else{clearTimeout(timer);status.textContent="Live update paused."}});
    for(const button of root.querySelectorAll("[data-v23-width]"))button.addEventListener("click",()=>{preview.dataset.width=button.dataset.v23Width;for(const other of root.querySelectorAll("[data-v23-width]"))other.setAttribute("aria-pressed",String(other===button))});
    load();
  }
  const predict=document.querySelector("[data-v23-prediction]");
  if(predict){
    const data=JSON.parse(document.getElementById("fed-v23-prediction-data").textContent), feedback=predict.querySelector("[data-v23-prediction-feedback]");
    predict.querySelector("[data-v23-check]").addEventListener("click",()=>{
      const selected=predict.querySelector("input:checked");
      feedback.textContent=!selected?"Choose an answer first.":Number(selected.value)===data.correct?"Correct! "+data.explanation:"Not quite. Try again or open the explanation.";
    });
    for(const radio of predict.querySelectorAll("input"))radio.addEventListener("change",()=>feedback.textContent="");
  }
  const activity=document.querySelector("[data-v23-activity]");
  if(!activity)return;
  const a=s=>activity.querySelector(s);
  if(activity.dataset.v23Activity==="web"){
    let stage=0,timer=null;
    const result=a("#fed-v23-web-result"), packet=a("[data-web-packet]"), status=a("[data-web-status]");
    function render(){
      const ok=result.value==="200";
      const messages=["Start in the browser. No request has been sent.","Browser sends HTTP request for the page.","Server looks for the resource.",ok?"Server sends HTTP 200 and HTML.":"Server sends HTTP 404: resource not found.",ok?"Browser reads the response and displays the lesson.":"Browser displays a not-found response."];
      activity.dataset.step=String(stage);packet.textContent=stage===3?(ok?"200 HTML":"404"):stage===4?"Response":"Request";
      for(const node of activity.querySelectorAll("[data-web-node]"))node.classList.toggle("fed-v23-node-active",node.dataset.webNode===(stage===2||stage===3?"server":"browser"));
      status.textContent=messages[stage];a("[data-web-next]").disabled=stage===4;
    }
    const reset=()=>{clearInterval(timer);timer=null;stage=0;render()};
    a("[data-web-next]").addEventListener("click",()=>{clearInterval(timer);timer=null;stage=Math.min(4,stage+1);render()});
    a("[data-web-play]").addEventListener("click",()=>{reset();stage=1;render();timer=setInterval(()=>{stage++;render();if(stage===4){clearInterval(timer);timer=null}},950)});
    a("[data-web-reset]").addEventListener("click",reset);result.addEventListener("change",reset);render();
  }else if(activity.dataset.v23Activity==="git"){
    let dirty=false, staged=false, count=0;
    const branch=a("#fed-v23-git-branch"), history=a("[data-git-history]"), status=a("[data-git-status]");
    const commits={main:[],feature:[]};
    function render(){
      a("[data-git-working]").textContent=dirty?"index.html changed":"No unstaged changes";
      a("[data-git-stage]").textContent=staged?"index.html staged":"Empty";
      branch.disabled=dirty||staged;
      history.replaceChildren(make("li","Initial commit (shared)"),...commits[branch.value].map(message=>make("li",message)));
      a("[data-git-compare]").textContent="main: "+commits.main.length+" new commit(s) · feature/course-card: "+commits.feature.length+" new commit(s)";
      a('[data-git-action="stage"]').disabled=!dirty;
      a('[data-git-action="commit"]').disabled=!staged;
      a('[data-git-action="review"]').disabled=branch.value!=="feature"||!commits.feature.length||dirty||staged;
    }
    activity.addEventListener("click",event=>{const action=event.target.dataset.gitAction;if(!action)return;
      if(action==="edit"){dirty=true;status.textContent="File changed but not staged."}
      if(action==="stage"&&dirty){dirty=false;staged=true;status.textContent="Changes staged; no commit yet."}
      if(action==="commit"&&staged){
        commits[branch.value].push(`Commit ${++count}: update index.html (${branch.value==="main"?"main":"feature/course-card"})`);
        staged=false;status.textContent="Commit recorded on the selected branch only.";
      }
      if(action==="review"&&branch.value==="feature"&&commits.feature.length&&!dirty&&!staged){
        status.textContent="Review request prepared: feature/course-card has "+commits.feature.length+" new commit(s). Main is unchanged. No real PR was created.";
      }
      if(action==="reset"){dirty=staged=false;count=0;branch.value="main";commits.main=[];commits.feature=[];status.textContent="Simulation reset."}
      render();
    });
    branch.addEventListener("change",()=>{status.textContent="Switched to "+branch.options[branch.selectedIndex].textContent;render()});render();
  }else if(activity.dataset.v23Activity==="capstone"){
    const boxes=[...activity.querySelectorAll("[data-cap-item]")];
    for(const box of boxes)box.addEventListener("change",()=>{const n=boxes.filter(b=>b.checked).length;a("[data-cap-progress]").value=n;a("[data-cap-status]").textContent=n+" of 6 milestones checked"});
  }
})();
