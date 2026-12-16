"""Gemini TTS voice test: renders one short scene with several voice pairs.

Reads GEMINI_API_KEY from the environment. Writes res/*.wav and res/models.txt.
"""
import base64, json, os, sys, time, urllib.request, urllib.error, wave

KEY = os.environ["GEMINI_API_KEY"]
BASE = "https://generativelanguage.googleapis.com/v1beta"
os.makedirs("res", exist_ok=True)


def call(url, body=None):
    req = urllib.request.Request(url, data=json.dumps(body).encode() if body else None,
                                 headers={"x-goog-api-key": KEY, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=180) as r:
        return json.load(r)


models = []
page = ""
while True:
    d = call(f"{BASE}/models?pageSize=200{page}")
    models += [m["name"] for m in d.get("models", [])]
    if not d.get("nextPageToken"):
        break
    page = "&pageToken=" + d["nextPageToken"]
tts = [m for m in models if "tts" in m]
open("res/models.txt", "w").write("\n".join(models))
print("TTS models:", tts)
# prefer pro (best acting), then flash
order = sorted(tts, key=lambda m: (0 if "pro" in m else 1, 0 if "preview" not in m else 1, m), reverse=False)
if not order:
    sys.exit("no TTS model available")

STYLE = ("Read this as a scene from a warm, funny Hindi family sitcom. Natural, expressive, "
         "real comic timing with pauses and reactions, not a news reader. "
         "Seth ji is a jolly, loud, 60-year-old Marwari sweet-shop owner from a small town. "
         "Golu is his excited 10-year-old grandson.\n\n")
SCENE = """Golu: (दौड़ते हुए, बहुत excited) दादाजी! दादाजी! दुकान पे नया UPI scanner लग गया!
Seth ji: अरे वाह! अब पैसा सीधा खाते में? हम्म... तो मुनीम जी की छुट्टी!
Golu: और दादाजी, ये बोलता भी है! सुनो... (scanner की आवाज़ में) "आपके खाते में... एक रुपया... प्राप्त हुआ।"
Seth ji: (चौंक कर) एक रुपया?! इतने शोर-शराबे के लिए?! (रुक कर, धीरे से) ...किसने भेजा?
Golu: (मासूमियत से) मैंने, दादाजी। टेस्ट किया था।
Seth ji: (गहरी साँस) ...गोलू, वो एक रुपया वापस कर। ब्याज समेत।"""

PAIRS = [("Algenib", "Puck"), ("Charon", "Leda"), ("Rasalgethi", "Zephyr"), ("Gacrux", "Achird")]
results = []
for i, (seth, golu) in enumerate(PAIRS, 1):
    body = {"contents": [{"parts": [{"text": STYLE + SCENE}]}],
            "generationConfig": {"responseModalities": ["AUDIO"], "speechConfig": {"multiSpeakerVoiceConfig": {
                "speakerVoiceConfigs": [
                    {"speaker": "Seth ji", "voiceConfig": {"prebuiltVoiceConfig": {"voiceName": seth}}},
                    {"speaker": "Golu", "voiceConfig": {"prebuiltVoiceConfig": {"voiceName": golu}}}]}}}}
    for model in order:
        try:
            d = call(f"{BASE}/{model}:generateContent", body)
            pcm = base64.b64decode(d["candidates"][0]["content"]["parts"][0]["inlineData"]["data"])
            name = f"res/v{i}-seth-{seth}-golu-{golu}.wav"
            with wave.open(name, "wb") as w:
                w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000); w.writeframes(pcm)
            print("OK", name, model, round(len(pcm) / 48000, 1), "s")
            results.append((name, model))
            break
        except urllib.error.HTTPError as e:
            print("FAIL", model, e.code, e.read()[:300])
            time.sleep(5)
    time.sleep(8)
print(json.dumps(results))
if not results:
    sys.exit(1)
