"use strict";
(() => {
  let current = null;
  const SQL_MARKER = "RISA_SQL_RESULT:", TEST_MARKER = "BIH_SQL_TEST:";
  const b64 = value => btoa(String.fromCharCode(...new TextEncoder().encode(value)));
  const sqlTest = (code,cases) => window.BIH_SQL_PROGRAM + "\n" + [
    "_bih_source = _sql_base64.b64decode(" + JSON.stringify(b64(code)) + ").decode('utf-8')",
    "_bih_cases = _sql_json.loads(_sql_base64.b64decode(" + JSON.stringify(b64(JSON.stringify(cases))) + ").decode('utf-8'))",
    "_bih_rows = []",
    "_bih_deadline = _clock.monotonic() + 3",
    "for _bih_case in _bih_cases:",
    "    _bih_db = _sql_create()",
    "    _bih_db.set_progress_handler(lambda: int(_clock.monotonic() > _bih_deadline), 1000)",
    "    try:",
    "        _bih_db.executescript(_bih_case.get('setup', ''))",
    "        _bih_cursor = _bih_db.execute(_bih_source)",
    "        if _bih_cursor.description is None: raise ValueError('Expected a query returning rows')",
    "        _bih_actual = [list(row) for row in _bih_cursor.fetchmany(51)]",
    "        _bih_passed = _bih_actual == _bih_case['expected']",
    "        _bih_rows.append({'name': _bih_case['name'], 'passed': _bih_passed, 'detail': 'Matched expected rows' if _bih_passed else 'Rows differ'})",
    "    except Exception as _bih_error:",
    "        _bih_rows.append({'name': _bih_case['name'], 'passed': False, 'detail': str(_bih_error)[:160]})",
    "    finally: _bih_db.close()",
    "print('BIH_SQL_TEST:' + _sql_json.dumps(_bih_rows))"
  ].join("\n");
  function sqlProgram(code, mode, cases) {
    if(new TextEncoder().encode(code).length>8000)return "";
    if(mode==="test")return sqlTest(code,cases);
    return window.BIH_SQL_PROGRAM+"\n_sql_run(_risa_sql_database, _sql_base64.b64decode("+JSON.stringify(b64(code))+").decode('utf-8'), "+JSON.stringify(mode)+")\n";
  }
  function element(tag,text,cls){const el=document.createElement(tag);if(text!==undefined)el.textContent=String(text);if(cls)el.className=cls;return el;}
  function setup(root){
    const language=root.dataset.language, sql=language==="sql", preview=["html","css"].includes(language);
    const editor=document.getElementById(root.dataset.target), casesNode=document.getElementById(root.dataset.cases);
    if(!editor||!casesNode)return;
    let cases=[];try{cases=JSON.parse(casesNode.textContent);}catch(_){}
    if(!Array.isArray(cases))cases=[];
    const run=root.querySelector("[data-eng-run]"),test=root.querySelector("[data-eng-test]"),stop=root.querySelector("[data-eng-stop]");
    const status=root.querySelector("[data-eng-status]"),output=root.querySelector("[data-eng-output]"),results=root.querySelector("[data-eng-results]"),schema=root.querySelector("[data-eng-schema]"),slot=root.querySelector("[data-eng-frame-slot]");
    const report=editor.form?.querySelector("[data-practice-report]"),csv=root.querySelector("[data-eng-csv]"),exportButton=root.querySelector("[data-eng-export]"),plan=root.querySelector("[data-eng-plan]");
    let frame=null,ready=false,pending=null,timer=null,ping=null,lastReport="",lastTable=null;
    const send=data=>frame?.contentWindow?.postMessage(data,"*");
    const controls=busy=>{run.disabled=busy;test.disabled=busy||!(cases.length||language==="html");if(plan)plan.disabled=busy;if(csv)csv.disabled=busy;};
    function clear(){clearTimeout(timer);clearInterval(ping);timer=ping=null;}
    function reset(message){clear();frame?.remove();frame=null;ready=false;pending=null;controls(false);status.textContent=message;if(current===api)current=null;}
    function start(mode,code=editor.value){
      if(pending)return;
      if(!code.trim()||code.length>16000){status.textContent="Enter code (maximum 16,000 characters).";return;}
      let program=sql?sqlProgram(code,mode,cases):null;
      if(sql && root.dataset.engFixture){
        let fixture;
        try { fixture=JSON.parse(document.getElementById(root.dataset.engFixture).textContent); }
        catch (_) { status.textContent="Issued input unavailable.";return; }
        if(typeof fixture!=="string"||fixture.length>8000||!["query","plan"].includes(mode)){status.textContent="Invalid issued input or action.";return;}
        program=window.BIH_SQL_PROGRAM+"\n_risa_sql_database.close()\n_risa_sql_database=_sql_create(False)\n_risa_sql_database.executescript(_sql_base64.b64decode("+JSON.stringify(b64(fixture))+").decode('utf-8'))\n_sql_run(_risa_sql_database,_sql_base64.b64decode("+JSON.stringify(b64(code))+").decode('utf-8'),"+JSON.stringify(mode)+")\n";
      }
      if(sql&&(!program||program.length>20000)){status.textContent="SQL input or test suite exceeds the runtime limit.";return;}
      if(current&&current!==api)current.reset("Another workspace opened. Runtime reset.");
      if(sql&&mode==="test")reset("Fresh test database.");
      current=api;pending={id:typeof crypto.randomUUID==="function"?crypto.randomUUID():Array.from(crypto.getRandomValues(new Uint8Array(16)),v=>v.toString(16).padStart(2,"0")).join(""),mode,source:code,program,original:editor.value};
      results.replaceChildren();schema.replaceChildren();output.textContent="";lastTable=null;lastReport="";if(report)report.value="";if(exportButton)exportButton.disabled=true;
      controls(true);status.textContent="Running…";
      timer=setTimeout(()=>reset("Execution timed out. Runtime reset."),sql?180000:20000);
      if(!frame){
        frame=document.createElement("iframe");frame.setAttribute("sandbox","allow-scripts");frame.referrerPolicy="no-referrer";frame.title="Isolated "+language+" runtime";frame.hidden=!preview;frame.src=root.dataset.frame;slot.append(frame);
        ping=setInterval(()=>send({type:"ping"}),250);
      }
      if(ready)dispatch();
    }
    function dispatch(){
      if(!pending)return;
      if(sql)send({type:"run",id:pending.id,code:pending.program});
      else send({type:"run",id:pending.id,language,source:pending.source,cases,mode:pending.mode});
    }
    function showTests(rows,job){
      if(!Array.isArray(rows)||rows.length>40||rows.some(r=>!r||typeof r.name!=="string"||typeof r.passed!=="boolean"||typeof r.detail!=="string")){
        status.textContent="Invalid advisory report";return;
      }
      const score=rows.filter(r=>r.passed).length+" / "+rows.length+" passed · advisory";
      results.append(element("p",score,"python-test-summary"));
      const ul=element("ul");for(const row of rows)ul.append(element("li",(row.passed?"PASS — ":"FAIL — ")+row.name.slice(0,120)+": "+row.detail.slice(0,160),row.passed?"python-pass":"python-fail"));
      results.append(ul);lastReport=(language+" · "+score+"\n"+Array.from(ul.children).map(x=>x.textContent).join("\n")).slice(0,4000);
      if(report&&editor.value===job.original)report.value=lastReport;
    }
    function tableFor(data){
      if(!Array.isArray(data.columns)||!Array.isArray(data.rows)||data.columns.length>64||data.rows.length>50)return;
      const table=element("table"),head=element("thead"),tr=element("tr"),body=element("tbody");
      data.columns.forEach(x=>tr.append(element("th",String(x).slice(0,100))));head.append(tr);
      for(const row of data.rows){if(!Array.isArray(row)||row.length!==data.columns.length)continue;const line=element("tr");row.forEach(x=>line.append(element("td",String(x).slice(0,120))));body.append(line);}
      table.append(head,body);results.append(table);if(data.clipped)results.append(element("p","Result truncated."));
      lastTable={columns:data.columns.map(x=>String(x).slice(0,100)),rows:data.rows.filter(r=>Array.isArray(r)&&r.length===data.columns.length).map(r=>r.map(x=>String(x).slice(0,120)))};if(exportButton)exportButton.disabled=false;
    }
    function parseSQL(text,job){
      const marker=job.mode==="test"?TEST_MARKER:SQL_MARKER,idx=text.lastIndexOf(marker);
      if(idx<0){output.textContent=text;status.textContent="No valid SQL response.";return;}
      let data;try{data=JSON.parse(text.slice(idx+marker.length));}catch(_){output.textContent=text;status.textContent="Invalid SQL response.";return;}
      output.textContent=text.slice(0,idx).trim()||"SQL completed.";
      if(job.mode==="test"){showTests(data,job);return;}
      if(!data||!Array.isArray(data.results))return;
      for(const row of data.results.slice(0,32)){if(row.message)results.append(element("p",String(row.message).slice(0,500)));else tableFor(row);}
      const list=element("ul");for(const t of (Array.isArray(data.schema)?data.schema:[]).slice(0,24)){
        if(!Array.isArray(t.columns))continue;
        list.append(element("li",String(t.name).slice(0,100)+" ("+t.columns.slice(0,32).map(c=>String(c[0]).slice(0,100)+" "+String(c[1]).slice(0,30)).join(", ")+")"));
      }
      schema.append(element("strong","Schema · "+String(data.transaction||"idle").slice(0,30)),list);
    }
    window.addEventListener("message",event=>{
      if(!frame||event.source!==frame.contentWindow||event.origin!=="null")return;
      const d=event.data;if(!d||typeof d!=="object")return;
      if(sql&&d.type==="frame-ready"){clearInterval(ping);ping=null;send({type:"warmup"});return;}
      if((sql&&d.type==="runtime-ready")||(!sql&&d.type==="ready")){
        clearInterval(ping);ping=null;if(!ready){ready=true;dispatch();}return;
      }
      if(sql&&d.type==="runtime-status"){status.textContent=String(d.message||"Starting runtime…").slice(0,300);return;}
      if(sql&&d.type==="runtime-error"){reset("Runtime unavailable: "+String(d.detail||"").slice(0,300));return;}
      if(!pending||d.id!==pending.id||d.type!=="result"||typeof d.output!=="string")return;
      const job=pending;pending=null;clear();controls(false);status.textContent="Finished · advisory";
      if(sql)parseSQL(d.output.slice(0,20100),job);
      else{output.textContent=d.output.slice(0,12000);if(job.mode==="test"&&d.ok===true)showTests(d.rows,job);}
    });
    run.addEventListener("click",()=>start("query"));test.addEventListener("click",()=>start("test"));stop.addEventListener("click",()=>reset("Reset. Unsaved runtime state cleared."));
    if(plan)plan.addEventListener("click",()=>start("plan"));
    if(csv)csv.addEventListener("change",async()=>{const file=csv.files?.[0];if(file&&file.size<=8000){try{start("import",await file.text());}catch(_){status.textContent="Could not read CSV.";}}else status.textContent="CSV maximum 8 KB.";csv.value="";});
    if(exportButton)exportButton.addEventListener("click",()=>{
      if(!lastTable)return;
      const cell=v=>{let s=String(v);if(/^[\s]*[=+\-@\t\r]/.test(s))s="'"+s;return '"'+s.replaceAll('"','""')+'"';};
      const body=[lastTable.columns,...lastTable.rows].map(row=>row.map(cell).join(",")).join("\r\n");
      const url=URL.createObjectURL(new Blob([body],{type:"text/csv;charset=utf-8"}));const a=document.createElement("a");a.href=url;a.download="bih-query.csv";a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
    });
    editor.addEventListener("input",()=>{lastReport="";if(report)report.value="";});
    const copy=root.querySelector("[data-eng-copy]");if(copy)copy.addEventListener("click",()=>{const dest=document.getElementById("id_test_evidence");if(dest&&lastReport)dest.value=("Advisory browser report:\n"+lastReport).slice(0,4000);});
    root.addEventListener("toggle",()=>{if(!root.open&&frame)reset("Closed. Runtime reset.");});
    window.addEventListener("pagehide",()=>reset("Closed."));
    const api={reset};controls(false);
  }
  document.querySelectorAll("[data-eng-studio]").forEach(setup);
})();
