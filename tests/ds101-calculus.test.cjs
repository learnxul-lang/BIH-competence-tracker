const test=require("node:test"),assert=require("node:assert/strict");
const rows=require("../project/learning/ds101_module05_public.json");
const demos=Object.fromEntries(rows.flatMap(r=>r.chunks.filter(c=>c.calculus).map(c=>[c.calculus.id,c.calculus])));
const metric=(d,i,j)=>demos[d].states[i].metrics[j][1];
test("scenario counts and numerical contracts",()=>{
 assert.equal(Object.keys(demos).length,14);
 for(const d of Object.values(demos))for(const s of d.states){assert.ok(s.metrics.length);assert.ok(s.series.length);for(const a of s.series)for(const p of a.points)assert.ok(p.every(Number.isFinite));}
 assert.equal(metric("pricing",3,1),5000);
 assert.equal(metric("continuity",2,0),0);
 assert.equal(metric("marginal",2,1),20);
 assert.equal(metric("partial",1,1),3.3);
 assert.equal(metric("chain",2,2),-8);
 assert.equal(metric("outlier",3,1),34);
 assert.ok(metric("logloss",3,0)<metric("logloss",1,0));
 assert.ok(metric("descent",1,1)<25);
 assert.ok(metric("descent",3,1)>25);
 assert.ok(metric("training",4,2)<metric("training",0,2));
 assert.equal(metric("profit",3,0),65);
 assert.equal(metric("profit",3,1),1950);
 assert.equal(metric("allocation",2,2),2200);
 assert.equal(metric("energy",3,0),16);
 assert.ok(metric("trapezoid",4,2)<metric("trapezoid",0,2));
});