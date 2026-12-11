"use strict";
// Alternating innovation loop: six projected 3D styles sampled from the existing BIH SVG.
// No network dependencies or GPU-specific APIs.
(() => {
  const hero = document.querySelector("[data-bih-particle-hero]");
  if (!hero) return;
  const canvas = hero.querySelector("[data-bih-particles]");
  const logo = hero.querySelector(".bih-hero-logo");
  const toggle = hero.querySelector("[data-bih-motion]");
  const motion = matchMedia("(prefers-reduced-motion: reduce)");
  const ctx = canvas.getContext("2d", {alpha: true});
  if (!ctx || !logo || !toggle) return;
  const TAU = 2 * Math.PI;
  const DURATION = 30000;
  const ease = t => t * t * (3 - 2 * t);
  let particles = [], width = 0, height = 0, scale = 1, cx = 0, cy = 0;
  let raf = 0, elapsed = 0, last = null, lastPaint = -Infinity;
  let paused = false, visible = true, ready = false;
  const MOTION_KEY = "bih-tech-paused";
  try { paused = localStorage.getItem(MOTION_KEY) === "1"; } catch (_) {}
  if (paused) elapsed = 12000;
  let seed = 5621;
  function random() {
    seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0;
    return seed / 4294967296;
  }
  function sampleLogo() {
    const sample = document.createElement("canvas");
    sample.width = 330; sample.height = 363;
    const source = sample.getContext("2d", {willReadFrequently: true});
    if (!source) return [];
    source.drawImage(logo, 0, 0, sample.width, sample.height);
    const pixels = source.getImageData(0, 0, sample.width, sample.height).data;
    const result = [];
    for (let y=3; y<363; y+=6) for (let x=3; x<330; x+=6) {
      const sx = Math.min(329, Math.floor(x + (random()-.5)*4));
      const sy = Math.min(362, Math.floor(y + (random()-.5)*4));
      const i = (sy*330+sx)*4;
      if (pixels[i+3] < 210) continue;
      const a = random()*TAU, elevation = random()*2-1;
      const radius = .65 + .75*random();
      const horizontal = Math.sqrt(1-elevation*elevation);
      result.push({
        x:(sx-165)/363, y:(sy-181.5)/363, z:(random()-.5)*.075,
        cloudX:Math.cos(a)*horizontal*radius,
        cloudY:Math.sin(a)*horizontal*radius,
        cloudZ:elevation*radius,
        color:"rgb("+pixels[i]+","+pixels[i+1]+","+pixels[i+2]+")",
        phase:random()*TAU, size:.7+random()*.65
      });
    }
    // Shuffle to preserve the silhouette when a smaller mobile subset is rendered.
    for (let i=result.length-1;i>0;i--) {
      const j=Math.floor(random()*(i+1));
      [result[i],result[j]]=[result[j],result[i]];
    }
    return result;
  }
  function resize() {
    if (!ready) return;
    let rect=hero.getBoundingClientRect();
    hero.classList.toggle('bih-particles-wide', rect.width>=700 && !motion.matches);
    rect=hero.getBoundingClientRect();
    width=Math.max(1,rect.width); height=Math.max(1,rect.height);
    const ratio=Math.min(devicePixelRatio||1,1.75);
    canvas.width=Math.round(width*ratio); canvas.height=Math.round(height*ratio);
    ctx.setTransform(ratio,0,0,ratio,0,0);
    const wide=width>=700;
    scale=wide ? Math.min(width*.33,height*.83,275) : Math.min(width*.44,132);
    cx=wide ? width*.78 : width*.5;
    cy=wide ? height*.49 : logo.offsetTop + logo.offsetHeight/2;
    // The mobile logo slot is measured relative to the positioned hero.
    if (!wide) {
      const mark=logo.getBoundingClientRect();
      cy=mark.top-rect.top+mark.height/2;
    }
    draw(elapsed);
  }
  // Six five-second modes. Adjacent styles crossfade in the same particle field.
  // The last hologram releases its particles back into the orbital cloud.
  const MODES = ["orbital", "network", "voxel", "scan", "liquid", "wireframe"];
  const clamp = x => Math.max(0,Math.min(1,x));
  function phaseWeights(t) {
    const phase=t/5;
    const current=Math.floor(phase)%MODES.length;
    const local=phase-Math.floor(phase);
    const weights=Array(MODES.length).fill(0);
    // Blend for the last second of each phase; wrap seamlessly at 30 seconds.
    const blend=ease(clamp((local-.8)/.2));
    weights[current]=1-blend;
    weights[(current+1)%MODES.length]=blend;
    return weights;
  }
  function assembly(t) {
    if(t<5) return .10+.30*ease(t/5);
    if(t<10) return .40+.60*ease((t-5)/5);
    if(t<20) return 1;
    if(t<25) return 1-.20*Math.sin(Math.PI*(t-20)/5)**2;
    if(t<27) return 1;
    return 1-.90*ease((t-27)/3);
  }
  function draw(ms) {
    if (!ready) return;
    ctx.clearRect(0,0,width,height);
    const t=((ms%DURATION)+DURATION)%DURATION/1000;
    const [orbital,network,voxel,scan,liquid,wireframe]=phaseWeights(t);
    const joined=assembly(t), cycle=t/30*TAU;
    const angle=.15*Math.sin(cycle)+.50*wireframe*Math.sin(cycle*3);
    const cs=Math.cos(angle), sn=Math.sin(angle);
    const wide=width>=700;
    const count=Math.min(particles.length,wide?1200:550);
    const grain=Math.max(.8,scale/(wide?195:150));
    const positions=[];
    const maskAt=(px,py)=>wide ? clamp((px-width*.52)/(width*.10)) :
      clamp((cy+scale*.69-py)/(scale*.19));
    const orbitAngle=cycle*2, oc=Math.cos(orbitAngle), os=Math.sin(orbitAngle);
    const scanY=-.60+1.20*ease(clamp((t-15)/5));
    for (let i=0;i<count;i++) {
      const p=particles[i];
      const drift=.075*Math.sin(cycle+p.phase)*(1-joined);
      const flow=liquid*.065*Math.sin(p.y*19+cycle*4+p.phase);
      const cloudX=p.cloudX*oc-p.cloudZ*os, cloudZ=p.cloudX*os+p.cloudZ*oc;
      const x=cloudX*(1-joined)+p.x*joined+drift+flow;
      const y=p.cloudY*(1-joined)+p.y*joined+drift*.5+
        liquid*.045*Math.cos(p.x*18+cycle*4);
      const z=cloudZ*(1-joined)+p.z*joined+liquid*.09*Math.sin(p.phase+cycle*3);
      const rx=x*cs+z*sn, rz=-x*sn+z*cs;
      const k=3.8/(3.8-rz);
      const px=cx+rx*scale*k, py=cy+y*scale*k;
      positions.push({p,x:px,y:py,k,mask:maskAt(px,py)});
    }
    // Bounded spatial grid: at most two nearby links per sampled point.
    // No all-pairs searches; mobile uses fewer nodes and a fixed edge budget.
    function links(weight,mesh) {
      if(weight<=.001) return;
      const distance=mesh?Math.max(7,scale*.065):Math.max(12,scale*.13);
      const cells=new Map(), stride=wide?2:3;
      let remaining=wide?420:150;
      ctx.lineWidth=mesh?.8:.65;
      ctx.strokeStyle=mesh?"#5530cb":"#7356bc";
      for(let i=0;i<positions.length && remaining>0;i+=stride) {
        const a=positions[i];
        if(a.mask<=.06) continue;
        const ix=Math.floor(a.x/distance), iy=Math.floor(a.y/distance);
        let added=0;
        for(let dx=-1;dx<=1&&added<2;dx++) for(let dy=-1;dy<=1&&added<2;dy++){
          const neighbors=cells.get((ix+dx)+":"+(iy+dy))||[];
          for(const b of neighbors){
            if(added>=2||remaining<=0) break;
            const d=Math.hypot(a.x-b.x,a.y-b.y);
            if(d>distance||d<1) continue;
            ctx.globalAlpha=weight*Math.min(a.mask,b.mask)*(mesh?.48:.34)*(1-d/distance*.65);
            ctx.beginPath();ctx.moveTo(a.x,a.y);ctx.lineTo(b.x,b.y);ctx.stroke();
            added++;remaining--;
          }
        }
        const key=ix+":"+iy, bucket=cells.get(key)||[];
        if(bucket.length<8){bucket.push(a);cells.set(key,bucket);}
      }
    }
    links(network,false);links(wireframe,true);
    for(const a of positions) {
      if(a.mask<=0) continue;
      const {p,x,y,k,mask}=a, radius=grain*p.size*k;
      const base=mask*(.28+.62*joined)*Math.min(1,.82+.18*k);
      const dot=orbital+network+scan+wireframe;
      if(dot>.001){
        const scanGlow=clamp(1-Math.abs(p.y-scanY)/.08);
        ctx.globalAlpha=base*dot*(1-scan*.72*(p.y>scanY?1:0));
        ctx.fillStyle=scan*scanGlow>.3?"#9a6aff":wireframe>.5?"#6332cc":p.color;
        ctx.beginPath();
        ctx.arc(x,y,radius*(1-.35*wireframe+.35*scan*scanGlow),0,TAU);
        ctx.fill();
      }
      if(voxel>.001){
        const q=radius*1.45, h=q*.42;
        ctx.globalAlpha=base*voxel;
        ctx.fillStyle=p.color;ctx.fillRect(x-q/2,y-q/2,q,q);
        ctx.fillStyle="#bfb1ed";ctx.beginPath();
        ctx.moveTo(x-q/2,y-q/2);ctx.lineTo(x-q/2+h,y-q/2-h);
        ctx.lineTo(x+q/2+h,y-q/2-h);ctx.lineTo(x+q/2,y-q/2);ctx.closePath();ctx.fill();
        ctx.fillStyle="#382569";ctx.beginPath();
        ctx.moveTo(x+q/2,y-q/2);ctx.lineTo(x+q/2+h,y-q/2-h);
        ctx.lineTo(x+q/2+h,y+q/2-h);ctx.lineTo(x+q/2,y+q/2);ctx.closePath();ctx.fill();
      }
      if(liquid>.001){
        // Overlapping translucent droplets approximate fluid merging without a solver.
        ctx.globalAlpha=base*liquid*.52;ctx.fillStyle=p.color;
        ctx.beginPath();ctx.arc(x,y,radius*(2.15+.38*Math.sin(cycle*4+p.phase)),0,TAU);ctx.fill();
      }
    }
    if(scan>.001){
      const sy=cy+scanY*scale;
      const x0=Math.max(wide?width*.62:0,cx-scale*.55), x1=Math.min(width,cx+scale*.55);
      const mask=maskAt(cx,sy);
      if(x1>x0&&mask>0){
        ctx.globalAlpha=scan*mask*.65;
        const glow=ctx.createLinearGradient(0,sy-7,0,sy+7);
        glow.addColorStop(0,"#9467ff00");glow.addColorStop(.5,"#9467ff66");glow.addColorStop(1,"#9467ff00");
        ctx.fillStyle=glow;ctx.fillRect(x0,sy-7,x1-x0,14);
        ctx.fillStyle="#9467ff";ctx.fillRect(x0,sy,x1-x0,1);
      }
    }
    ctx.globalAlpha=1;
  }
  function stop() {
    if (raf) cancelAnimationFrame(raf);
    raf=0; last=null; lastPaint=-Infinity;
  }
  function tick(now) {
    if (paused || motion.matches || document.hidden || !visible) {stop();return;}
    if (last!==null) elapsed=(elapsed+Math.min(now-last,100))%DURATION;
    last=now;
    if (now-lastPaint>=32) {draw(elapsed);lastPaint=now;}
    raf=requestAnimationFrame(tick);
  }
  function sync() {
    stop();
    if (!ready) return;
    if (motion.matches) {
      canvas.hidden=true; toggle.hidden=true; hero.classList.remove("bih-particles-ready","bih-particles-wide");
      return;
    }
    hero.classList.add("bih-particles-ready");
    canvas.hidden=false; toggle.hidden=false;
    toggle.textContent=paused?"Resume animation":"Pause animation";
    resize();
    if (!paused && !document.hidden && visible) raf=requestAnimationFrame(tick);
  }
  function init() {
    if (ready || !logo.naturalWidth) return;
    try { particles=sampleLogo(); } catch (_) { return; }
    if (!particles.length) return;
    ready=true;
    toggle.addEventListener("click",()=>{
      paused=!paused;
      try { localStorage.setItem(MOTION_KEY,paused?"1":"0"); } catch (_) {}
      sync();
    });
    window.addEventListener("storage",event=>{
      if(event.key===MOTION_KEY){paused=event.newValue==="1";sync();}
    });
    motion.addEventListener("change",sync);
    document.addEventListener("visibilitychange",sync);
    window.addEventListener("resize",resize,{passive:true});
    if ("ResizeObserver" in window) new ResizeObserver(resize).observe(hero);
    if ("IntersectionObserver" in window) new IntersectionObserver(entries=>{
      visible=entries[0].isIntersecting;
      sync();
    }).observe(hero);
    sync();
  }
  if (logo.complete) init(); else logo.addEventListener("load",init,{once:true});
})();
