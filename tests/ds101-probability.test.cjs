const test=require("node:test"),assert=require("node:assert/strict");
const {model,binomial,poisson}=require("../project/learning/static/learning/ds101_module06.js");
const near=(a,b,t=1e-5)=>assert.ok(Math.abs(a-b)<t,a+" != "+b);
const rows=(id,v)=>Object.fromEntries(model(id,v).rows);
test("all twelve industry examples and mathematical identities",()=>{
 assert.deepEqual(rows("purchase",{both:20}),{"Either (%)":55,"Both (%)":20,"Neither (%)":45});
 assert.equal(rows("delivery",{late:10})["Both late (%)"],1);
 near(rows("bayes",{prior:1,fpr:5})["Fraud given alert (%)"],15.3846);
 near(binomial(10,2,.1),.1937102445);
 near(Array.from({length:11},(_,k)=>binomial(10,k,.1)).reduce((a,b)=>a+b),1);
 near(poisson(0,4),Math.exp(-4));
 near(rows("normal",{k:"2"})["Accepted (%)"],95.45,.001);
 near(rows("exponential",{t:10})["Within threshold (%)"],63.2121);
 assert.equal(rows("inventory",{stock:"40"})["Expected profit (R)"],640);
 assert.equal(rows("inventory",{stock:"60"})["Expected profit (R)"],480);
 assert.equal(rows("supplier",{supplier:"B"})["Variance (days squared)"],4);
 near(rows("sampling",{n:"20"})["Standard error (percentage points)"],10.24695,.001);
 const a=model("monte",{trials:"5000",seed:17}),b=model("monte",{trials:"5000",seed:17});
 assert.deepEqual(a,b);
 assert.equal(a.chart.values.reduce((s,x)=>s+x,0),5000);
 near(Object.fromEntries(a.rows)["Exact probability (%)"],15.0268,.001);
 assert.ok(Object.fromEntries(a.rows)["Absolute error (percentage points)"]<3);
 assert.equal(rows("threshold",{threshold:"0.5",review:40,miss:500})["Total modelled cost (R)"],8600);
 assert.equal(rows("threshold",{threshold:"0.5",review:40,miss:500})["Accuracy (%)"],94);
});
test("every configuration produces finite chart data and metrics at control boundaries",()=>{
 const configs=require("../project/learning/ds101_module06_public.json").flatMap(r=>r.chunks).filter(c=>c.probability).map(c=>c.probability);
 assert.equal(configs.length,12);
 for(const d of configs){const v=Object.fromEntries(d.controls.map(c=>[c.key,c.value]));
 for(const c of d.controls)for(const value of c.options||[c.min,c.max]){
  const r=model(d.id,{...v,[c.key]:value});
  assert.ok(!JSON.stringify(r).includes("null"),d.id);
  assert.ok(r.rows.length);
  if(r.chart.values)assert.ok(r.chart.values.every(Number.isFinite));
  else assert.ok(r.chart.points.every(p=>p.every(Number.isFinite)));
 }}
});
