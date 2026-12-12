"use strict";
// Immersive decorative geometry, never participant data or live metrics.
(() => {
  const route=document.currentScript?.dataset.techRoute||"";
  const main=document.getElementById("site-content");
  const controls=document.querySelector("[data-tech-controls]");
  const toggle=controls?.querySelector("[data-tech-toggle]");
  if(!main||!toggle||!route||route==="home")return;
  const body=document.body, classroom=main.querySelector("[data-classroom]");
  const motion=matchMedia("(prefers-reduced-motion: reduce)");
  const KEY="bih-tech-paused", TAU=2*Math.PI, PERIOD=42000, COVERAGE=.75;
  const MODES=["digital-globe","infinity-loop","geometric-core","quantum-orbitals","neural-network-3d","liquid-wave","galaxy-vortex"];
  // Select once per page load. Stages rendered by the same foundation route
  // are distinct interfaces; no time-driven switching or crossfade.
  const has=name=>body.classList.contains(name);
  const routeModes={
    login:0,register:4,workspace:3,
    participant:1,content_list:6,foundation_v3_home:6,
    foundation_v3:5,lesson:5,engineering_studio:2,python_studio:2,
    my_submissions:3,grade_results:3,saved_lessons:6,
    admin_dashboard:2,admin_participant_detail:2,accounts:2,audit:2,
    assessor:4,grading_inbox:4,grade_submission:4,submission_inbox:4,
    reviews:4,review_lesson:4,foundation_v3_bank:4,python_configure:2,
    task_list:1
  };
  const modeIndex=has("bih-status-page")?3:
    has("bih-registration-page")?4:
    has("bih-login-page")||route.startsWith("password_reset")?0:
    has("bih-competence-page")?3:
    classroom? (classroom.dataset.classroomStage==="lab"?2:5):
    has("bih-engineering-page")?2:
    has("bih-roadmap-page")?6:
    has("bih-journey-page")?1:
    Object.hasOwn(routeModes,route)?routeModes[route]:4;
  const canvas=document.createElement("canvas");
  const ctx=canvas.getContext("2d",{alpha:true});
  if(!ctx)return;
  // Fixed viewport layer outside the main column, behind all foreground elements.
  canvas.className="bih-tech-canvas";
  canvas.setAttribute("aria-hidden","true");canvas.hidden=true;
  canvas.dataset.techCoverage="75";
  body.prepend(canvas);
  body.classList.add("bih-immersive-motion");
  body.dataset.techMode=MODES[modeIndex];
  const purple="#6534ce",blue="#397bc7",violet="#9472dc",ink="#49475f";
  let paused=false,visible=true,raf=0,last=null,elapsed=0,lastDraw=-Infinity,w=1,h=1,left=0,top=0,mobile=false;
  try{paused=localStorage.getItem(KEY)==="1";}catch(_){}
  const sphere=Array.from({length:104},(_,i)=>{
    const y=1-2*(i+.5)/104,r=Math.sqrt(1-y*y),a=i*2.399963;
    return [r*Math.cos(a),y,r*Math.sin(a)];
  });
  const galaxy=Array.from({length:720},(_,i)=>{
    const r=Math.sqrt((i+.5)/720)*1.35, arm=i%4;
    return [r,arm*TAU/4+r*3.1+.55*Math.sin(i*2.399963),.13*Math.sin(i*3.17)*(1-r/1.6)];
  });
  const ring=(radius,segments=64)=>Array.from({length:segments+1},(_,i)=>[radius*Math.cos(i/segments*TAU),radius*Math.sin(i/segments*TAU),0]);
  const unitRing=ring(1);
  function rotate([x,y,z],a,b,c=0){
    const q=x*Math.cos(a)+z*Math.sin(a),r=-x*Math.sin(a)+z*Math.cos(a);
    const v=y*Math.cos(b)-r*Math.sin(b),d=y*Math.sin(b)+r*Math.cos(b);
    return [q*Math.cos(c)-v*Math.sin(c),q*Math.sin(c)+v*Math.cos(c),d];
  }
  function renderer(index,t){
    const phase=t/PERIOD*TAU;
    // Reserve 75% of available viewport area for the decorative layer.
    // Desktop: right-hand 75% of width; mobile: upper 75% of height.
    const sw=mobile?w:w*COVERAGE,sh=mobile?h*COVERAGE:h;
    const cx=mobile?w*.5:w*.625,cy=mobile?sh*.5:h*.48;
    const size=Math.min(sw,sh)*.42;
    const a=phase*3,b=.36*Math.sin(phase*2)+.22;
    const intensity=mobile?.58:.82;
    ctx.save();ctx.beginPath();ctx.rect(mobile?0:w*(1-COVERAGE),0,sw,sh);ctx.clip();
    const project=p=>{
      const [x,y,z]=rotate(p,a,b,.18*Math.sin(phase*2));
      const k=4.4/(4.4-z);
      return [cx+x*size*k,cy+y*size*k,k];
    };
    function line(points,color=purple,alpha=.55,width=1.3){
      ctx.strokeStyle=color;ctx.globalAlpha=intensity*alpha;ctx.lineWidth=width;
      ctx.beginPath();
      points.forEach((p,i)=>{const [x,y]=project(p);if(i)ctx.lineTo(x,y);else ctx.moveTo(x,y);});
      ctx.stroke();
    }
    function dot(p,r=2.5,color=purple,alpha=.85){
      const [x,y,k]=project(p);
      ctx.fillStyle=color;ctx.globalAlpha=intensity*alpha;ctx.beginPath();ctx.arc(x,y,r*k,0,TAU);ctx.fill();
    }
    const steps=mobile?36:64;
    const curve=fn=>Array.from({length:steps+1},(_,i)=>fn(i/steps*TAU));
    if(index===0){
      // Rotating digital globe: latitude and longitude mesh with orbiting nodes.
      for(let i=1;i<10;i++){
        const p=i*Math.PI/10;
        line(curve(q=>[Math.sin(p)*Math.cos(q),Math.cos(p),Math.sin(p)*Math.sin(q)]),purple,.58,1.4);
      }
      for(let i=0;i<(mobile?6:10);i++){
        const q=i*Math.PI/(mobile?6:10);
        line(curve(p=>[Math.sin(p)*Math.cos(q),Math.cos(p),Math.sin(p)*Math.sin(q)]),blue,.52,1.3);
      }
      sphere.forEach((p,i)=>{if(!mobile||i%2===0)dot(p,2.7,i%4?purple:blue);});
    }else if(index===1){
      // A multi-strand infinity ribbon twists about its own centerline.
      for(let i=0;i<(mobile?7:13);i++){
        const n=i/(mobile?6:12)-.5;
        line(curve(q=>{
          const twist=q*2+phase*3;
          return [1.18*Math.sin(q)+n*.16*Math.cos(twist),.51*Math.sin(2*q)+n*.30*Math.cos(twist),.45*Math.cos(q)+n*.32*Math.sin(twist)];
        }),i%3?purple:blue,.36+i*.035,1.7);
      }
      for(let i=0;i<8;i++){const q=phase*4+i*TAU/8;dot([1.18*Math.sin(q),.51*Math.sin(2*q),.45*Math.cos(q)],3.5,blue);}
    }else if(index===2){
      // Morph a cube's vertex positions continuously toward an octahedral core.
      const m=.5+.5*Math.sin(phase*5);
      const vertices=[];
      for(const x of [-1,1])for(const y of [-1,1])for(const z of [-1,1]){
        const k=.65+.10*Math.sin(phase*4);
        vertices.push(rotate([x*k*(1-.55*m),y*k*(1+.22*m),z*k*(1-.55*m)],phase*2,.3*m*y));
      }
      for(let i=0;i<8;i++)for(let j=i+1;j<8;j++){
        const bits=i^j;if(bits===1||bits===2||bits===4)line([vertices[i],vertices[j]],purple,.88,2.7);
      }
      const core=[[0,-1,0],[.9,0,0],[0,0,.9],[-.9,0,0],[0,0,-.9],[0,1,0]];
      const inner=core.map(p=>rotate(p,phase*-4,phase*2));
      for(let i=1;i<=4;i++){
        line([inner[0],inner[i],inner[5]],blue,.75,2.1);
        line([inner[i],inner[i===4?1:i+1]],blue,.75,2.1);
      }
      vertices.forEach(p=>dot(p,4.3,purple));inner.forEach(p=>dot(p,3.5,blue));
    }else if(index===3){
      // Independently tilted quantum orbital rings and moving energy grains.
      for(let i=0;i<5;i++){
        const tilt=i*.68+phase*(i%2?2:-2),turn=i*.91+phase*3;
        const r=.91+i*.045;
        line(unitRing.map(p=>rotate(p.map(v=>v*r),turn,tilt)),i%2?blue:purple,.68,2.2);
        for(let j=0;j<2;j++){const q=phase*(4+i)+j*Math.PI+i;dot(rotate([r*Math.cos(q),r*Math.sin(q),0],turn,tilt),4.8,i%2?blue:purple);}
      }
      dot([0,0,0],9,violet,.35);dot([0,0,0],5.5,purple,.95);
    }else if(index===4){
      // Sparse 3D network, bounded to two outgoing local edges per node.
      const n=mobile?52:104, stride=mobile?2:1;
      const points=Array.from({length:n},(_,i)=>{
        const p=sphere[i*stride],r=.83+.15*Math.sin(phase*3+i*1.7);
        return p.map(v=>v*r);
      });
      for(let i=0;i<n;i++){
        let linked=0;
        for(let j=i+1;j<n&&linked<2;j++){
          const p=points[i],q=points[j];
          if(Math.hypot(p[0]-q[0],p[1]-q[1],p[2]-q[2])<.49){line([p,q],violet,.65,1.5);linked++;}
        }
        dot(points[i],3.6,i%4?purple:blue,.95);
      }
    }else if(index===5){
      // Twisting 3D liquid-like particle surface (not a fluid solver).
      const n=mobile?15:25;
      const rows=[];
      for(let i=0;i<n;i++){
        const row=[];
        for(let j=0;j<n;j++){
          const x=-1.1+2.2*i/(n-1),z=-1.1+2.2*j/(n-1);
          const y=.33*Math.sin(x*3+z*2+phase*4)+.18*Math.cos(z*4-phase*3);
          const p=rotate([x,y,z],0,0,.25*Math.sin(phase*3+x));
          row.push(p);dot(p,mobile?2.6:2.5,(i+j)%4?purple:blue,.72);
        }
        rows.push(row);
        if(i%3===0)line(row,blue,.36,1.2);
      }
      for(let j=0;j<n;j+=4)line(rows.map(row=>row[j]),purple,.34,1.2);
    }else{
      // Four-arm galaxy rotating in 3D, with depth and differential spiral speed.
      const stride=mobile?3:1;
      for(let i=0;i<galaxy.length;i+=stride){
        const [r,q,z]=galaxy[i],angle=q+phase*3+Math.sin(phase*2+r)*.22;
        dot([r*Math.cos(angle),z,r*Math.sin(angle)],i%7===0?3.4:1.8,i%5?purple:blue,.48+.38*(1-r/1.5));
      }
      dot([0,0,0],8,violet,.6);
    }
    ctx.restore();ctx.globalAlpha=1;
  }
  function draw(t){
    ctx.clearRect(0,0,w,h);
    renderer(modeIndex,t);
  }
  function stop(){if(raf)cancelAnimationFrame(raf);raf=0;last=null;lastDraw=-Infinity;}
  function busy(){
    return !!main.querySelector(".classroom-focused")||
      !!document.activeElement?.matches?.("input,textarea,select,[contenteditable='true'],iframe");
  }
  function suspended(){return busy()||document.hidden||!visible;}
  function tick(now){
    if(paused||motion.matches||suspended()){sync();return;}
    if(last!==null)elapsed=(elapsed+Math.min(now-last,100))%PERIOD;
    last=now;
    if(now-lastDraw>=(mobile?55:34)){draw(elapsed);lastDraw=now;}
    raf=requestAnimationFrame(tick);
  }
  function resize(){
    const column=document.querySelector(".site-main-column");
    const rect=column?.getBoundingClientRect();
    left=rect?Math.max(0,rect.left):0;
    top=0;w=Math.max(1,window.innerWidth-left);h=Math.max(1,window.innerHeight-top);
    mobile=w<700;
    canvas.style.left=left+"px";canvas.style.top=top+"px";
    canvas.style.width=w+"px";canvas.style.height=h+"px";
    const ratio=Math.min(window.devicePixelRatio||1,mobile?1.25:1.5,Math.sqrt(1600000/(w*h)));
    canvas.width=Math.max(1,Math.floor(w*ratio));canvas.height=Math.max(1,Math.floor(h*ratio));
    ctx.setTransform(canvas.width/w,0,0,canvas.height/h,0,0);
    if(!motion.matches&&!paused&&!suspended())draw(elapsed);
  }
  function sync(){
    stop();
    controls.hidden=motion.matches;
    toggle.textContent=paused?"Resume background":"Pause background";
    toggle.setAttribute("aria-pressed",String(paused));
    const blocked=motion.matches||paused||suspended();
    canvas.hidden=blocked;
    if(!blocked){resize();raf=requestAnimationFrame(tick);}
  }
  toggle.addEventListener("click",()=>{
    paused=!paused;try{localStorage.setItem(KEY,paused?"1":"0");}catch(_){}sync();
  });
  motion.addEventListener("change",sync);
  document.addEventListener("visibilitychange",sync);
  document.addEventListener("focusin",sync);
  document.addEventListener("focusout",()=>setTimeout(sync,0));
  window.addEventListener("resize",resize,{passive:true});
  window.addEventListener("storage",event=>{if(event.key===KEY){paused=event.newValue==="1";sync();}});
  if("IntersectionObserver" in window)new IntersectionObserver(entries=>{visible=entries[0].isIntersecting;sync();}).observe(main);
  if(classroom&&"MutationObserver" in window)new MutationObserver(sync).observe(classroom,{attributes:true,attributeFilter:["class"]});
  sync();
})();
