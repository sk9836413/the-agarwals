"""Render dialogue lines with Gemini TTS, one wav per line.

Usage: python scripts/tts_lines.py <spec.json> <outdir>
spec: {"style": "...", "voices": {"Seth ji": "Gacrux", ...}, "lines": [{"id": "l0", "who": "Seth ji", "text": "..."}]}
Reads GEMINI_API_KEY from the environment.
"""
import base64, json, os, sys, time, urllib.error, urllib.request, wave

KEY = os.environ["GEMINI_API_KEY"]
BASE = "https://generativelanguage.googleapis.com/v1beta/models"
MODELS = ["gemini-2.5-flash-preview-tts", "gemini-2.5-pro-preview-tts"]
spec = json.load(open(sys.argv[1], encoding="utf-8"))
out = sys.argv[2]
os.makedirs(out, exist_ok=True)


def tts(text, voice):
    body = {"contents": [{"parts": [{"text": text}]}],
            "generationConfig": {"responseModalities": ["AUDIO"],
                                 "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice}}}}}
    last = None
    for attempt in range(4):
        for m in MODELS:
            req = urllib.request.Request(f"{BASE}/{m}:generateContent", data=json.dumps(body).encode(),
                                         headers={"x-goog-api-key": KEY, "Content-Type": "application/json"})
            try:
                with urllib.request.urlopen(req, timeout=180) as r:
                    d = json.load(r)
                return base64.b64decode(d["candidates"][0]["content"]["parts"][0]["inlineData"]["data"]), m
            except urllib.error.HTTPError as e:
                last = f"{m} {e.code} {e.read()[:200]}"
                print("retry:", last, flush=True)
        time.sleep(20 * (attempt + 1))
    raise SystemExit(f"TTS failed: {last}")


for ln in spec["lines"]:
    voice = spec["voices"][ln["who"]]
    prompt = f"{spec['style']}\nSpeaker: {ln['who']}. {ln.get('direction', '')}\nSay exactly: {ln['text']}"
    pcm, m = tts(prompt, voice)
    with wave.open(f"{out}/{ln['id']}.wav", "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000); w.writeframes(pcm)
    print("OK", ln["id"], ln["who"], voice, m, round(len(pcm) / 48000, 2), "s", flush=True)
    time.sleep(7)
