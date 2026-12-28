"use strict";
// RISA-compatible host adapter. Browser output is advisory, not trusted grading.
(() => {
  let activeStudio = null;
  const MARKER = "__BIH_TEST_REPORT__:";
  const MAX_SOURCE = 20000, MAX_OUTPUT = 20100;
  const PACKAGES = {numpy:"numpy", pandas:"pandas", scipy:"scipy", sympy:"sympy", matplotlib:"matplotlib", "scikit-learn":"sklearn"};
  function harness(code, cases) {
    // This program is transmitted only to the sandboxed browser interpreter.
    return [
      "import json as _bih_json",
      "_bih_cases = _bih_json.loads(" + JSON.stringify(JSON.stringify(cases)) + ")",
      "_bih_source = " + JSON.stringify(code),
      "_bih_rows = []",
      "for _bih_case in _bih_cases:",
      "    try:",
      "        _bih_ns = {'__name__': '__bih_test__'}",
      "        exec(compile(_bih_source, 'solution.py', 'exec'), _bih_ns)",
      "        _bih_result = _bih_ns[_bih_case['function']](*_bih_case['args'])",
      "        _bih_ok = bool(_bih_result == _bih_case['expected'])",
      "        _bih_rows.append({'name': _bih_case['name'], 'passed': _bih_ok, 'detail': 'Matched expected result' if _bih_ok else 'Result did not match'})",
      "    except BaseException as _bih_error:",
      "        _bih_rows.append({'name': _bih_case['name'], 'passed': False, 'detail': type(_bih_error).__name__})",
      "print(" + JSON.stringify(MARKER) + " + _bih_json.dumps(_bih_rows, ensure_ascii=True))"
    ].join("\n");
  }
  function setup(root) {
    const editor = document.getElementById(root.dataset.target);
    const casesNode = document.getElementById(root.dataset.cases);
    if (!editor || !casesNode) return;
    let cases;
    try { cases = JSON.parse(casesNode.textContent); } catch (_) { cases = []; }
    if (!Array.isArray(cases)) cases = [];
    const out = root.querySelector("[data-python-output]");
    const status = root.querySelector("[data-python-status]");
    const results = root.querySelector("[data-python-results]");
    const slot = root.querySelector("[data-python-frame-slot]");
    const inputRow = root.querySelector("[data-python-input-row]");
    const input = root.querySelector("[data-python-input]");
    const run = root.querySelector("[data-python-run]");
    const test = root.querySelector("[data-python-test]");
    const load = root.querySelector("[data-python-install]");
    const trace = root.querySelector("[data-python-trace]");
    const plot = root.querySelector("[data-python-plot]"), plotOutput=root.querySelector("[data-python-plot-output]");
    let plotURL=null;
    const clearPlot=()=>{if(plotURL){URL.revokeObjectURL(plotURL);plotURL=null;}plotOutput?.replaceChildren();};
    const tracePanel = root.querySelector("[data-python-trace-panel]");
    let traceRows=[],traceIndex=0;
    function renderTraceStep(){
      if(!tracePanel||!traceRows.length)return;
      const row=traceRows[traceIndex];
      tracePanel.querySelector("[data-trace-position]").textContent="Event "+(traceIndex+1)+"/"+traceRows.length+" · line "+row.line+" · "+row.event;
      tracePanel.querySelector("[data-trace-code]").textContent=row.code;
      const values=tracePanel.querySelector("[data-trace-values]");values.replaceChildren();
      for(const [name,value] of Object.entries(row.values)){const dt=document.createElement("dt"),dd=document.createElement("dd");dt.textContent=name;dd.textContent=value;values.append(dt,dd);}
      tracePanel.querySelector("[data-trace-prev]").disabled=traceIndex===0;
      tracePanel.querySelector("[data-trace-next]").disabled=traceIndex===traceRows.length-1;
    }
    if(tracePanel){tracePanel.querySelector("[data-trace-prev]").addEventListener("click",()=>{traceIndex=Math.max(0,traceIndex-1);renderTraceStep();});tracePanel.querySelector("[data-trace-next]").addEventListener("click",()=>{traceIndex=Math.min(traceRows.length-1,traceIndex+1);renderTraceStep();});}
    const report = editor.form?.querySelector("[data-practice-report]");
    let frame = null, ready = false, pending = null, timer = null, handshake = null, sequence = null;
    let lastReport = "";
    const send = data => frame?.contentWindow?.postMessage(data, "*");
    function controls(busy) {
      run.disabled = busy; test.disabled = busy || !cases.length; load.disabled = busy;if(plot)plot.disabled=busy;if(trace)trace.disabled=busy||!window.BIHMasteryTrace;
    }
    function clearTimer() { if (timer !== null) clearTimeout(timer); timer = null; }
    function clearHandshake() { if (handshake !== null) clearInterval(handshake); handshake = null; }
    function arm(ms) { clearTimer(); timer = setTimeout(() => reset("Execution or input timed out. Runtime reset."), ms); }
    function reset(message) {
      clearTimer(); clearHandshake(); clearPlot(); frame?.remove(); frame = null; ready = false;
      pending = null; sequence = null; inputRow.hidden = true; controls(false);
      status.textContent = message;
      if (activeStudio === api) activeStudio = null;
    }
    function makeFrame() {
      frame = document.createElement("iframe");
      frame.setAttribute("sandbox", "allow-scripts");
      frame.setAttribute("referrerpolicy", "no-referrer");
      frame.setAttribute("title", "Isolated Python interpreter");
      frame.hidden = true;
      frame.src = root.dataset.frame;
      slot.appendChild(frame);
      handshake = setInterval(() => send({type:"ping"}), 300);
    }
    function start(kind, code, original) {
      if (pending) return;
      if (root.dataset.pythonFixture && (kind === "run" || kind === "plot")) {
        let fixture;
        try { fixture = JSON.parse(document.getElementById(root.dataset.pythonFixture).textContent); }
        catch (_) { status.textContent = "Issued input unavailable."; return; }
        if (typeof fixture !== "string" || fixture.length > 8000) { status.textContent = "Invalid issued input."; return; }
        reset("Starting with issued input in a fresh sandbox.");
        code = fixture + "\n" + code;
      }
      if (typeof code !== "string" || !code.trim() || code.length > MAX_SOURCE) {
        status.textContent = "Enter code or shorten the combined code and test suite (20,000 characters).";
        return;
      }
      if (activeStudio && activeStudio !== api) activeStudio.reset("Another studio was opened. Runtime reset.");
      // Fresh interpreter for tests; never reuse practice state as proof of correctness.
      if (kind === "test"||kind==="trace") reset("Starting a fresh isolated runtime.");
      if(tracePanel){tracePanel.hidden=true;traceRows=[];}
      activeStudio = api;
      const id = typeof crypto.randomUUID === "function" ? crypto.randomUUID() : Array.from(crypto.getRandomValues(new Uint8Array(16)), v => v.toString(16).padStart(2,"0")).join("");
      pending = {id, kind, code, original};
      sequence = null; inputRow.hidden = true; results.replaceChildren(); clearPlot(); out.textContent = "";
      controls(true); status.textContent = ready ? "Running Python…" : "Starting Python (first download may take time)…";
      arm(180000);
      if (!frame) makeFrame();
      if (ready) send({type:"run",id,code,importSource:original});
    }
    function renderTests(output, job) {
      const marker = output.lastIndexOf(MARKER);
      let rows = null;
      if (marker >= 0) {
        try { rows = JSON.parse(output.slice(marker + MARKER.length).trim()); } catch (_) {}
      }
      if (!Array.isArray(rows) || rows.length !== cases.length || rows.some((r,i) =>
          !r || typeof r.passed !== "boolean" || r.name !== cases[i].name || typeof r.detail !== "string")) {
        status.textContent = "No valid test report. Inspect terminal output.";
        return;
      }
      out.textContent = output.slice(0,marker).trimEnd() || "Test suite completed.";
      const passed = rows.filter(r => r.passed).length;
      const heading = document.createElement("p");
      heading.textContent = passed + " / " + rows.length + " passed · advisory browser report";
      heading.className = "python-test-summary";
      results.appendChild(heading);
      const list = document.createElement("ul");
      for (const row of rows) {
        const li = document.createElement("li");
        li.className = row.passed ? "python-pass" : "python-fail";
        li.textContent = (row.passed ? "PASS — " : "FAIL — ") + row.name + ": " + row.detail.slice(0,160);
        list.appendChild(li);
      }
      results.appendChild(list);
      lastReport = (heading.textContent + "\n" + Array.from(list.children).map(el=>el.textContent).join("\n")).slice(0,4000);
      if (report && editor.value === job.original) {
        report.value = lastReport;
        report.dispatchEvent(new Event("input", {bubbles:true}));
      }
      status.textContent = "Tests finished. Results are not an official grade.";
    }
    window.addEventListener("message", event => {
      if (!frame || event.source !== frame.contentWindow || event.origin !== "null") return;
      const data = event.data;
      if (!data || typeof data !== "object") return;
      if (data.type === "frame-ready") {
        clearHandshake();
        send({type:"warmup"});
        return;
      }
      if (data.type === "runtime-ready" && !ready) {
        ready = true;
        status.textContent = "Python runtime ready.";
        if (pending) send({type:"run",id:pending.id,code:pending.code,importSource:pending.original});
        return;
      }
      if (data.type === "runtime-status" && pending && typeof data.message === "string") {
        status.textContent = data.message.slice(0,200); return;
      }
      if (data.type === "runtime-error") {
        reset("Python runtime could not start: " + String(data.detail || "").slice(0,500)); return;
      }
      if (!pending || data.id !== pending.id) return;
      if (data.type === "terminal-input" && Number.isInteger(data.sequence) && data.sequence > 0 && data.sequence <= 100 && sequence === null) {
        sequence = data.sequence; inputRow.hidden = false; input.focus(); status.textContent = "Waiting for terminal input."; arm(300000);
      } else if (data.type === "terminal-output" && typeof data.output === "string") {
        out.textContent = data.output.slice(0,MAX_OUTPUT);
      } else if (data.type === "result" && typeof data.output === "string") {
        const job = pending, output = data.output.slice(0,MAX_OUTPUT);
        pending = null; sequence = null; inputRow.hidden = true; clearTimer(); controls(false);
        out.textContent = output || "Completed with no output.";
        status.textContent = "Execution finished. Inspect output for errors.";
        if (job.kind === "test") renderTests(output,job);
        if(job.kind==="plot" && plotOutput){
          const marker="__BIH_V4_PNG__:",index=output.lastIndexOf(marker);
          try{
            if(index<0)throw Error("No preview. Create a Matplotlib figure using Agg.");
            const encoded=output.slice(index+marker.length).trim();
            if(encoded.length>16000||!/^[A-Za-z0-9+/]+={0,2}$/.test(encoded))throw Error("Preview exceeds limit.");
            const bytes=Uint8Array.from(atob(encoded),c=>c.charCodeAt(0));
            if(bytes.length<24||![137,80,78,71,13,10,26,10].every((v,i)=>bytes[i]===v))throw Error("Invalid PNG preview.");
            const dimensions=new DataView(bytes.buffer);
            if(![73,72,68,82].every((v,i)=>bytes[12+i]===v)||dimensions.getUint32(16)>512||dimensions.getUint32(20)>512||!dimensions.getUint32(16)||!dimensions.getUint32(20))throw Error("Invalid preview dimensions.");
            plotURL=URL.createObjectURL(new Blob([bytes],{type:"image/png"}));
            const img=document.createElement("img");img.src=plotURL;img.alt="Learner-generated Matplotlib chart preview";img.style.maxWidth="100%";plotOutput.append(img);
            out.textContent=output.slice(0,index).trimEnd()||"Plot preview generated.";
          }catch(error){plotOutput.textContent=String(error.message||error);}
        }
        if(job.kind==="trace"){
          const parsed=window.BIHMasteryTrace?.parse(output);
          if(parsed&&tracePanel){out.textContent=parsed.output||"Completed with no printed output.";traceRows=parsed.rows;traceIndex=0;tracePanel.hidden=!traceRows.length;renderTraceStep();status.textContent="Trace completed · advisory browser output.";}else{status.textContent="Trace unavailable or output limit reached. Inspect the terminal.";
          }
        }
      }
    });
    function sendInput() {
      if (!pending || sequence === null || input.value.length > 1000 || /[\r\n]/.test(input.value)) return;
      send({type:"input",id:pending.id,sequence,value:input.value});
      sequence = null; input.value = ""; inputRow.hidden = true; status.textContent = "Running Python…"; arm(180000);
    }
    root.querySelector("[data-python-send]").addEventListener("click",sendInput);
    input.addEventListener("keydown",event=>{if(event.key==="Enter"){event.preventDefault();sendInput();}});
    run.addEventListener("click",()=>start("run",editor.value,editor.value));
    if(plot)plot.addEventListener("click",()=>start("plot",editor.value+"\n"+[
      "import io as _bih_io, base64 as _bih_b64",
      "import matplotlib.pyplot as _bih_plt",
      "if not _bih_plt.get_fignums(): raise ValueError(\"Create a figure first\")",
      "_bih_fig = _bih_plt.gcf()",
      "_bih_fig.set_size_inches(4, 3)",
      "_bih_buffer = _bih_io.BytesIO()",
      "_bih_fig.savefig(_bih_buffer, format=\"png\", dpi=55)",
      "_bih_encoded = _bih_b64.b64encode(_bih_buffer.getvalue()).decode(\"ascii\")",
      "if len(_bih_encoded) > 16000: raise ValueError(\"Plot preview too large\")",
      "print(\"__BIH_V4_PNG__:\" + _bih_encoded)"
    ].join("\n"),editor.value));
    if(trace)trace.addEventListener("click",()=>{try{start("trace",window.BIHMasteryTrace.program(editor.value),editor.value);}catch(error){status.textContent=String(error.message||error);}});
    test.addEventListener("click",()=>{
      // The learner source is embedded in a string inside the test harness;
      // Pyodide cannot discover its imports statically. Explicitly preload the
      // trusted, fixed dependency for SQLite activities before executing tests.
      const prelude = root.hasAttribute("data-python-sqlite") ? "import sqlite3\n" : "";
      if (!cases.length) return;
      let source = editor.value;
      // Issued data must be in the same fresh namespace as the learner solution.
      // Prefix it INSIDE the harness, not in a shared outer interpreter scope.
      if (root.dataset.pythonFixture) {
        let fixture;
        try { fixture = JSON.parse(document.getElementById(root.dataset.pythonFixture).textContent); }
        catch (_) { status.textContent = "Issued input unavailable."; return; }
        if (typeof fixture !== "string" || fixture.length > 8000) { status.textContent = "Invalid issued input."; return; }
        source = fixture + "\n" + source;
      }
      start("test",prelude+harness(source,cases),editor.value);
    });
    load.addEventListener("click",()=>{
      const pkg = PACKAGES[root.querySelector("[data-python-package]").value];
      if (pkg) start("package","import " + pkg + "\nprint('Library loaded: " + pkg + "')",editor.value);
    });
    root.querySelector("[data-python-stop]").addEventListener("click",()=>reset("Runtime stopped and reset."));
    root.addEventListener("toggle",()=>{if(!root.open && frame)reset("Studio closed. Runtime reset.");});
    editor.classList.add("python-editor");
    editor.spellcheck=false;
    editor.addEventListener("input",()=>{if(report)report.value="";lastReport="";});
    const copy = root.querySelector("[data-python-copy-report]");
    if(copy) copy.addEventListener("click",()=>{
      const evidence = document.getElementById("id_test_evidence");
      if(evidence && lastReport){evidence.value = ("Assessor-observed browser report (advisory):\n" + lastReport).slice(0,4000);status.textContent="Report copied to assessment evidence; verify independently before publishing.";}
    });
    const api = {reset};
    controls(false);
    if(!cases.length)test.title="No public tests configured for this activity.";
    window.addEventListener("pagehide",()=>reset("Runtime closed."));
  }
  document.querySelectorAll("[data-python-studio]").forEach(setup);
})();
