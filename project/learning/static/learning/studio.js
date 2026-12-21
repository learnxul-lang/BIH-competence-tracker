(() => {
  "use strict";
  const get = id => document.getElementById(id);
  const root = get("studio"), turns = JSON.parse(get("studio-turns").textContent);
  const audio = get("recording"), synth = window.speechSynthesis;
  let index = 0, playing = false, epoch = 0, mode = "", started = false, timer = null;
  const scenes = {
    shop: ["Counting and measuring", ["Whole apples sold", "Fridge temperature"]],
    count: ["Discrete data: separate values", ["0", "1", "2", "3", "4", "5"]],
    measure: ["Continuous data: values along a scale", ["4.0", "4.1", "4.2", "4.3", "4.4"]],
    compare: ["Choose a graph for your question", ["Apple counts by category → bar chart", "Temperature over time → line chart"]],
    practice: ["Your turn: classify these variables", ["Number of patients", "Patient height"]],
    answer: ["Count or measure?", ["Patient count → discrete", "Height → continuous"]]
  };
  const element = (tag, cls, text) => {
    const node = document.createElement(tag); node.className = cls; node.textContent = text; return node;
  };
  function draw() {
    const t = turns[index], [title, items] = scenes[t.scene];
    get("scene-title").textContent = title;
    const scene = get("scene"); scene.replaceChildren();
    const row = element("div", t.scene === "measure" ? "scale" : "tiles", "");
    for (const item of items) row.append(element("span", t.scene === "measure" ? "" : "tile", item));
    if(t.scene === "measure") row.append(element("span","marker","4.25 °C"));
    scene.append(row);
    if(t.scene === "count") {
      const apples = element("div","tiles","");
      apples.setAttribute("aria-label","Five whole apples");
      for(let i=0;i<5;i++) apples.append(element("span","tile","🍎"));
      scene.append(apples);
    }
    if(t.scene === "compare") {
      const charts = document.createElementNS("http://www.w3.org/2000/svg","svg");
      charts.setAttribute("viewBox","0 0 320 110"); charts.setAttribute("width","100%"); charts.setAttribute("role","img");
      charts.setAttribute("aria-label","Example bar chart for apple counts by category and line chart for fridge temperature over time.");
      const drawShape = (tag, attrs) => {const n=document.createElementNS("http://www.w3.org/2000/svg",tag); for(const [k,v] of Object.entries(attrs))n.setAttribute(k,v);charts.append(n);};
      drawShape("path",{d:"M15 10 V90 H145 M175 10 V90 H305",fill:"none",stroke:"currentColor"});
      [30,60,45].forEach((h,i)=>drawShape("rect",{x:30+i*35,y:90-h,width:22,height:h,fill:"#5287d4"}));
      drawShape("polyline",{points:"185,65 215,40 245,50 275,25 300,38",fill:"none",stroke:"#5287d4","stroke-width":"3"});
      for(const [x,y,label] of [[80,105,"Categories"],[240,105,"Time"]]){const t=document.createElementNS("http://www.w3.org/2000/svg","text");t.setAttribute("x",x);t.setAttribute("y",y);t.setAttribute("text-anchor","middle");t.setAttribute("fill","currentColor");t.setAttribute("font-size","10");t.textContent=label;charts.append(t);}
      scene.append(charts);
    }
    if(t.scene === "count") scene.append(element("p","","Only whole-number counts are possible here."));
    if(t.scene === "measure") scene.append(element("p","","The scale continues between the labelled values."));
    get("checkpoint").hidden = t.scene !== "practice";
    get("speaker").textContent = t.speaker;
    get("caption").textContent = t.text;
    get("position").textContent = "Turn " + (index + 1) + " of " + turns.length;
    get("prev").disabled = index === 0;
    get("next").disabled = index === turns.length - 1;
    get("play").textContent = playing ? "Pause" : "Play";
    [...get("transcript").children].forEach((li,i) => li.classList.toggle("active",i===index));
  }
  function stop() {
    epoch++; playing = false; started = false; mode = "";
    clearTimeout(timer); timer = null;
    audio.onended = audio.onerror = null; audio.pause(); audio.removeAttribute("src"); audio.load();
    if(synth) synth.cancel();
    draw();
  }
  function advance(token) {
    if(token !== epoch || !playing) return;
    if(index === turns.length-1 || turns[index].scene === "practice") {
      stop();
      get("audio-status").textContent = index === turns.length-1 ? "Episode complete." : "Pause and think. Select Next when ready.";
      return;
    }
    stop(); index++; start();
  }
  function deviceSpeech(token) {
    if(token !== epoch || !playing) return;
    if(!synth || typeof SpeechSynthesisUtterance !== "function") {
      stop(); get("audio-status").textContent = "Audio unavailable. Use Next and the transcript."; return;
    }
    mode = "speech";
    const u = new SpeechSynthesisUtterance(turns[index].text), voices = synth.getVoices().filter(v => v.localService === true && /^en(?:[-_]|$)/i.test(v.lang));
    if (!voices.length) { stop(); get("audio-status").textContent = "No local English voice available. Choose silent timed preview."; return; }
    const voice = voices[turns[index].speaker === "Learner" ? 0 : 1] || voices[0];
    u.voice = voice;
    u.rate = Number(get("rate").value);
    u.pitch = turns[index].speaker === "Learner" ? 1.13 : 0.92;
    u.onend = () => advance(token);
    u.onerror = () => { if(token===epoch && playing) {stop();get("audio-status").textContent="Device speech unavailable; use the transcript."; }};
    get("audio-status").textContent = "Device-generated speech (preview).";
    synth.speak(u);
  }
  function start() {
    if(playing) return;
    playing = true; draw();
    if(started && mode === "recorded") {
      const token = epoch; audio.play().catch(() => {if(token===epoch && playing){stop();get("audio-status").textContent="Select Play to retry.";}}); return;
    }
    if(started && mode === "speech" && synth) {synth.resume();return;}
    started=true;const token = ++epoch;
    const choice = get("narration").value;
    if(choice === "mock") {
      mode = "mock";
      const words = turns[index].text.trim().split(/\s+/).length;
      const ms = Math.max(500, Math.round(words * 60000 / 145 / Number(get("rate").value)));
      get("audio-status").textContent = "Silent timed preview — estimated timing, no audio.";
      timer = setTimeout(() => advance(token), ms); return;
    }
    if(choice === "speech") {deviceSpeech(token);return;}
    mode="recorded"; audio.src = root.dataset.audioBase + index + ".wav";
    audio.playbackRate = Number(get("rate").value);
    let fallback = false;
    const fail = () => {if(token!==epoch || fallback)return;fallback=true;if(!playing){stop();return;}audio.onended=audio.onerror=null;audio.pause();stop();get("audio-status").textContent="Reviewed recording unavailable. Choose silent preview or local device speech.";};
    audio.onended=()=>advance(token);audio.onerror=fail;
    get("audio-status").textContent="Loading recording…";
    audio.play().then(()=>{if(token===epoch && !fallback && playing)get("audio-status").textContent="Recorded synthetic narration.";}).catch(fail);
  }
  function seek(i) {stop();index=Math.max(0,Math.min(turns.length-1,i));get("feedback").textContent=""; for (const option of get("checkpoint").querySelectorAll("input")) option.checked=false;draw();}
  get("play").addEventListener("click",()=>{if(playing){if(mode==="mock"){stop();get("audio-status").textContent="Paused. Play restarts this turn.";}else{playing=false;if(mode==="speech"&&synth)synth.pause();else audio.pause();draw();}}else start();});
  get("prev").addEventListener("click",()=>seek(index-1));
  get("next").addEventListener("click",()=>seek(index+1));
  get("restart").addEventListener("click",()=>seek(0));
  get("rate").addEventListener("change",()=>{if(mode==="recorded")audio.playbackRate=Number(get("rate").value);else if(started){const resume=playing;stop();if(resume)start();}});
  get("narration").addEventListener("change",()=>{stop();get("audio-status").textContent="Select Play to start the chosen mode.";});
  get("check-answer").addEventListener("click",()=>{const answer=get("checkpoint").querySelector("input:checked");get("feedback").textContent=!answer?"Choose one answer first.":answer.value==="count"?"Correct. Patients are counted in whole numbers.":"Try again. Height is measured along a continuous scale.";});
  get("visuals").addEventListener("change",e=>{get("scene").hidden=!e.target.checked;get("scene-title").hidden=!e.target.checked;});
  get("transcript").addEventListener("click",e=>{if(e.target.matches("button[data-index]"))seek(Number(e.target.dataset.index));});
  window.addEventListener("pagehide",stop);draw();
})();
