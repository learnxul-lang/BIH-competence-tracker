"""Generate pilot clips offline using an explicitly configured Gemini TTS model.
Run only for approved public text. Outputs are for review before publishing.
"""
import ast
import base64
import json
import os
from pathlib import Path
import re
from urllib.request import Request, urlopen
from urllib.error import HTTPError
import wave
import io

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "project/learning/learning_studio.py"
def turns():
    tree = ast.parse(SOURCE.read_text(encoding="utf-8"))
    return next(ast.literal_eval(n.value) for n in tree.body if isinstance(n, ast.Assign)
                and any(isinstance(t, ast.Name) and t.id == "TURNS" for t in n.targets))

def to_wav(data, mime):
    if mime.split(";")[0].strip().lower() in ("audio/wav", "audio/x-wav"):
        with wave.open(io.BytesIO(data), "rb") as f:
            if f.getnframes() == 0:
                raise ValueError("Empty audio")
        return data
    if not mime.lower().startswith("audio/l16") or not data or len(data) % 2:
        raise ValueError("Unsupported or empty PCM response")
    rate = re.search(r"rate=(\d+)", mime)
    channels = re.search(r"channels=(\d+)", mime)
    if channels and channels.group(1) != "1":
        raise ValueError("Unexpected channel count")
    with io.BytesIO() as buffer:
        with wave.open(buffer, "wb") as f:
            f.setnchannels(1); f.setsampwidth(2); f.setframerate(int(rate.group(1)) if rate else 24000)
            f.writeframes(data)
        return buffer.getvalue()

def main():
    key, model = os.environ.get("GEMINI_API_KEY"), os.environ.get("GEMINI_TTS_MODEL")
    if not key or not model or not re.fullmatch(r"[A-Za-z0-9._-]+", model):
        raise SystemExit("Set GEMINI_API_KEY and GEMINI_TTS_MODEL in your local environment.")
    dest = ROOT / "learning-studio-review"
    dest.mkdir(exist_ok=True)
    voices = {"Learner": os.environ.get("STUDIO_LEARNER_VOICE", "Puck"),
              "Facilitator": os.environ.get("STUDIO_FACILITATOR_VOICE", "Kore")}
    for index, (speaker, _, line) in enumerate(turns()):
        path = dest / f"{index}.wav"
        if path.exists():
            print(f"Clip {index} exists; remove manually to regenerate.")
            continue
        payload = {"contents":[{"parts":[{"text":line}]}],"generationConfig":{
            "responseModalities":["AUDIO"],"speechConfig":{"voiceConfig":{"prebuiltVoiceConfig":{"voiceName":voices[speaker]}}}}}
        req = Request(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                      data=json.dumps(payload).encode(), headers={"Content-Type":"application/json","x-goog-api-key":key}, method="POST")
        try:
            with urlopen(req, timeout=90) as response:
                result = json.load(response)
        except HTTPError as exc:
            raise SystemExit(f"Clip {index}: Gemini returned HTTP {exc.code}. No key or response body logged.") from None
        parts = result.get("candidates",[{}])[0].get("content",{}).get("parts",[])
        audio = [p["inlineData"] for p in parts if "inlineData" in p and p["inlineData"].get("mimeType","").startswith("audio/")]
        if len(audio) != 1:
            raise SystemExit(f"Clip {index}: expected one audio part. Inspect model compatibility.")
        wav = to_wav(base64.b64decode(audio[0]["data"], validate=True),audio[0]["mimeType"])
        tmp = path.with_suffix(".tmp");tmp.write_bytes(wav);tmp.replace(path)
        print(f"Clip {index} generated for review.")
    print("Listen to every clip before copying approved files to project/learning/static/learning/studio-audio/.")

if __name__ == "__main__":
    main()
