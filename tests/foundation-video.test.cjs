const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const source = fs.readFileSync('project/learning/static/learning/foundation_video.js','utf8');
function node() {
  return {hidden:true, children:[], events:{}, focused:false,
    replaceChildren(...children){this.children=children;},
    addEventListener(name, fn){this.events[name]=fn;},
    focus(){this.focused=true;},
    click(){this.events.click?.({preventDefault(){},button:0});}};
}
function card(id) {
  const elements = Object.fromEntries(['[data-fv-player]','[data-fv-video-play]','[data-fv-video-close]','[data-fv-video-title]'].map(k=>[k,node()]));
  elements['[data-fv-video-title]'].textContent='Tutorial';
  return {dataset:{videoId:id},querySelector:k=>elements[k],slot:elements['[data-fv-player]'],play:elements['[data-fv-video-play]'],close:elements['[data-fv-video-close]']};
}
test('only selected approved player is loaded; close and switch remove frames',()=>{
  const first=card('wUSDVGivd-8'), second=card('b093aqAZiPU'),invalid=card('../bad?url=');
  const window=node(), document={querySelector:()=>({querySelectorAll:()=>[first,second,invalid]}),createElement:name=>({tagName:name})};
  vm.runInNewContext(source,{window,document});
  assert.equal(first.play.hidden,false);assert.equal(invalid.play.hidden,true);
  assert.equal(first.slot.children.length,0);assert.equal(second.slot.children.length,0);
  first.play.click();
  assert.equal(first.slot.children[0].src,'https://www.youtube-nocookie.com/embed/wUSDVGivd-8?autoplay=1&playsinline=1&rel=0');
  assert.equal(first.slot.children[0].referrerPolicy,'strict-origin');assert.equal(first.slot.hidden,false);
  assert.equal(first.slot.children[0].allowFullscreen,true);
  second.play.click();assert.equal(first.slot.children.length,0);assert.equal(first.play.hidden,false);
  assert.equal(second.slot.children.length,1);second.close.click();assert.equal(second.slot.children.length,0);
  assert.equal(second.play.focused,true);
  first.play.click();window.events.pagehide();assert.equal(first.slot.children.length,0);
});
