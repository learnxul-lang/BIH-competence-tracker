const test=require("node:test");
const assert=require("node:assert/strict");
const fs=require("node:fs");
const vm=require("node:vm");
const source=fs.readFileSync("project/learning/static/learning/mastery.js","utf8");
test("prepared cases switch independently, conceal previous output and expose active state",()=>{
  const tabs={hidden:true};
  const cases=[0,1].map(()=>({hidden:false,detail:{open:true},querySelectorAll(){return [this.detail];}}));
  const buttons=[0,1].map(()=>({attrs:{},addEventListener(k,fn){this.click=fn;},setAttribute(k,v){this.attrs[k]=v;}}));
  const root={querySelector:()=>tabs,querySelectorAll:s=>s==="[data-mastery-case]"?buttons:cases};
  vm.runInNewContext(source,{document:{querySelectorAll:()=>[root]}});
  assert.equal(tabs.hidden,false);assert.equal(cases[0].hidden,false);assert.equal(cases[1].hidden,true);
  assert.equal(buttons[0].attrs["aria-pressed"],"true");
  cases[0].detail.open=true;buttons[1].click();
  assert.equal(cases[0].hidden,true);assert.equal(cases[0].detail.open,false);
  assert.equal(cases[1].hidden,false);assert.equal(buttons[1].attrs["aria-pressed"],"true");
});
