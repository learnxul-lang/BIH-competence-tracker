const test=require("node:test"),assert=require("node:assert/strict");
const {model}=require("../project/learning/static/learning/ds101_module04.js");
test("all default industry demonstrations",()=>{
 assert.deepEqual(model("distance",{x:3,y:4}).rows,[["Straight-line distance (km)",5]]);
 assert.equal(model("recommend",{action:4,comedy:1}).rows[0][0],"Action Adventure");
 assert.equal(model("recommend",{action:1,comedy:4}).rows[0][0],"Comedy Night");
 assert.deepEqual(model("revenue",{price:350}).r,[6850,6200]);
 assert.deepEqual(model("materials",{tables:10,chairs:20}).r,[[40,10,60],[35,15,15]]);
 assert.equal(model("transform",{mode:"Rotation",angle:90}).rows[1][1],1);
 assert.equal(model("transform",{mode:"Scaling",scale:2}).rows[1][1],2);
 assert.equal(model("transform",{mode:"Shearing",shear:1.5}).rows[1][1],1);
 assert.deepEqual(model("factory",{wood:100,slots:70}).rows,[["Tables",30],["Chairs",40],["Full resource use","Feasible"]]);
 assert.equal(model("factory",{wood:40,slots:70}).feasible,false);
 assert.equal(model("rank",{mode:"Dependent"}).rows[1][1],1);
 assert.equal(model("rank",{mode:"Independent"}).rows[1][1],2);
 assert.equal(model("regression",{slope:1.5}).rows[2][1],.167);
 assert.equal(model("retention",{initial:100,month:2}).active,70);
 assert.deepEqual(model("pca",{k:1}).reconstructed,[[-1.5,-1.5],[-1.5,-1.5],[1.5,1.5],[1.5,1.5]]);
 assert.equal(model("svd",{k:1}).rows[1][1],94.1);
 assert.equal(model("svd",{k:2}).reconstructed[2][2],2);
});
test("every configured control boundary produces finite output",()=>{
 const lessons=require("../project/learning/ds101_module04_public.json");
 const configs=lessons.flatMap(l=>l.chunks).filter(c=>c.linear).map(c=>c.linear);
 assert.equal(configs.length,11);
 for(const d of configs){
  const values=Object.fromEntries(d.controls.map(c=>[c.key,c.value]));
  for(const c of d.controls)for(const value of c.options||[c.min,c.max]){
   const r=model(d.id,{...values,[c.key]:value});
   assert.ok(r.rows.length);
   assert.ok(!JSON.stringify(r).includes("null"),d.id);
  }
 }
});
