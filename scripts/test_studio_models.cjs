"use strict";
const assert=require("node:assert/strict");
const fs=require("node:fs");
const {calculate}=require("../project/learning/static/learning/studio_models.js");
const models=JSON.parse(fs.readFileSync(0,"utf8"));
assert.equal(models.length,50);
let checked=0;
for(const s of models){
  assert.ok(s.values.includes(s.initial));
  assert.equal(new Set(s.values).size,s.values.length);
  for(const v of s.values){
    const r=calculate(s,v);
    assert.ok(r.rows.length>0,s.title);
    assert.ok(r.rows.every(x=>x.length===2&&!/NaN|Infinity|undefined/.test(x[1])),s.title);
    assert.ok(r.bars.every(x=>Number.isFinite(x[1])&&x[1]>=0),s.title);
    assert.deepEqual(calculate(s,v),r);
    checked++;
  }
  assert.throws(()=>calculate(s,Infinity));
}
function find(title,v){const s=models.find(s=>s.title===title);assert.ok(s,title);return Object.fromEntries(calculate(s,v).rows);}
assert.equal(find("Daily customer counts",215).Mean,"160");
assert.equal(find("Filter and sum sales",200).Sum,"550");
assert.equal(find("Join multiplication",3)["Matching pairs"],"6");
assert.equal(find("Compare join results",0)["Result IDs"],"2, 3");
assert.equal(find("Running total",50)["Running totals"],"100, 300, 350");
assert.equal(find("Matrix-vector order totals",20)["Order totals"],"40, 70");
assert.equal(find("Solve production constraints",100).Tables,"30");
assert.equal(find("Solve production constraints",100).Chairs,"40");
assert.equal(find("Marginal factory cost",100)["Marginal cost (R/unit)"],"20");
assert.equal(find("Price and profit",65)["Profit (R)"],"1950");
assert.equal(find("One gradient descent update",0.1)["Updated loss"],"5.76");
assert.equal(find("Trapezoid area",4)["Energy (kWh)"],"6");
assert.equal(find("Base rate and alert precision",100)["Precision (%)"],"15.3846");
assert.equal(find("Demand uncertainty",0.5).Variance,"400");
assert.equal(find("Threshold and classified scores",0.5)["False positives"],"1");
console.log("Studio models passed:",models.length,"specifications,",checked,"input states.");
