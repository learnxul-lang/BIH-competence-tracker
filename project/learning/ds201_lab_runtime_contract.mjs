/**
 * Optional deterministic adapter + real Pyodide WASM contract.
 * Usage: node project/learning/ds201_lab_runtime_contract.mjs /path/to/pyodide/full
 * Requires local v0.29.4 distribution and package wheels, no browser emulation claims.
 * Real Chromium isolation and end-to-end form submission are tested separately.
 */
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { execFileSync } from "node:child_process";
import vm from "node:vm";

const here = dirname(fileURLToPath(import.meta.url));
const pyodideDir = resolve(process.argv[2] || ".");
const { loadPyodide } = await import(pathToFileURL(resolve(pyodideDir, "pyodide.mjs")));
const python = await loadPyodide({ indexURL: pyodideDir + "/" });
assert.equal(python.version, "0.29.4");
const specs = JSON.parse(execFileSync(process.env.PYTHON || "python", ["-c",
  "import json; from learning.ds201_lab_pilot import lab_snapshots,fixture_source; print(json.dumps([{**s,'source':fixture_source(s)} for s in lab_snapshots().values()]))"
], { cwd: dirname(here), encoding: "utf8" }));
const adapter = readFileSync(resolve(here, "static/learning/python_studio.js"), "utf8");

function capture(spec, action, source) {
  const calls = [];
  const element = () => ({
    textContent: "", children: [], events: {}, style: {}, classList: { add() {} },
    addEventListener(k, f) { this.events[k] = f; },
    replaceChildren() { this.children = []; },
    appendChild(child) { this.children.push(child); },
    append(child) { this.children.push(child); },
    setAttribute(k, v) { this[k] = v; },
    remove() {}, focus() {}
  });
  const editor = { ...element(), value: source };
  const nodes = Object.fromEntries(["output", "status", "results", "frame-slot", "input-row",
    "input", "run", "test", "install", "send", "stop", "plot", "plot-output"].map(k => [
      "[data-python-" + k + "]", element()
    ]));
  const root = { ...element(), dataset: {
    target: "editor", cases: "cases", pythonFixture: "fixture", frame: "/learning/python/frame/"
  }, querySelector: k => nodes[k] || null, hasAttribute: () => false };
  const window = element();
  const frame = { ...element(), contentWindow: { postMessage(data) { calls.push(data); } } };
  const document = {
    getElementById: id => ({editor, cases: {textContent: JSON.stringify(spec.cases)},
                           fixture: {textContent: JSON.stringify(spec.source)}}[id]),
    querySelectorAll: () => [root],
    createElement: tag => tag === "iframe" ? frame : element()
  };
  vm.runInNewContext(adapter, {
    document, window, crypto: {randomUUID: () => "contract-run"}, setInterval: () => 1,
    setTimeout: () => 2, clearInterval() {}, clearTimeout() {}, URL, Blob, Uint8Array, DataView, atob
  });
  nodes["[data-python-" + action + "]"].events.click();
  assert.equal(frame.sandbox, "allow-scripts");
  window.events.message({source: frame.contentWindow, origin: "https://not-the-frame.invalid", data: {type:"runtime-ready"}});
  assert.equal(calls.length, 0);
  window.events.message({source: frame.contentWindow, origin: "null", data: {type:"runtime-ready"}});
  const job = calls.find(c => c.type === "run");
  assert.ok(job, "adapter must send execution command");
  return {job, nodes, deliver(output) {
    window.events.message({source: frame.contentWindow, origin: "null",
                           data: {type: "result", id: job.id, output}});
  }};
}

async function execute(code) {
  const lines = [];
  python.setStdout({ batched: s => lines.push(s) });
  python.setStderr({ batched: s => lines.push(s) });
  await python.loadPackagesFromImports(code, { messageCallback() {} });
  await python.runPythonAsync(code);
  return lines.join("\n");
}
const markers = ["Are experienced", "Population size: 12", "deadline_met True bool",
  "Groups:", "Voluntary mentorship", "Record count: 12"];
for (let i = 0; i < specs.length; i++) {
  const spec = specs[i];
  const run = capture(spec, "run", spec.starter);
  const output = await execute(run.job.code);
  assert.ok(output.includes(markers[i]), output);
  run.deliver(output);
  assert.ok(run.nodes["[data-python-output]"].textContent.includes(markers[i]));
  console.log("WASM fixture + adapter PASS:", spec.id);
  if (spec.cases.length) {
    // Deliberately artificial functions: return expected values for the toy
    // cases only. These are harness probes, not solutions to the investigation.
    const name = spec.cases[0].function;
    const mapping = spec.cases.map(c => [c.args, c.expected]);
    const syntheticSource = "import json\nassert isinstance(fixture, dict)\n" +
      "def " + name + "(*args):\n" +
      "    return dict((json.dumps(a), e) for a,e in json.loads(" +
        JSON.stringify(JSON.stringify(mapping)) + "))[json.dumps(list(args))]";
    const test = capture(spec, "test", syntheticSource);
    const report = await execute(test.job.code);
    test.deliver(report);
    assert.match(test.nodes["[data-python-results]"].children[0].textContent, /2 \/ 2 passed/);
    console.log("WASM fixture-scoped advisory harness PASS:", spec.id);
  }
}
// Check the actual adapter's plotting path and the interpreter's Pandas package,
// using a toy data frame rather than revealing the laboratory solution.
const plot = capture(specs[3], "plot",
  "import pandas as pd\nimport matplotlib\nmatplotlib.use('Agg')\n" +
  "import matplotlib.pyplot as plt\n" +
  "toy = pd.DataFrame({'x':[1,2], 'y':[3,4]})\n" +
  "print('toy rows', len(toy))\nplt.plot(toy['x'],toy['y'])\nplt.title('Toy example')");
const output = await execute(plot.job.code);
assert.match(output, /toy rows 2/);
const encoded = output.split("__BIH_V4_PNG__:").at(-1).trim();
assert.ok(encoded.length <= 16000);
assert.equal(Buffer.from(encoded, "base64").subarray(0,8).toString("hex"), "89504e470d0a1a0a");
plot.deliver(output);
assert.equal(plot.nodes["[data-python-plot-output]"].children.length, 1);
console.log("WASM Pandas + Matplotlib PNG adapter PASS");
