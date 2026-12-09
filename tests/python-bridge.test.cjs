const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
const cp = require("node:child_process");

test("RISA-adapted bridge creates parseable bounded module and fallback workers", async () => {
  const bridge = fs.readFileSync("project/learning/python_bridge.js","utf8");
  for (const preferCompatibility of [false,true]) {
    const blobs = [];
    const listeners = {};
    const parent = { postMessage() {} };
    const context = {
      parent, window: {}, location:{href:"https://tracker.example/learning/python/frame/"},
      URL: class extends URL { static createObjectURL(blob) { blobs.push(blob); return "blob:test"; } static revokeObjectURL() {} },
      Blob, Worker: class { terminate() {} }, setTimeout(){return 1;}, clearTimeout(){},
      addEventListener(name,fn){listeners[name]=fn;}
    };
    vm.runInNewContext(bridge,context);
    listeners.message({source:{},origin:"https://tracker.example",data:{type:"warmup"}});
    assert.equal(blobs.length,0);
    listeners.message({source:parent,origin:"https://evil.example",data:{type:"warmup"}});
    assert.equal(blobs.length,0);
    listeners.message({source:parent,origin:"https://tracker.example",data:{type:"warmup",preferCompatibility}});
    assert.equal(blobs.length,1);
    const worker = await blobs[0].text();
    assert.match(worker,/runtime\.runPythonAsync/);
    assert.match(worker,/requestLine/);
    assert.match(worker,/20000/);
    assert.match(worker,preferCompatibility?/v0\.29\.4/:/v314\.0\.8/);
    const checked = cp.spawnSync(process.execPath,["--input-type",preferCompatibility?"commonjs":"module","--check"],{input:worker,encoding:"utf8"});
    assert.equal(checked.status,0,checked.stderr);
  }
});
