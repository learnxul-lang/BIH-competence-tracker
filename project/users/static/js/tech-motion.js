"use strict";
// Decorative, synthetic geometry only: no participant data or actual status/progress is read.
(() => {
  const route=document.currentScript?.dataset.techRoute||"";
  const main=document.getElementById("site-content");
  const controls=document.querySelector("[data-tech-controls]");
  const toggle=controls?.querySelector("[data-tech-toggle]");
  if(!main||!toggle||route==="home"||!route)return;
  const body=document.body;
  const motion=matchMedia("(prefers-reduced-motion: reduce)");
  const KEY="bih-tech-paused";
  const TAU=Math.PI*2, PERIOD=16000;
  const has=name=>body.classList.contains(name);
  const auth=has("bih-login-page")||has("bih-registration-page")||has("bih-status-page")||route.startsWith("password_reset");
  const classroom=main.querySelector("[data-classroom]");
  const stage=classroom?.dataset.classroomStage;
  const staff=["admin_dashboard","admin_participant_detail","assessor","accounts","audit","reviews","review_lesson","submission_inbox","grading_inbox","grade_submission","foundation_v3_bank","python_configure"].includes(route);
  let mode="mesh",selector=".reader-heading,.page-header,.site-page-title,h1",tone="light";
  if(has("bih-status-page"))mode="signal";
  else if(has("bih-registration-page"))mode="branch";
  else if(auth)mode="shield";
  else if(has("bih-journey-page")){mode="stream";selector=".ux-next-card";tone="dark";}
  else if(has("bih-roadmap-page")){mode="branch";selector=".roadmap-hero";tone="dark";}
  else if(has("bih-competence-page")){mode="analytics";selector=".cp-hero";tone="dark";}
  else if(staff)mode="mesh";
  else if(classroom){mode=stage==="lab"?"circuit":"wave";selector=".fv-header,.reader-heading";}
  else if(has("bih-engineering-page")){mode="circuit";selector=".eng-header,.reader-heading";}
  else if(route==="saved_lessons")mode="constellation";
  else if(route==="workspace")mode="orbit";
  let host=auth?body:main.querySelector(selector);
  if(!host)return;
  const canvas=document.createElement("canvas");
  const ctx=canvas.getContext("2d",{alpha:true});
  if(!ctx)return;
  // Heading-only staff pages get a small header, not an animation over their table.
  if(!auth&&host.tagName==="H1"){
    const wrapper=document.createElement("header");
    wrapper.className="bih-tech-title";
    host.before(wrapper);wrapper.append(host);host=wrapper;
  }
  canvas.className="bih-tech-canvas";
  canvas.setAttribute("aria-hidden","true");canvas.hidden=true;
  host.prepend(canvas);
  host.classList.add(auth?"bih-tech-auth":"bih-tech-host");
  host.dataset.techTone=tone;host.dataset.techMode=mode;
  let paused=false,visible=true,raf=0,last=null,elapsed=0,lastDraw=-Infinity,w=1,h=1;
  try{paused=localStorage.getItem(KEY)==="1";}catch(_){}
  const color=tone==="dark"?"#eee5ff":"#6534ce",accent=tone==="dark"?"#b9dcff":"#397bc7";
  const nodes=Array.from({length:20},(_,i)=>({
    x:.12+((i*37)%79)/100,y:.15+((i*23)%70)/100,phase:i*1.7
  }));
  const clamp=v=>Math.max(0,Math.min(1,v));
  function line(points,alpha=.55,ink=color,width=1){
    ctx.globalAlpha=alpha;ctx.strokeStyle=ink;ctx.lineWidth=width;
    ctx.beginPath();points.forEach(([x,y],i)=>i?ctx.lineTo(x,y):ctx.moveTo(x,y));ctx.stroke();
  }
  function dot(x,y,r=2,alpha=.8,ink=color){
    ctx.globalAlpha=alpha;ctx.fillStyle=ink;ctx.beginPath();ctx.arc(x,y,r,0,TAU);ctx.fill();
  }
  function ring(x,y,rx,ry,rotation,alpha=.5,ink=color){
    ctx.globalAlpha=alpha;ctx.strokeStyle=ink;ctx.lineWidth=1;
    ctx.beginPath();ctx.ellipse(x,y,rx,ry,rotation,0,TAU);ctx.stroke();
  }
  function motif(x,y,width,height,t,opacity){
    if(width<8||height<8)return;
    ctx.save();ctx.translate(x,y);
    // All geometry is clipped to its own decorative slot; no overlap with page controls.
    ctx.beginPath();ctx.rect(0,0,width,height);ctx.clip();
    const px=v=>width*v, py=v=>height*v;
    const phase=t/PERIOD*TAU, cx=width*.55,cy=height*.5;
    const u=Math.min(width,height);
    const path=(pts,a,ink=color,thick=1)=>line(pts.map(([x,y])=>[px(x),py(y)]),a*opacity,ink,thick);
    const point=(x,y,r=2,a=.8,ink=color)=>dot(px(x),py(y),r,a*opacity,ink);
    if(mode==="shield"||mode==="signal"||mode==="orbit"){
      const base=u*.35;
      for(let i=0;i<3;i++){
        const a=phase+i*TAU/3;
        const radius=base*(.56+i*.21);
        ring(cx,cy,radius,radius*(mode==="orbit"?.48:.83),mode==="orbit"?a*.5:0,opacity*.5);
        dot(cx+Math.cos(a)*radius,cy+Math.sin(a)*radius*.75,2.4,opacity*.9,accent);
      }
      if(mode==="shield"){
        path([[.55,.23],[.72,.32],[.70,.60],[.55,.78],[.40,.60],[.38,.32],[.55,.23]],.85);
        ring(cx,cy-u*.055,u*.07,u*.075,0,opacity*.7);
      }else if(mode==="signal"){
        for(let i=0;i<3;i++)ring(cx,cy,base*(.3+i*.24),base*(.3+i*.24),0,opacity*(.18+.3*(1+Math.sin(phase-i))/2),accent);
      }
    }else if(mode==="branch"){
      const tree=[[[.08,.5],[.32,.5],[.48,.22],[.72,.22],[.9,.12]],[[.32,.5],[.48,.5],[.72,.5],[.9,.5]],[[.32,.5],[.48,.78],[.72,.78],[.9,.88]]];
      for(let i=0;i<tree.length;i++){
        const branch=tree[i];path(branch,.65);
        branch.forEach(([x,y],j)=>point(x,y,2+(1+Math.sin(phase+j+i))*.6,.75,j===branch.length-1?accent:color));
      }
    }else if(mode==="circuit"){
      for(let i=0;i<5;i++){
        const row=.12+i*.18, elbow=.24+(i%3)*.12, end=.90-(i%2)*.12;
        path([[.05,row],[elbow,row],[elbow+.13,row+.06],[end,row+.06]],.6);
        point(end,row+.06,2,.8);
        const f=(t/PERIOD+i*.2)%1;
        const x=.05+(end-.05)*f;
        const y=x<=elbow?row:x>=elbow+.13?row+.06:row+.06*(x-elbow)/.13;
        point(x,y,2.8,.9,accent);
      }
      ring(cx,cy,u*.17,u*.17,0,opacity*.18);
    }else if(mode==="wave"||mode==="stream"||mode==="analytics"){
      // Abstract waves, not charts or numerical assessment results.
      for(let i=0;i<4;i++){
        const points=[];
        for(let j=0;j<=26;j++){
          const x=j/26, y=.22+i*.17+.07*Math.sin(x*TAU*(mode==="wave"?1.4:1)+phase+i*.65);
          points.push([x,y]);
        }
        path(points,.45+i*.07,i%2?accent:color);
        const q=points[Math.floor(((t/PERIOD+i*.23)%1)*26)];
        point(q[0],q[1],2.5,.85,accent);
      }
      if(mode==="analytics")for(let i=0;i<4;i++)ring(cx,cy,u*(.13+i*.055),u*(.10+i*.044),phase*.2,opacity*.14);
      if(mode==="stream")for(let i=0;i<5;i++)point(.1+i*.19,.89,2,.48,accent);
    }else{
      const p=nodes.map(n=>[n.x+.035*Math.sin(phase+n.phase),n.y+.045*Math.cos(phase+n.phase)]);
      const limit=mode==="constellation"?.25:.32;
      for(let i=0;i<p.length;i++){
        let linked=0;
        for(let j=i+1;j<p.length&&linked<2;j++){
          if(Math.hypot(p[i][0]-p[j][0],p[i][1]-p[j][1])<limit){path([p[i],p[j]],.42);linked++;}
        }
        point(p[i][0],p[i][1],1.6+.55*(1+Math.sin(phase+i)),.75,i%4===0?accent:color);
      }
    }
    ctx.restore();ctx.globalAlpha=1;
  }
  function draw(t){
    ctx.clearRect(0,0,w,h);
    if(auth){
      // Keep central forms and labels clean; narrow screens get edge-only decoration.
      const side=w<700?Math.min(46,w*.10):Math.min(w*.22,280);
      const hh=Math.min(h*.62,440), y=Math.max(16,(h-hh)/2);
      motif(0,y,side,hh,t,w<700?.16:.44);
      motif(w-side,y,side,hh,(t+PERIOD*.5)%PERIOD,w<700?.16:.44);
    }else{
      const sw=Math.min(w*.43,350);
      motif(w-sw,0,sw,h,t,w<600?.20:tone==="dark"?.48:.40);
    }
  }
  function stop(){if(raf)cancelAnimationFrame(raf);raf=0;last=null;lastDraw=-Infinity;}
  function busy(){
    return !!main.querySelector(".classroom-focused")||
      !!document.activeElement?.matches?.("input,textarea,select,[contenteditable='true'],iframe");
  }
  function tick(now){
    if(paused||motion.matches||document.hidden||!visible||busy()){sync();return;}
    if(last!==null)elapsed=(elapsed+Math.min(now-last,100))%PERIOD;
    last=now;
    if(now-lastDraw>=42){draw(elapsed);lastDraw=now;}
    raf=requestAnimationFrame(tick);
  }
  function resize(){
    const rect=host.getBoundingClientRect();
    w=Math.max(1,auth?window.innerWidth:rect.width);
    h=Math.max(1,auth?window.innerHeight:rect.height);
    const ratio=Math.min(window.devicePixelRatio||1,1.5,Math.sqrt(1600000/(w*h)));
    canvas.width=Math.max(1,Math.round(w*ratio));canvas.height=Math.max(1,Math.round(h*ratio));
    ctx.setTransform(canvas.width/w,0,0,canvas.height/h,0,0);
    if(!motion.matches&&!paused)draw(elapsed);
  }
  function sync(){
    stop();
    const blocked=motion.matches;
    controls.hidden=blocked;
    toggle.textContent=paused?"Resume background":"Pause background";
    toggle.setAttribute("aria-pressed",String(paused));
    canvas.hidden=blocked||paused;
    const suspended=busy()||document.hidden||!visible;
    host.classList.toggle("bih-tech-suspended",suspended);
    if(!blocked&&!paused&&!suspended){
      resize();raf=requestAnimationFrame(tick);
    }
  }
  toggle.addEventListener("click",()=>{
    paused=!paused;
    try{localStorage.setItem(KEY,paused?"1":"0");}catch(_){}
    sync();
  });
  motion.addEventListener("change",sync);
  document.addEventListener("visibilitychange",sync);
  document.addEventListener("focusin",sync);
  document.addEventListener("focusout",()=>setTimeout(sync,0));
  window.addEventListener("resize",resize,{passive:true});
  window.addEventListener("storage",event=>{if(event.key===KEY){paused=event.newValue==="1";sync();}});
  if("ResizeObserver" in window&&!auth)new ResizeObserver(resize).observe(host);
  if("IntersectionObserver" in window&&!auth)new IntersectionObserver(entries=>{visible=entries[0].isIntersecting;sync();}).observe(host);
  if(classroom&&"MutationObserver" in window)new MutationObserver(sync).observe(classroom,{attributes:true,attributeFilter:["class"]});
  sync();
})();
