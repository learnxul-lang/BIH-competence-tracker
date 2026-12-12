"use strict";
// Advisory browser-only execution trace. No server execution or assessment evidence.
(function(root){
  const MARKER="__BIH_TRACE_REPORT__:";
  function program(source){
    if(typeof source!=="string"||source.length>12000)throw Error("Trace supports up to 12,000 characters.");
    // Let the existing Pyodide import discovery see known scientific dependencies.
    const packages=["numpy","pandas","scipy","sympy","matplotlib","sklearn"];
    const imports=packages.filter(pkg=>new RegExp("(?:^|\\n)\\s*(?:from\\s+"+pkg+"\\b|import\\s+"+pkg+"\\b)").test(source)).map(pkg=>"import "+pkg);
    return imports.concat([
      "import sys as _bih_sys, json as _bih_json, reprlib as _bih_repr",
      "_bih_source = "+JSON.stringify(source),
      "_bih_rows = []",
      "_bih_lines = _bih_source.splitlines()",
      "_bih_reprer = _bih_repr.Repr()",
      "_bih_reprer.maxstring = 80",
      "_bih_reprer.maxother = 80",
      "_bih_reprer.maxlist = 5",
      "_bih_reprer.maxdict = 5",
      "def _bih_trace(frame, event, arg):",
      "    if frame.f_code.co_filename != 'bih_teaching.py':",
      "        return None",
      "    if event in ('line', 'return', 'exception') and len(_bih_rows) < 60:",
      "        values = {}",
      "        for name, value in list(frame.f_locals.items()):",
      "            if name.startswith('_') or len(values) >= 8 or type(value).__name__ in ('module','function','type'):",
      "                continue",
      "            try:",
      "                values[name[:40]] = _bih_reprer.repr(value)[:100]",
      "            except BaseException:",
      "                values[name[:40]] = '<unavailable>'",
      "        line = frame.f_lineno",
      "        _bih_rows.append({'line': line, 'event': event, 'code': _bih_lines[line-1][:160] if 0 < line <= len(_bih_lines) else '', 'values': values})",
      "    return _bih_trace",
      "_bih_previous = _bih_sys.gettrace()",
      "try:",
      "    _bih_sys.settrace(_bih_trace)",
      "    exec(compile(_bih_source, 'bih_teaching.py', 'exec'), {'__name__':'__main__'})",
      "except BaseException as _bih_error:",
      "    print(type(_bih_error).__name__ + ': ' + str(_bih_error))",
      "finally:",
      "    _bih_sys.settrace(_bih_previous)",
      "while len(_bih_json.dumps(_bih_rows, ensure_ascii=True)) > 12000:",
      "    _bih_rows.pop()",
      "print("+JSON.stringify(MARKER)+" + _bih_json.dumps(_bih_rows, ensure_ascii=True))"
    ]).join("\n");
  }
  function parse(output){
    const pos=output.lastIndexOf(MARKER);
    if(pos<0)return null;
    let rows;
    try{rows=JSON.parse(output.slice(pos+MARKER.length).trim());}catch(_){return null;}
    if(!Array.isArray(rows)||rows.length>60||rows.some(row=>!row||!Number.isInteger(row.line)||row.line<1||!["line","return","exception"].includes(row.event)||typeof row.code!=="string"||row.code.length>160||!row.values||Array.isArray(row.values)||typeof row.values!=="object"||Object.keys(row.values).length>8||Object.entries(row.values).some(([name,value])=>name.length>40||typeof value!=="string"||value.length>100)))return null;
    return {output:output.slice(0,pos).trimEnd(),rows};
  }
  const api={program,parse};
  if(typeof module!=="undefined"&&module.exports)module.exports=api;
  else root.BIHMasteryTrace=Object.freeze(api);
})(typeof window==="undefined"?null:window);
