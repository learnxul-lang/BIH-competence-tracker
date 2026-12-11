const test=require("node:test");
const assert=require("node:assert/strict");
const {spawnSync}=require("node:child_process");
const {program,parse}=require("../project/learning/static/learning/mastery_trace.js");
function run(code){
  // Execute only fixed repository-authored fixtures in CI, never user code.
  const result=spawnSync("python",["-I","-c",program(code)],{encoding:"utf8",timeout:10000});
  assert.equal(result.status,0,result.stderr);
  const parsed=parse(result.stdout);assert.ok(parsed,result.stdout);
  return parsed;
}
test("real trace records changing values and actual output for modified inputs",()=>{
  const a=run("total=0\nfor x in [2,3]:\n    total += x\nprint(total)");
  const b=run("total=0\nfor x in [4,8]:\n    total += x\nprint(total)");
  assert.equal(a.output,"5");assert.equal(b.output,"12");
  assert.ok(a.rows.some(x=>x.values.total==="2"));
  assert.ok(b.rows.some(x=>x.values.total==="12"));
  assert.ok(a.rows.filter(x=>x.line===3).length>=2);
});
test("trace records exceptions and enforces row and input budgets",()=>{
  const a=run("x=0\nprint(1/x)");
  assert.match(a.output,/ZeroDivisionError/);
  assert.ok(a.rows.some(x=>x.event==="exception"));
  const b=run("for i in range(200):\n    x=i+1\nprint(x)");
  assert.ok(b.rows.length<=60);
  assert.throws(()=>program("x".repeat(12001)));
  assert.equal(parse("__BIH_TRACE_REPORT__:"+JSON.stringify([{line:1,event:"bad",code:"",values:{}}])),null);
});
