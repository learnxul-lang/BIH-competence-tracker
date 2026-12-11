const {test}=require("node:test");
const assert=require("node:assert/strict");
const {readFileSync}=require("node:fs");
const vm=require("node:vm");
const {join}=require("node:path");
const source=readFileSync(join(__dirname,"../project/users/static/js/bih-particles.js"),"utf8");

function harness(width=900,reduced=false){
  let now=0, id=0, calls={}, radii=[], classes=new Set(), frames=new Map(), callbacks={};
  const record=name=>{calls[name]=(calls[name]||0)+1;};
  const ctx={clearRect(){calls={};radii=[];},setTransform(){},beginPath(){},closePath(){},
    moveTo(){},lineTo(){},stroke(){record("stroke");},fill(){record("fill");},
    fillRect(){record("rect");},arc(x,y,r){assert.ok(Number.isFinite(x+y+r)&&r>0);radii.push(r);record("arc");},
    createLinearGradient(){record("gradient");return {addColorStop(){}};}};
  const canvas={hidden:true,getContext(){return ctx;}};
  const logo={complete:true,naturalWidth:330,offsetTop:20,offsetHeight:123,
    getBoundingClientRect(){return {top:20,height:123};}};
  const toggle={hidden:true,textContent:"",addEventListener(event,fn){callbacks[event]=fn;}};
  const hero={querySelector(s){return s.includes("particles")?canvas:s.includes("logo")?logo:toggle;},
    classList:{add(...names){names.forEach(n=>classes.add(n));},remove(...names){names.forEach(n=>classes.delete(n));},toggle(n,v){v?classes.add(n):classes.delete(n);}},
    getBoundingClientRect(){return {width,height:310,top:0};}};
  const motion={matches:reduced,addEventListener(event,fn){callbacks.motion=fn;}};
  const pixels=new Uint8ClampedArray(330*363*4);
  // Synthetic colored silhouette sufficient to exercise the renderer, not a visual comparison.
  for(let y=50;y<310;y++)for(let x=50;x<280;x++){
    const i=(y*330+x)*4;pixels[i]=x<120?113:78;pixels[i+1]=25;pixels[i+2]=x<120?234:78;pixels[i+3]=255;
  }
  const document={hidden:false,querySelector(){return hero;},createElement(){return {getContext(){return {drawImage(){},getImageData(){return {data:pixels};}};}};},addEventListener(event,fn){callbacks[event]=fn;}};
  const sandbox={document,matchMedia:()=>motion,devicePixelRatio:1,window:{addEventListener(){}},
    requestAnimationFrame(fn){frames.set(++id,fn);return id;},cancelAnimationFrame(key){frames.delete(key);},
    IntersectionObserver:class {constructor(fn){callbacks.intersection=fn;}observe(){}}
  };
  sandbox.window.IntersectionObserver=sandbox.IntersectionObserver;
  vm.runInNewContext(source,sandbox);
  return {canvas,toggle,motion,document,classes,frames,callbacks,
    advance(ms){for(let step=0;step<ms;step+=100){now+=100;const current=[...frames.values()];frames.clear();current.forEach(fn=>fn(now));}},
    snapshot(){return {calls:{...calls},maxRadius:Math.max(0,...radii)};}};
}
test("all six modes alternate, render finite geometry and restart after 30 seconds",()=>{
  const h=harness();assert.equal(h.canvas.hidden,false);assert.ok(h.classes.has("bih-particles-wide"));
  h.advance(2600);const orbit=h.snapshot();assert.ok(orbit.calls.arc>0);assert.equal(orbit.calls.stroke,undefined);
  h.advance(5000);assert.ok(h.snapshot().calls.stroke>0);
  h.advance(5000);assert.ok(h.snapshot().calls.rect>0);
  h.advance(5000);assert.ok(h.snapshot().calls.gradient>0);
  h.advance(5000);assert.ok(h.snapshot().maxRadius>orbit.maxRadius);
  h.advance(3500);assert.ok(h.snapshot().calls.stroke>0);
  h.advance(6500);assert.ok(h.snapshot().calls.arc>0);assert.equal(h.snapshot().calls.stroke,undefined);
});
test("mobile particle budget, pause, offscreen suspension and reduced motion",()=>{
  const h=harness(390);h.advance(2600);
  assert.ok(!h.classes.has("bih-particles-wide"));assert.ok(h.snapshot().calls.arc<=550);
  h.callbacks.click();assert.equal(h.toggle.textContent,"Resume animation");assert.equal(h.frames.size,0);
  const paused=h.snapshot();h.advance(3000);assert.deepEqual(h.snapshot(),paused);
  h.callbacks.click();assert.equal(h.toggle.textContent,"Pause animation");assert.equal(h.frames.size,1);
  h.callbacks.intersection([{isIntersecting:false}]);assert.equal(h.frames.size,0);
  h.callbacks.intersection([{isIntersecting:true}]);assert.equal(h.frames.size,1);
  h.document.hidden=true;h.callbacks.visibilitychange();assert.equal(h.frames.size,0);
  h.document.hidden=false;h.callbacks.visibilitychange();assert.equal(h.frames.size,1);
  h.motion.matches=true;h.callbacks.motion();assert.equal(h.frames.size,0);assert.equal(h.canvas.hidden,true);assert.equal(h.toggle.hidden,true);
  const reduced=harness(900,true);assert.equal(reduced.canvas.hidden,true);assert.equal(reduced.frames.size,0);
});
