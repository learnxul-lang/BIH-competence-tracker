/* Runs only in the existing opaque, network-denied runner policy.
   No user code is executed in the parent or server. */
(() => {
  "use strict";
  if (window.parent === window) return;
  const origin = location.origin, send = window.parent.postMessage.bind(window.parent);
  const post = (type, payload={}) => send({type,...payload},origin);
  const maxLines=100;
  let ran=false, lines=0;
  function display(value) {
    try {
      if (typeof value === "string") return value.slice(0,500);
      if (typeof value === "undefined") return "undefined";
      if (typeof value === "bigint") return String(value)+"n";
      if (typeof value === "number" && !Number.isFinite(value)) return String(value);
      if (typeof value === "function") return "[function]";
      return (JSON.stringify(value) ?? String(value)).slice(0,500);
    } catch (_) { return "[value could not be displayed]"; }
  }
  function log(level, args) {
    if (++lines > maxLines) return;
    post("js-studio-log",{level,text:args.slice(0,8).map(display).join(" ").slice(0,1000)});
  }
  const trace = (label,value) => {
    if (++lines <= maxLines) post("js-studio-trace",{label:display(label).slice(0,80),value:display(value)});
    return value;
  };
  window.addEventListener("error",e=>log("error",[e.message||"Runtime error"]));
  window.addEventListener("unhandledrejection",e=>log("error",[e.reason?.message||e.reason||"Unhandled rejection"]));
  window.addEventListener("message",event=>{
    if (ran||event.source!==window.parent||event.origin!==origin||event.data?.type!=="js-studio-run") return;
    const code=event.data.code;
    if (!code||[["html",6000],["css",4000],["js",6000]].some(([k,n])=>typeof code[k]!=="string"||code[k].length>n)) return;
    ran=true;
    const root=document.getElementById("fed-preview-root"), style=document.createElement("style");
    style.textContent=code.css;document.head.append(style);
    root.innerHTML=code.html;
    const learnerConsole=Object.freeze(Object.fromEntries(["log","info","warn","error","debug"].map(level=>[level,(...args)=>log(level,args)])));
    try {
      new Function("trace","console",code.js)(trace,learnerConsole);
      post("js-studio-complete");
    } catch (error) { log("error",[error?.message||String(error)]);post("js-studio-complete",{failed:true}); }
  });
  post("js-studio-ready");
})();
