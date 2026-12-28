(() => {
  "use strict";
  const get = id => document.getElementById("episode-" + id);
  const data = JSON.parse(get("data").textContent);
  const turns = data.turns;
  const synth = window.speechSynthesis;
  let index = 0, running = false, timer = null, token = 0, mounted = -1;
  const status = text => {get("status").textContent = text;};
  function draw() {
    const turn = turns[index];
    get("speaker").textContent = turn.speaker;
    get("caption").textContent = turn.text;
    const visual = get("visual");
    const hasScene = turn.scene === "table" || turn.scene === "chart";
    visual.hidden = !get("show-visual").checked || !hasScene;
    if (hasScene && mounted !== index && window.BIHStudioVisuals) {
      mounted = index;
      window.BIHStudioVisuals.mount(visual,data,turn.scene,() => {stop();status("Paused to explore the example.");});
    }
    if (!hasScene) mounted = -1;
    get("checkpoint").hidden = turn.scene !== "practice";
    get("position").textContent = "Turn " + (index+1) + " of " + turns.length;
    get("prev").disabled = index === 0;
    get("next").disabled = index === turns.length-1;
    get("play").textContent = running ? "Pause" : "Play";
    get("play").disabled = get("mode").value === "manual" || turn.scene === "practice";
  }
  function stop() {
    token++; running = false; clearTimeout(timer); timer = null;
    if (synth) synth.cancel();
    draw();
  }
  function seek(next) {
    stop(); mounted = -1; index = Math.max(0, Math.min(turns.length-1, next));
    get("feedback").hidden = true; draw();
    status(turns[index].scene === "practice" ? "Pause and think. Reveal the explanation or select Next." : "Ready.");
  }
  function advance(active) {
    if (active !== token || !running) return;
    if (index === turns.length-1) { stop(); status("Episode complete."); return; }
    seek(index+1);
    if (turns[index].scene !== "practice") start();
  }
  function start() {
    if (running || turns[index].scene === "practice" || get("mode").value === "manual") return;
    const active = ++token, rate = Number(get("rate").value);
    running = true; draw();
    if (get("mode").value === "speech") {
      const voices = synth ? synth.getVoices().filter(v => v.localService === true && v.lang.toLowerCase().split(/[-_]/)[0] === data.locale) : [];
      if (!voices.length || typeof SpeechSynthesisUtterance !== "function") {
        stop(); status("No local voice available for this language. Choose silent preview."); return;
      }
      const utterance = new SpeechSynthesisUtterance(turns[index].text);
      utterance.voice = voices[turns[index].speaker === "Learner" ? 0 : 1] || voices[0];
      utterance.rate = rate;
      utterance.onend = () => advance(active);
      utterance.onerror = () => { if (token === active) {stop();status("Local speech failed. Use silent preview or read at your pace.");} };
      status("Local device speech. Not generated podcast audio.");
      synth.speak(utterance);
    } else {
      status("Silent preview — estimated timing only.");
      timer = setTimeout(() => advance(active), data.timing[index].estimated_ms / rate);
    }
  }
  get("play").addEventListener("click", () => { if(running) {stop();status("Paused. Play restarts this turn.");} else start(); });
  get("prev").addEventListener("click", () => seek(index-1));
  get("next").addEventListener("click", () => seek(index+1));
  get("reset").addEventListener("click", () => seek(0));
  get("reveal").addEventListener("click", () => {get("feedback").hidden = false;});
  get("mode").addEventListener("change", () => {stop();status("Mode changed.");});
  get("rate").addEventListener("change", () => {stop();status("Speed changed.");});
  get("show-visual").addEventListener("change", draw);
  get("large-text").addEventListener("change", () => get("player").classList.toggle("large-text", get("large-text").checked));
  window.addEventListener("pagehide", stop);
  draw();
})();
