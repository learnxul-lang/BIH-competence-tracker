"use strict";
// Decorative 3D particle projection, sampled directly from the existing BIH SVG.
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
  const DURATION = 12000;
  const ease = t => t * t * (3 - 2 * t);
  let particles = [], width = 0, height = 0, scale = 1, cx = 0, cy = 0;
  let raf = 0, elapsed = 0, last = null, lastPaint = -Infinity;
  let paused = false, visible = true, ready = false;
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
    const rect=hero.getBoundingClientRect();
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
    draw(paused || motion.matches ? 5500 : elapsed);
  }
  function draw(ms) {
    if (!ready) return;
    ctx.clearRect(0,0,width,height);
    const t=(ms%DURATION)/1000;
    const joined=t<4 ? ease(t/4) : t<8 ? 1 : t<11 ? 1-ease((t-8)/3) : 0;
    const angle=(1-joined)*.55*Math.sin(t/12*TAU)+joined*.10*Math.sin(t/12*TAU);
    const cs=Math.cos(angle), sn=Math.sin(angle);
    const count=Math.min(particles.length,width<700?650:1350);
    const grain=Math.max(.8,scale/(width<700?150:195));
    for (let i=0;i<count;i++) {
      const p=particles[i];
      const drift=.085*Math.sin(t/12*TAU+p.phase)*(1-joined);
      const x=p.cloudX*(1-joined)+p.x*joined+drift;
      const y=p.cloudY*(1-joined)+p.y*joined+drift*.5;
      const z=p.cloudZ*(1-joined)+p.z*joined;
      const rx=x*cs+z*sn, rz=-x*sn+z*cs;
      const perspective=3.8/(3.8-rz);
      const px=cx+rx*scale*perspective, py=cy+y*scale*perspective;
      // Keep the content column and text area clear.
      const mask=width>=700 ? Math.max(0,Math.min(1,(px-width*.52)/(width*.10))) :
        Math.max(0,Math.min(1,(cy+scale*.69-py)/(scale*.19)));
      if (mask<=0) continue;
      ctx.globalAlpha=mask*(.22+.68*joined)*Math.min(1,.82+.18*perspective);
      ctx.fillStyle=p.color;
      ctx.beginPath();
      ctx.arc(px,py,grain*p.size*perspective,0,TAU);
      ctx.fill();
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
      canvas.hidden=true; toggle.hidden=true; hero.classList.remove("bih-particles-ready");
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
    toggle.addEventListener("click",()=>{paused=!paused;sync();});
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
