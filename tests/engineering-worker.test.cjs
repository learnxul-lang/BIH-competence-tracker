const test=require("node:test");
const assert=require("node:assert/strict");
const fs=require("node:fs");
const vm=require("node:vm");
const cp=require("node:child_process");
const source=fs.readFileSync("project/learning/engineering_worker.js","utf8");
async function run(language,sourceCode,cases=[],mode="query"){
  let output;
  const self={postMessage(value){output=value;}};
  vm.runInNewContext(source,{self});
  await self.onmessage({data:{id:"sample",language,source:sourceCode,cases,mode}});
  return JSON.parse(JSON.stringify(output));
}
test("JavaScript runs and tests function return values",async()=>{
  const result=await run("javascript","function add(a,b){return a+b};console.log(add(1,2));",[{name:"pass",function:"add",args:[1,2],expected:3},{name:"fail",function:"add",args:[1,2],expected:4}],"test");
  assert.equal(result.ok,true);assert.deepEqual(result.rows.map(x=>x.passed),[true,false]);
});
test("JSON validation and graph reachability",async()=>{
  assert.match((await run("json",'{"a":1}')).output,/Valid JSON/);
  assert.equal((await run("json","{invalid")).ok,false);
  const graph={nodes:["A","B","C"],links:[["A","B"],["B","C"]],from:"A",to:"C"};
  assert.match((await run("network",JSON.stringify(graph))).output,/Hops: 2/);
  graph.links.pop();
  assert.match((await run("network",JSON.stringify(graph))).output,/Unreachable/);
});
test("RISA SQLite program executes synthetic queries and blocks attaching databases",()=>{
  const context={window:{}};
  vm.runInNewContext(fs.readFileSync("project/learning/static/learning/engineering_sql.js","utf8"),context);
  const code=context.window.BIH_SQL_PROGRAM+"\n_sql_run(_risa_sql_database, 'SELECT name, score FROM students ORDER BY score DESC', 'query')\n_sql_run(_risa_sql_database, \"ATTACH DATABASE ':memory:' AS other\", 'query')\n";
  const result=cp.spawnSync("python",["-"],{input:code,encoding:"utf8",timeout:10000});
  assert.equal(result.status,0,result.stderr);
  const rows=result.stdout.trim().split("\n").filter(x=>x.startsWith("RISA_SQL_RESULT:")).map(x=>JSON.parse(x.slice("RISA_SQL_RESULT:".length)));
  assert.deepEqual(rows[0].results[0].rows,[["Cleo","94"],["Ada","82"],["Ben","65"]]);
  assert.match(rows[1].results[0].message,/not authorized/);
});
