"""Make expression variants of a character close-up with Gemini image editing.

Usage: python scripts/gemini_image_edit.py <spec.json> <outdir>
spec: {"edits": [{"id": "seth-shock", "src": "animate/closeups/seth-ji.png", "prompt": "..."}]}
Reads GEMINI_API_KEY from the environment.
"""
import base64, json, os, sys, time, urllib.error, urllib.request

KEY = os.environ["GEMINI_API_KEY"]
BASE = "https://generativelanguage.googleapis.com/v1beta/models"
MODELS = ["gemini-3.1-flash-image", "gemini-2.5-flash-image", "gemini-3.1-flash-lite-image", "gemini-3.1-flash-image-preview"]
KEEP = ("Edit this image. Keep EVERYTHING identical: the same character design, face shape, skin tone, the round red "
        "tilak dot on the forehead, glasses, moustache, turban, clothes, pose, hands, background, lighting, framing, "
        "camera angle and 3D cartoon render style. Change ONLY the facial expression: ")
spec = json.load(open(sys.argv[1], encoding="utf-8"))
out = sys.argv[2]
os.makedirs(out, exist_ok=True)
fails = 0
for e in spec["edits"]:
    img = base64.b64encode(open(e["src"], "rb").read()).decode()
    body = {"contents": [{"parts": [{"inline_data": {"mime_type": "image/png", "data": img}},
                                    {"text": KEEP + e["prompt"]}]}],
            "generationConfig": {"responseModalities": ["IMAGE"], "imageConfig": {"aspectRatio": "9:16"}}}
    done = False
    for m in MODELS:
        req = urllib.request.Request(f"{BASE}/{m}:generateContent", data=json.dumps(body).encode(),
                                     headers={"x-goog-api-key": KEY, "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=240) as r:
                d = json.load(r)
        except urllib.error.HTTPError as ex:
            print("FAIL", e["id"], m, ex.code, ex.read()[:300], flush=True)
            continue
        parts = d.get("candidates", [{}])[0].get("content", {}).get("parts", [])
        data = next((p["inlineData"]["data"] for p in parts if "inlineData" in p), None)
        if not data:
            print("NOIMG", e["id"], m, json.dumps(d)[:300], flush=True)
            continue
        open(f"{out}/{e['id']}.png", "wb").write(base64.b64decode(data))
        print("OK", e["id"], m, flush=True)
        done = True
        break
    fails += not done
    time.sleep(8)
sys.exit(1 if fails == len(spec["edits"]) else 0)
