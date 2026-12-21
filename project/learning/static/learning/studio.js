(() => {
  "use strict";
  const get = id => document.getElementById(id);
  const root = get("studio"), turns = JSON.parse(get("studio-turns").textContent);
  const audio = get("recording"), synth = window.speechSynthesis;
  let index = 0, playing = false, epoch = 0, mode = "", started = false;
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
    if(t.scene === "count") scene.append(element("p","","Only whole-number counts are possible here."));
    if(t.scene === "measure") scene.append(element("p","","The scale continues between the labelled values."));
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
    const u = new SpeechSynthesisUtterance(turns[index].text), voices = synth.getVoices().filter(v => /^en[-_]/i.test(v.lang));
    const voice = voices[turns[index].speaker === "Learner" ? 0 : 1] || voices[0];
    if(voice) u.voice = voice; else u.lang = "en";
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
    mode="recorded"; audio.src = root.dataset.audioBase + index + ".wav";
    audio.playbackRate = Number(get("rate").value);
    let fallback = false;
    const fail = () => {if(token!==epoch || fallback)return;fallback=true;if(!playing){stop();return;}audio.onended=audio.onerror=null;audio.pause();deviceSpeech(token);};
    audio.onended=()=>advance(token);audio.onerror=fail;
    get("audio-status").textContent="Loading recording…";
    audio.play().then(()=>{if(token===epoch && !fallback && playing)get("audio-status").textContent="Recorded synthetic narration.";}).catch(fail);
  }
  function seek(i) {stop();index=Math.max(0,Math.min(turns.length-1,i));draw();}
  get("play").addEventListener("click",()=>{if(playing){playing=false;if(mode==="speech"&&synth)synth.pause();else audio.pause();draw();}else start();});
  get("prev").addEventListener("click",()=>seek(index-1));
  get("next").addEventListener("click",()=>seek(index+1));
  get("restart").addEventListener("click",()=>seek(0));
  get("rate").addEventListener("change",()=>{if(mode==="recorded")audio.playbackRate=Number(get("rate").value);else if(started){const resume=playing;stop();if(resume)start();}});
  get("visuals").addEventListener("change",e=>{get("scene").hidden=!e.target.checked;get("scene-title").hidden=!e.target.checked;});
  get("transcript").addEventListener("click",e=>{if(e.target.matches("button[data-index]"))seek(Number(e.target.dataset.index));});
  window.addEventListener("pagehide",stop);draw();
})();
