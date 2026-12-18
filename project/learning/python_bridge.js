
(() => {
  if (parent === window) return;
  const parentOrigin = new URL(location.href).origin;
  let worker;
  let workerUrl;
  let pending;
  let inputSequence;
  let ready = false;
  let legacy = false;
  let preferredLegacy = false;
  let triedFallback = false;
  let bootTimer;
  let primaryError = "";
  const send = (message) => parent.postMessage(message, parentOrigin);
  function releaseWorker() {
    clearTimeout(bootTimer);
    worker?.terminate();
    if (workerUrl) URL.revokeObjectURL(workerUrl);
    worker = undefined;
    workerUrl = undefined;
    ready = false;
    inputSequence = undefined;
  }
  function fail(detail) {
    const wasReady = ready;
    releaseWorker();
    if (!wasReady && !triedFallback) {
      primaryError = detail;
      triedFallback = true;
      legacy = !legacy;
      send({ type: "runtime-status", message: "Trying alternate Python runtime…" });
      createWorker();
      return;
    }
    const message = primaryError ? primaryError + "; fallback: " + detail : detail;
    send({ type: "runtime-error", detail: message.slice(0, 1000) });
    pending = undefined;
  }
  function startWorker() {
    legacy = preferredLegacy;
    triedFallback = false;
    primaryError = "";
    createWorker();
  }
  function createWorker() {
    try {
      const source = legacy ? "\nlet runtime;\nlet busy = false;\nlet pendingInput;\nlet runId;\nlet inputCount = 0;\nlet inputSize = 0;\nlet output = \"\";\nlet truncated = false;\nlet streamTimer;\nconst send = (message) => self.postMessage({ ...message, id: runId });\nfunction flush() {\n  clearTimeout(streamTimer);\n  streamTimer = undefined;\n  send({ type: \"terminal-output\", output });\n}\nfunction append(value) {\n  if (output.length >= 20000) { truncated = true; return; }\n  const text = String(value);\n  if (text.length > 20000 - output.length) truncated = true;\n  output += text.slice(0, 20000 - output.length);\n  if (streamTimer === undefined) streamTimer = setTimeout(flush, 40);\n}\nfunction requestLine(prompt) {\n  if (pendingInput || inputCount >= 100 || inputSize >= 6000) {\n    return Promise.reject(new Error(\"Terminal input limit reached.\"));\n  }\n  inputCount += 1;\n  append(prompt);\n  flush();\n  return new Promise((resolve) => {\n    pendingInput = { resolve, sequence: inputCount };\n    send({ type: \"terminal-input\", sequence: inputCount });\n  });\n}\nfunction acceptLine(data) {\n  if (!pendingInput || data.id !== runId || data.sequence !== pendingInput.sequence) return;\n  if (typeof data.value !== \"string\" || data.value.length > 1000 || /[\\r\\n]/.test(data.value)) return;\n  const { resolve } = pendingInput;\n  pendingInput = undefined;\n  inputSize += data.value.length + 1;\n  if (inputSize > 6000) {\n    resolve(null);\n    return;\n  }\n  append(data.value + \"\\n\");\n  flush();\n  resolve(data.value);\n}\nconst boot = async () => {\n  const started = performance.now();\n  try {\n    importScripts(\"https://cdn.jsdelivr.net/pyodide/v0.29.4/full/pyodide.js\");\n    const loadPyodide = self.loadPyodide;\n    runtime = await loadPyodide({\n      indexURL: \"https://cdn.jsdelivr.net/pyodide/v0.29.4/full/\",\n      stdout: () => {},\n      stderr: () => {},\n    });\n    runtime.registerJsModule(\"_risa_terminal\", { requestLine });\n    runtime.runPython(\"import builtins as _builtins\\nimport sys as _sys\\nfrom pyodide.ffi import run_sync as _run_sync, can_run_sync as _can_run_sync\\nfrom _risa_terminal import requestLine as _request_line\\ndef _terminal_input(prompt=''):\\n    if not _can_run_sync():\\n        raise RuntimeError('Interactive input requires a JSPI-capable browser. Update Chrome or Edge and retry.')\\n    _sys.stdout.flush()\\n    _sys.stderr.flush()\\n    value = _run_sync(_request_line(str(prompt)))\\n    if value is None:\\n        raise EOFError('Terminal input limit reached')\\n    return str(value)\\n_builtins.input = _terminal_input\");\n    self.postMessage({ type: \"ready\", version: runtime.version, startupMs: performance.now() - started });\n  } catch (error) {\n    self.postMessage({ type: \"boot-error\", detail: String(error).slice(0, 500) });\n  }\n};\nself.onmessage = async ({ data }) => {\n  if (data?.type === \"input\") { acceptLine(data); return; }\n  if (!runtime || busy || data?.type !== \"run\") return;\n  busy = true;\n  runId = data.id;\n  inputCount = 0;\n  inputSize = 0;\n  output = \"\";\n  truncated = false;\n  const stdoutDecoder = new TextDecoder();\n  const stderrDecoder = new TextDecoder();\n  const write = (decoder) => (buffer) => {\n    append(decoder.decode(buffer, { stream: true }));\n    return buffer.length;\n  };\n  try {\n    runtime.setStdin({ error: true });\n    runtime.setStdout({ write: write(stdoutDecoder), isatty: true });\n    runtime.setStderr({ write: write(stderrDecoder), isatty: true });\n    // Ordinary scripts do not need a package-import discovery pass.\n    for (const source of new Set([data.importSource || '', data.code])) {\n      if (!/\\b(?:import|from)\\b/.test(source)) continue;\n      await runtime.loadPackagesFromImports(source, {\n        messageCallback: () => {},\n        errorCallback: (error) => append(String(error) + \"\\n\"),\n      });\n    }\n    const result = await runtime.runPythonAsync(data.code);\n    if (result !== undefined && result !== null) {\n      try { append(String(result) + \"\\n\"); } finally { result?.destroy?.(); }\n    }\n  } catch (error) {\n    append(String(error) + \"\\n\");\n  } finally {\n    append(stdoutDecoder.decode());\n    append(stderrDecoder.decode());\n    clearTimeout(streamTimer);\n    streamTimer = undefined;\n    pendingInput = undefined;\n    self.postMessage({\n      type: \"result\",\n      id: data.id,\n      output: output.trimEnd() + (truncated ? \"\\n[Output truncated]\" : \"\"),\n    });\n    busy = false;\n  }\n};\nboot();" : "\nlet runtime;\nlet busy = false;\nlet pendingInput;\nlet runId;\nlet inputCount = 0;\nlet inputSize = 0;\nlet output = \"\";\nlet truncated = false;\nlet streamTimer;\nconst send = (message) => self.postMessage({ ...message, id: runId });\nfunction flush() {\n  clearTimeout(streamTimer);\n  streamTimer = undefined;\n  send({ type: \"terminal-output\", output });\n}\nfunction append(value) {\n  if (output.length >= 20000) { truncated = true; return; }\n  const text = String(value);\n  if (text.length > 20000 - output.length) truncated = true;\n  output += text.slice(0, 20000 - output.length);\n  if (streamTimer === undefined) streamTimer = setTimeout(flush, 40);\n}\nfunction requestLine(prompt) {\n  if (pendingInput || inputCount >= 100 || inputSize >= 6000) {\n    return Promise.reject(new Error(\"Terminal input limit reached.\"));\n  }\n  inputCount += 1;\n  append(prompt);\n  flush();\n  return new Promise((resolve) => {\n    pendingInput = { resolve, sequence: inputCount };\n    send({ type: \"terminal-input\", sequence: inputCount });\n  });\n}\nfunction acceptLine(data) {\n  if (!pendingInput || data.id !== runId || data.sequence !== pendingInput.sequence) return;\n  if (typeof data.value !== \"string\" || data.value.length > 1000 || /[\\r\\n]/.test(data.value)) return;\n  const { resolve } = pendingInput;\n  pendingInput = undefined;\n  inputSize += data.value.length + 1;\n  if (inputSize > 6000) {\n    resolve(null);\n    return;\n  }\n  append(data.value + \"\\n\");\n  flush();\n  resolve(data.value);\n}\nconst boot = async () => {\n  const started = performance.now();\n  try {\n    const { loadPyodide } = await import(\"https://cdn.jsdelivr.net/pyodide/v314.0.8/full/pyodide.mjs\");\n    runtime = await loadPyodide({\n      indexURL: \"https://cdn.jsdelivr.net/pyodide/v314.0.8/full/\",\n      stdout: () => {},\n      stderr: () => {},\n    });\n    runtime.registerJsModule(\"_risa_terminal\", { requestLine });\n    runtime.runPython(\"import builtins as _builtins\\nimport sys as _sys\\nfrom pyodide.ffi import run_sync as _run_sync, can_run_sync as _can_run_sync\\nfrom _risa_terminal import requestLine as _request_line\\ndef _terminal_input(prompt=''):\\n    if not _can_run_sync():\\n        raise RuntimeError('Interactive input requires a JSPI-capable browser. Update Chrome or Edge and retry.')\\n    _sys.stdout.flush()\\n    _sys.stderr.flush()\\n    value = _run_sync(_request_line(str(prompt)))\\n    if value is None:\\n        raise EOFError('Terminal input limit reached')\\n    return str(value)\\n_builtins.input = _terminal_input\");\n    self.postMessage({ type: \"ready\", version: runtime.version, startupMs: performance.now() - started });\n  } catch (error) {\n    self.postMessage({ type: \"boot-error\", detail: String(error).slice(0, 500) });\n  }\n};\nself.onmessage = async ({ data }) => {\n  if (data?.type === \"input\") { acceptLine(data); return; }\n  if (!runtime || busy || data?.type !== \"run\") return;\n  busy = true;\n  runId = data.id;\n  inputCount = 0;\n  inputSize = 0;\n  output = \"\";\n  truncated = false;\n  const stdoutDecoder = new TextDecoder();\n  const stderrDecoder = new TextDecoder();\n  const write = (decoder) => (buffer) => {\n    append(decoder.decode(buffer, { stream: true }));\n    return buffer.length;\n  };\n  try {\n    runtime.setStdin({ error: true });\n    runtime.setStdout({ write: write(stdoutDecoder), isatty: true });\n    runtime.setStderr({ write: write(stderrDecoder), isatty: true });\n    // Ordinary scripts do not need a package-import discovery pass.\n    for (const source of new Set([data.importSource || '', data.code])) {\n      if (!/\\b(?:import|from)\\b/.test(source)) continue;\n      await runtime.loadPackagesFromImports(source, {\n        messageCallback: () => {},\n        errorCallback: (error) => append(String(error) + \"\\n\"),\n      });\n    }\n    const result = await runtime.runPythonAsync(data.code);\n    if (result !== undefined && result !== null) {\n      try { append(String(result) + \"\\n\"); } finally { result?.destroy?.(); }\n    }\n  } catch (error) {\n    append(String(error) + \"\\n\");\n  } finally {\n    append(stdoutDecoder.decode());\n    append(stderrDecoder.decode());\n    clearTimeout(streamTimer);\n    streamTimer = undefined;\n    pendingInput = undefined;\n    self.postMessage({\n      type: \"result\",\n      id: data.id,\n      output: output.trimEnd() + (truncated ? \"\\n[Output truncated]\" : \"\"),\n    });\n    busy = false;\n  }\n};\nboot();";
      workerUrl = URL.createObjectURL(new Blob([source], { type: "text/javascript" }));
      const current = new Worker(workerUrl, { type: legacy ? "classic" : "module" });
      worker = current;
      bootTimer = setTimeout(() => fail("Interpreter startup timed out"), 45000);
      current.onmessage = ({ data }) => {
        if (worker !== current) return;
        if (!ready && data?.type === "boot-error") {
          fail(String(data.detail || "Interpreter download failed"));
        } else if (!ready && data?.type === "ready") {
          clearTimeout(bootTimer);
          ready = true;
          preferredLegacy = legacy;
          send({ type: "runtime-ready", version: String(data.version).slice(0, 40), startupMs: data.startupMs, legacy });
          if (pending) current.postMessage(pending);
        } else if (ready && data?.type === "terminal-output" && data.id === pending?.id && typeof data.output === "string") {
          send({ type: "terminal-output", id: data.id, output: data.output.slice(0, 20000) });
        } else if (ready && data?.type === "terminal-input" && data.id === pending?.id && Number.isInteger(data.sequence) && data.sequence > 0 && data.sequence <= 100 && inputSequence === undefined) {
          inputSequence = data.sequence;
          send({ type: "terminal-input", id: data.id, sequence: data.sequence });
        } else if (ready && data?.type === "result" && data.id === pending?.id && typeof data.output === "string") {
          send({ type: "result", id: data.id, output: data.output.slice(0, 20100) });
          pending = undefined;
          inputSequence = undefined;
        }
      };
      current.onerror = (event) => {
        if (worker === current) fail(event.message || "Browser could not start the Python worker");
      };
    } catch (error) {
      fail(String(error));
    }
  }
  addEventListener("message", (event) => {
    if (event.source !== parent || event.origin !== parentOrigin) return;
    const data = event.data;
    if (data?.type === "ping") {
      send({ type: "frame-ready" });
      return;
    }
    if (data?.type === "warmup") {
      preferredLegacy = data.preferCompatibility === true;
      if (!worker) startWorker();
      return;
    }
    if (data?.type === "input") {
      if (!ready || !pending || data.id !== pending.id || data.sequence !== inputSequence || inputSequence === undefined) return;
      if (typeof data.value !== "string" || data.value.length > 1000 || /[\r\n]/.test(data.value)) return;
      inputSequence = undefined;
      worker.postMessage({ type: "input", id: data.id, sequence: data.sequence, value: data.value });
      return;
    }
    if (pending || data?.type !== "run" || typeof data.id !== "string") return;
    if (typeof data.code !== "string" || data.code.length > 20000) return;
    if (data.importSource !== undefined && (typeof data.importSource !== "string" || data.importSource.length > 20000)) return;
    pending = { type: "run", id: data.id, code: data.code, importSource: data.importSource || "" };
    if (!worker) startWorker();
    else if (ready) worker.postMessage(pending);
  });
  addEventListener("pagehide", releaseWorker);
  send({ type: "frame-ready" });
})();