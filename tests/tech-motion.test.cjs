const {test}=require("node:test");
const assert=require("node:assert/strict");
const {readFileSync}=require("node:fs");
const {join}=require("node:path");
const vm=require("node:vm");
const source=readFileSync(join(__dirname,"../project/users/static/js/tech-motion.js"),"utf8");
function harness({route="participant",bodyClass="bih-journey-page",stage="",width=1000,reduce=false,initialPaused=false}={}){
  let next=0,now=0,draws=0,focused=false,focusInput=false,arcs=0,clipRect=[];
  const frames=new Map(),events={},windowEvents={},settings=new Map();
  if(initialPaused)settings.set("bih-tech-paused","1");
  function classes(initial=[]){
    const s=new Set(initial);
    return {contains:n=>s.has(n),add:n=>s.add(n),toggle(n,v){if(v)s.add(n);else s.delete(n);}};
  }
  const context={globalAlpha:1,clearRect(){draws++;arcs=0;},setTransform(){},save(){},restore(){},
    translate(){},beginPath(){},rect(...args){clipRect=args;},clip(){},moveTo(x,y){assert.ok(Number.isFinite(x+y));},
    lineTo(x,y){assert.ok(Number.isFinite(x+y));},stroke(){},fill(){},
    arc(x,y,r){arcs++;assert.ok(Number.isFinite(x+y+r)&&r>0);},
    ellipse(x,y,rx,ry){assert.ok(Number.isFinite(x+y+rx+ry)&&rx>0&&ry>0);}};
  const canvas={hidden:true,dataset:{},style:{},setAttribute(k,v){this[k]=v;},getContext(){return context;}};
  const host={tagName:"HEADER",dataset:{},classList:classes(),prepend(c){this.canvas=c;},
    getBoundingClientRect(){return {width,height:140};}};
  const body={dataset:{},classList:classes(bodyClass?[bodyClass]:[]),prepend(c){this.canvas=c;},
    getBoundingClientRect(){return {width,height:800};}};
  const classroom=stage?{dataset:{classroomStage:stage}}:null;
  const main={querySelector(s){if(s==="[data-classroom]")return classroom;if(s===".classroom-focused")return focused?classroom:null;return host;}};
  const toggle={textContent:"",setAttribute(k,v){this[k]=v;},addEventListener(k,fn){events[k]=fn;}};
  const controls={hidden:true,querySelector(){return toggle;}};
  const motion={matches:reduce,addEventListener(k,fn){events.motion=fn;}};
  const document={currentScript:{dataset:{techRoute:route}},body,hidden:false,
    activeElement:{matches(){return focusInput;}},getElementById(){return main;},
    querySelector(s){return s===".site-main-column"?null:controls;},createElement(){return canvas;},addEventListener(k,fn){events[k]=fn;}};
  class IntersectionObserver{constructor(fn){events.intersection=fn;}observe(){}}
  class MutationObserver{constructor(fn){events.mutation=fn;}observe(){}}
  const window={innerWidth:width,innerHeight:800,devicePixelRatio:2,IntersectionObserver,MutationObserver,
    addEventListener(k,fn){windowEvents[k]=fn;}};
  const sandbox={document,window,IntersectionObserver,MutationObserver,matchMedia:()=>motion,
    localStorage:{getItem:k=>settings.get(k)||null,setItem:(k,v)=>settings.set(k,v)},
    requestAnimationFrame(fn){frames.set(++next,fn);return next;},cancelAnimationFrame(id){frames.delete(id);},
    setTimeout(fn){fn();}};
  vm.runInNewContext(source,sandbox);
  return {host,body,controls,canvas,toggle,frames,events,windowEvents,settings,motion,document,
    draws:()=>draws,arcs:()=>arcs,clip:()=>clipRect,focus(v){focused=v;events.mutation?.();},type(v){focusInput=v;events.focusin?.();},
    advance(ms=100){for(let i=0;i<ms;i+=100){now+=100;const f=[...frames.values()];frames.clear();f.forEach(fn=>fn(now));}}};
}
const assignments=[
  ["login","bih-login-page","","digital-globe"],
  ["register","bih-registration-page","","neural-network-3d"],
  ["login","bih-status-page","","quantum-orbitals"],
  ["password_reset","","","digital-globe"],
  ["participant","bih-journey-page","","infinity-loop"],
  ["content_list","bih-roadmap-page","","galaxy-vortex"],
  ["foundation_v3","bih-classroom-page","learn","liquid-wave"],
  ["foundation_v3","bih-classroom-page","lab","geometric-core"],
  ["lesson","bih-classroom-page","","liquid-wave"],
  ["engineering_studio","bih-engineering-page","","geometric-core"],
  ["python_studio","bih-engineering-page","","geometric-core"],
  ["my_submissions","bih-competence-page","","quantum-orbitals"],
  ["grade_results","bih-competence-page","","quantum-orbitals"],
  ["admin_dashboard","","","geometric-core"],
  ["grading_inbox","","","neural-network-3d"],
  ["workspace","","","quantum-orbitals"],
  ["saved_lessons","","","galaxy-vortex"]
];
test("each page retains one assigned mode through multiple animation periods",()=>{
  // Run each of the seven distinct renderers through the old switching interval and loop boundary.
  const seen=new Set();
  for(const [route,bodyClass,stage,mode] of assignments){
    const h=harness({route,bodyClass,stage,width:1000});
    assert.equal(h.body.dataset.techMode,mode,route);
    assert.equal(h.canvas["aria-hidden"],"true");
    assert.equal(h.canvas.dataset.techCoverage,"75");
    assert.deepEqual(h.clip(),[250,0,750,800]);
    assert.equal(h.canvas.dataset.techNext,undefined);
    if(!seen.has(mode)){
      seen.add(mode);h.advance(100);
      for(let j=0;j<8;j++){
        h.advance(6000);
        assert.equal(h.body.dataset.techMode,mode,route);
        assert.equal(h.canvas.dataset.techNext,undefined);
      }
      assert.ok(h.draws()>1);
    }
  }
  assert.equal(seen.size,7);
});
test("all assigned modes preserve viewport clipping and mobile geometry limits",()=>{
  for(const [route,bodyClass,stage,mode] of assignments){
    const h=harness({route,bodyClass,stage,width:390});
    assert.equal(h.body.dataset.techMode,mode,route);
    assert.equal(h.canvas.hidden,false);
    assert.deepEqual(h.clip(),[0,0,390,600]);
    assert.ok(h.canvas.width*h.canvas.height<=1600000);
    h.advance(100);assert.ok(h.draws()>0);
    if(mode==="liquid-wave")assert.ok(h.arcs()<=225);
    if(mode==="galaxy-vortex")assert.ok(h.arcs()<=241);
  }
  for(const route of ["home",""]){const h=harness({route});assert.equal(h.frames.size,0);assert.equal(h.controls.hidden,true);}
});
test("pausing persists, typing and focus mode suspend motion, and reduced motion disables canvas",()=>{
  const h=harness({route:"foundation_v3",bodyClass:"bih-classroom-page",stage:"lab"});
  assert.equal(h.frames.size,1);
  h.type(true);assert.equal(h.frames.size,0);assert.equal(h.canvas.hidden,true);
  h.type(false);assert.equal(h.frames.size,1);
  h.focus(true);assert.equal(h.frames.size,0);h.focus(false);assert.equal(h.frames.size,1);
  h.events.intersection([{isIntersecting:false}]);assert.equal(h.frames.size,0);
  h.events.intersection([{isIntersecting:true}]);assert.equal(h.frames.size,1);
  h.events.click();assert.equal(h.canvas.hidden,true);assert.equal(h.frames.size,0);
  assert.equal(h.settings.get("bih-tech-paused"),"1");assert.equal(h.toggle["aria-pressed"],"true");
  h.windowEvents.storage({key:"bih-tech-paused",newValue:"0"});assert.equal(h.frames.size,1);
  h.document.hidden=true;h.events.visibilitychange();assert.equal(h.frames.size,0);
  h.document.hidden=false;h.events.visibilitychange();assert.equal(h.frames.size,1);
  h.motion.matches=true;h.events.motion();assert.equal(h.frames.size,0);assert.equal(h.canvas.hidden,true);
  const reduced=harness({reduce:true});assert.equal(reduced.controls.hidden,true);assert.equal(reduced.frames.size,0);
  const paused=harness({initialPaused:true});assert.equal(paused.canvas.hidden,true);assert.equal(paused.frames.size,0);
});
