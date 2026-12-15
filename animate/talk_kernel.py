# Kaggle GPU kernel (T4 x2) for The Agarwals talking clips. Pushed by animate/kaggle_run.py, which writes CONFIG below.
#   mode "library": Wan 2.2 TI2V-5B (Apache-2.0) image-to-video makes 5 s motion clips per character and variant from
#                   animate/frames/<name>.png (talking, gesturing; one-time work, about 40 min a clip on a T4).
#                   Output: /kaggle/working/out/library/<name>-v<k>.mp4, committed to animate/library/ by kaggle_run.py.
#   mode "lipsync": MuseTalk 1.5 (MIT) puts each voice line's lip movement on that character's library clip
#                   (ping-pong when the line is longer than the clip). Output: /kaggle/working/out/talk/l<i>.mp4.
# Inputs come from the public repo at a fixed commit (CONFIG["raw"]). Holds no secret.
import glob, json, os, subprocess, sys, time, urllib.request

TALK_KERNEL = True  # marker used by self_path()
CONFIG = None  # replaced by kaggle_run.py
WORK = "/kaggle/working"
OUT = f"{WORK}/out"
TMP = "/kaggle/tmp" if os.path.isdir("/kaggle/tmp") else "/tmp"
os.environ.setdefault("HF_HOME", f"{TMP}/hf")
INP = f"{TMP}/inp"

WAN = "Wan-AI/Wan2.2-TI2V-5B-Diffusers"
W, H, FPS, FRAMES, STEPS = 576, 1024, 24, 121, 30
CLIP_MIN = 45  # minutes one Wan clip may need; no new clip starts with less time left
VARIANTS = {
    1: "talks calmly to the camera with clear natural mouth movement, small head nods, a gentle open-hand gesture and a "
       "warm friendly expression",
    2: "talks excitedly to the camera with clear natural mouth movement, raised eyebrows, a lively expressive face, "
       "animated hand gestures and a slight body sway",
    3: "argues dramatically to the camera with clear natural mouth movement, shakes the head, wide eyes, points a finger, "
       "comic exaggerated expression",
}
NEG = ("text, letters, words, watermark, logo, subtitles, deformed face, distorted face, asymmetric eyes, extra fingers, "
       "deformed hands, extra limbs, blurry, low quality, jpeg artifacts, flicker, static frame, overexposed, ugly, morphing, "
       "melting, object changing shape, sudden flash, scene cut, camera shake, changing face, "
       "色调艳丽，过曝，静态，细节模糊不清，字幕，最差质量，低质量，JPEG压缩残留，丑陋的，残缺的，多余的手指，画得不好的手部，"
       "画得不好的脸部，畸形的，毁容的，形态畸形的肢体，手指融合，静止不动的画面，杂乱的背景")


def prompt(c, v):
    return (f"{c['desc'][0].upper()}{c['desc'][1:]}. The character {c['prop']} and {VARIANTS[v]}. Only the character moves, "
            "the background stays still, soft warm light, Pixar-like 3D animation, smooth motion")


def run(args, check=True, **kw):
    """Run a command given as an argument list (no shell)."""
    print("+", " ".join(map(str, args)), flush=True)
    return subprocess.run([str(a) for a in args], check=check, **kw)


def self_path():
    f = globals().get("__file__")
    if f and os.path.exists(f):
        return os.path.abspath(f)
    for c in glob.glob("/kaggle/src/**/*.py", recursive=True) + glob.glob("/kaggle/**/*.py", recursive=True):
        if "TALK_KERNEL = True" in open(c, errors="ignore").read():
            return c
    raise SystemExit("cannot locate this script")


def log(rec):
    print(json.dumps(rec), flush=True)
    with open(f"{OUT}/results.jsonl", "a") as f:
        f.write(json.dumps(rec) + "\n")


def fetch(rel):
    """A repo path (read at CONFIG["raw"]) or a full raw.githubusercontent.com URL, downloaded once under INP."""
    url = rel if rel.startswith("https://") else f"{CONFIG['raw']}/{rel}"
    dst = f"{INP}/" + (rel.split("/", 6)[-1] if rel.startswith("https://") else rel)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    if not os.path.exists(dst):
        urllib.request.urlretrieve(url, dst)
    return dst


def cast():
    return json.load(open(fetch("animate/cast.json"), encoding="utf-8"))


# ---------------- library: Wan 2.2 TI2V-5B motion clips ----------------
def wan_encode():
    """UMT5-XXL in fp32 split over both T4s (fp16 T5 can overflow); embeddings saved, then the process exits."""
    import torch
    from transformers import AutoTokenizer, UMT5EncoderModel
    tok = AutoTokenizer.from_pretrained(WAN, subfolder="tokenizer")
    n = torch.cuda.device_count()
    kw = dict(torch_dtype=torch.float32, device_map="balanced") if n > 1 else dict(torch_dtype=torch.float16, device_map="cuda")
    te = UMT5EncoderModel.from_pretrained(WAN, subfolder="text_encoder", **kw).eval()
    dev = next(te.parameters()).device

    def enc(text):
        t = tok([text], padding="max_length", max_length=512, truncation=True, add_special_tokens=True,
                return_attention_mask=True, return_tensors="pt")
        k = int(t.attention_mask.sum())
        with torch.no_grad():
            e = te(t.input_ids.to(dev), t.attention_mask.to(dev)).last_hidden_state[0, :k].float().cpu()
        return torch.cat([e, e.new_zeros(512 - k, e.size(1))])[None]

    cs = cast()
    emb = {"neg": enc(NEG)}
    for j in CONFIG["clips"]:
        emb[f"{j['name']}-v{j['v']}"] = enc(prompt(cs[j["name"]], j["v"]))
    torch.save(emb, f"{TMP}/emb.pt")


def wan_worker(gpu, keys, deadline):
    import numpy as np, torch
    from diffusers import AutoencoderKLWan, WanImageToVideoPipeline, WanTransformer3DModel
    from diffusers.utils import export_to_video, load_image
    emb = torch.load(f"{TMP}/emb.pt", weights_only=True)
    cs = cast()
    tr = WanTransformer3DModel.from_pretrained(WAN, subfolder="transformer", torch_dtype=torch.float16)
    # fp16 weights (10 GB) + activations do not fit a 15 GB T4: store as fp8, compute each layer in fp16.
    tr.enable_layerwise_casting(storage_dtype=torch.float8_e4m3fn, compute_dtype=torch.float16)
    vae = AutoencoderKLWan.from_pretrained(WAN, subfolder="vae", torch_dtype=torch.float32)
    pipe = WanImageToVideoPipeline.from_pretrained(WAN, transformer=tr, vae=vae, text_encoder=None, image_encoder=None,
                                                   image_processor=None, torch_dtype=torch.float16)
    pipe.vae.enable_tiling()
    pipe.enable_model_cpu_offload()
    open(f"{TMP}/ready-{gpu}", "w").write("1")
    os.makedirs(f"{OUT}/library", exist_ok=True)
    for key in keys:
        if time.time() + CLIP_MIN * 60 > deadline:
            log({"stage": "wan", "id": key, "ok": False, "skipped": "time budget"}); continue
        name, v = key.rsplit("-v", 1)
        img = load_image(fetch(cs[name]["frame"])).convert("RGB").resize((W, H))
        s = time.time()
        try:
            fr = pipe(image=img, prompt_embeds=emb[key].to("cuda", torch.float16),
                      negative_prompt_embeds=emb["neg"].to("cuda", torch.float16), height=H, width=W,
                      num_frames=FRAMES, num_inference_steps=STEPS, guidance_scale=5.0,
                      generator=torch.Generator("cuda").manual_seed(1000 * int(v) + sum(map(ord, name))),
                      output_type="np").frames[0]
        except Exception as e:
            log({"stage": "wan", "id": key, "ok": False, "error": f"{type(e).__name__}: {str(e)[:300]}"})
            torch.cuda.empty_cache(); continue
        if np.isnan(fr).any() or fr.max() < 0.02:
            log({"stage": "wan", "id": key, "ok": False, "error": "blank or NaN frames"}); continue
        export_to_video(list(fr), f"{OUT}/library/{key}.mp4", fps=FPS)
        log({"stage": "wan", "id": key, "ok": True, "seconds": round(time.time() - s)})


def stage_library(deadline):
    run([sys.executable, "-m", "pip", "install", "-q", "-U", "diffusers>=0.35.1", "transformers>=4.51,<5", "accelerate",
         "ftfy", "imageio-ffmpeg"])
    from huggingface_hub import snapshot_download
    snapshot_download(WAN, allow_patterns=["model_index.json", "scheduler/*", "tokenizer/*", "text_encoder/*", "transformer/*", "vae/*"])
    run([sys.executable, self_path(), "encode"])
    keys = [f"{j['name']}-v{j['v']}" for j in CONFIG["clips"]]
    import torch
    n = max(1, torch.cuda.device_count())
    procs = []
    for g in range(n):
        procs.append(subprocess.Popen([sys.executable, self_path(), "wan", str(g), ",".join(keys[g::n]), str(deadline)],
                                      env={**os.environ, "CUDA_VISIBLE_DEVICES": str(g)}))
        while procs[-1].poll() is None and not os.path.exists(f"{TMP}/ready-{g}"):
            time.sleep(5)  # load one at a time so CPU RAM never holds two checkpoints at once
    return [p.wait() for p in procs]


# ---------------- lipsync: MuseTalk 1.5 on the library clips ----------------
MT_REPO, MT_VENV = f"{TMP}/MuseTalk", f"{TMP}/venv-mt"
MT_RUN = r'''
import json, os, subprocess, sys, time, cv2, numpy as np, torch
REPO, OUT = sys.argv[1], sys.argv[2]
jobs = json.load(open(sys.argv[3]))
sys.path.insert(0, REPO); os.chdir(REPO)
from musetalk.utils.utils import load_all_model, datagen
from musetalk.utils.audio_processor import AudioProcessor
from transformers import WhisperModel
dev = torch.device("cuda")
vae, unet, pe = load_all_model(unet_model_path="models/musetalkV15/unet.pth", vae_type="sd-vae",
                               unet_config="models/musetalkV15/musetalk.json", device=dev)
pe = pe.half().to(dev); vae.vae = vae.vae.half().to(dev); unet.model = unet.model.half().to(dev)
ap = AudioProcessor(feature_extractor_path="models/whisper")
whisper = WhisperModel.from_pretrained("models/whisper").to(device=dev, dtype=torch.float16).eval()
ts = torch.tensor([0], device=dev)

def read(p):
    cap = cv2.VideoCapture(p); fr = []
    while True:
        ok, f = cap.read()
        if not ok: break
        fr.append(f)
    fps = cap.get(cv2.CAP_PROP_FPS) or 24; cap.release(); return fr, fps

def track(frames, box):
    x1, y1, x2, y2 = box; Hh, Ww = frames[0].shape[:2]; pad = int(0.15 * (x2 - x1))
    tx1, ty1, tx2, ty2 = max(0, x1 - pad), max(0, y1 - pad), min(Ww, x2 + pad), min(Hh, y2 + pad)
    tpl = cv2.cvtColor(frames[0], cv2.COLOR_BGR2GRAY)[ty1:ty2, tx1:tx2]
    R = int(0.25 * (x2 - x1)) + 8
    sx1, sy1, sx2, sy2 = max(0, tx1 - R), max(0, ty1 - R), min(Ww, tx2 + R), min(Hh, ty2 + R)
    dx, dy, sc = [], [], []
    for f in frames:
        g = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY)[sy1:sy2, sx1:sx2]
        _, mx, _, loc = cv2.minMaxLoc(cv2.matchTemplate(g, tpl, cv2.TM_CCOEFF_NORMED))
        dx.append(sx1 + loc[0] - tx1); dy.append(sy1 + loc[1] - ty1); sc.append(mx)
    sm = lambda a: [int(np.median(a[max(0, i - 2): i + 3])) for i in range(len(a))]
    dx, dy = sm(dx), sm(dy)
    return [(x1 + a, y1 + b, x2 + a, y2 + b) for a, b in zip(dx, dy)], float(np.mean(sc))

def blend_mask(w, h, e):
    cx, cy, rx, ry = e; m = np.zeros((h, w), np.float32)
    cv2.ellipse(m, (int(w * cx), int(h * cy)), (int(w * rx), int(h * ry)), 0, 0, 360, 1.0, -1)
    k = max(3, int(w * 0.12) | 1); return cv2.GaussianBlur(m, (k, k), 0)

def lapvar(img, sel):
    l = cv2.Laplacian(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(np.float32), cv2.CV_32F); return float(l[sel].var())

def enhance(face, orig, m):
    sel = m > 0.5
    if sel.sum() < 50: return face
    fa = cv2.cvtColor(face, cv2.COLOR_BGR2LAB).astype(np.float32); oa = cv2.cvtColor(orig, cv2.COLOR_BGR2LAB).astype(np.float32)
    for c in range(3):
        fm, fs = fa[..., c][sel].mean(), fa[..., c][sel].std() + 1e-3
        om, os_ = oa[..., c][sel].mean(), oa[..., c][sel].std() + 1e-3
        fa[..., c] = (fa[..., c] - fm) * (0.5 + 0.5 * os_ / fs) + om
    f2 = cv2.cvtColor(np.clip(fa, 0, 255).astype(np.uint8), cv2.COLOR_LAB2BGR).astype(np.float32)
    target = lapvar(orig, sel); blur = cv2.GaussianBlur(f2, (0, 0), 1.4); best = f2
    for amt in (0.2, 0.4, 0.6, 0.8, 1.0, 1.3, 1.6, 2.0):
        best = np.clip(f2 + amt * (f2 - blur), 0, 255)
        if lapvar(best.astype(np.uint8), sel) >= target * 0.9: break
    return best.astype(np.uint8)

for job in jobs:
    t0 = time.time()
    try:
        frames, fps = read(job["video"]); Hh, Ww = frames[0].shape[:2]
        boxes, match = track(frames, job["box"])
        feats, n = ap.get_audio_feature(job["audio"])
        chunks = ap.get_whisper_chunk(feats, dev, torch.float16, whisper, n, fps=fps,
                                      audio_padding_length_left=2, audio_padding_length_right=2)
        lat = []
        for f, (x1, y1, x2, y2) in zip(frames, boxes):
            y2 = min(Hh, y2 + 10)
            lat.append(vae.get_latents_for_unet(cv2.resize(f[y1:y2, x1:x2], (256, 256), interpolation=cv2.INTER_LANCZOS4)))
        fc = frames + frames[::-1]; bc = boxes + boxes[::-1]; lc = lat + lat[::-1]  # ping-pong when the line is longer
        outs = []
        with torch.no_grad():
            for wb, lb in datagen(whisper_chunks=chunks, vae_encode_latents=lc, batch_size=16, delay_frame=0, device=dev):
                pred = unet.model(lb.to(dev, dtype=torch.float16), ts, encoder_hidden_states=pe(wb.to(dev))).sample
                outs.extend(vae.decode_latents(pred))
        raw = job["out"][:-4] + "-raw.avi"
        vw = cv2.VideoWriter(raw, cv2.VideoWriter_fourcc(*"MJPG"), fps, (Ww, Hh))
        for i, face in enumerate(outs):
            f = fc[i % len(fc)].copy(); x1, y1, x2, y2 = bc[i % len(bc)]; y2 = min(Hh, y2 + 10)
            face = cv2.resize(face.astype(np.uint8), (x2 - x1, y2 - y1), interpolation=cv2.INTER_LANCZOS4)
            m = blend_mask(x2 - x1, y2 - y1, job["mask"]); face = enhance(face, f[y1:y2, x1:x2], m); mm = m[..., None]
            f[y1:y2, x1:x2] = (face * mm + f[y1:y2, x1:x2] * (1 - mm)).astype(np.uint8); vw.write(f)
        vw.release()
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-i", job["audio"], "-c:v", "libx264", "-crf", "17",
                        "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", job["out"]], check=True)
        os.remove(raw)
        rec = {"stage": "musetalk", "id": job["id"], "ok": os.path.exists(job["out"]), "frames": len(outs),
               "seconds": round(time.time() - t0, 1), "track_match": round(match, 3)}
    except Exception as e:
        rec = {"stage": "musetalk", "id": job["id"], "ok": False, "error": f"{type(e).__name__}: {str(e)[:300]}"}
    print(json.dumps(rec), flush=True)
    open(os.path.join(OUT, "results.jsonl"), "a").write(json.dumps(rec) + "\n")
'''


def stage_lipsync():
    cs = cast()
    os.makedirs(f"{OUT}/talk", exist_ok=True)
    jobs = []
    for j in CONFIG["jobs"]:
        c = cs[j["name"]]
        jobs.append({"id": f"l{j['i']}", "video": fetch(f"animate/library/{j['name']}-v{j['v']}.mp4"),
                     "audio": fetch(j["wav"]), "box": c["box"], "mask": c["mask"], "out": f"{OUT}/talk/l{j['i']}.mp4"})
    run([sys.executable, "-m", "pip", "install", "-q", "uv"])
    run(["git", "clone", "-q", "--depth", "1", "https://github.com/TMElyralab/MuseTalk", MT_REPO])
    run(["uv", "venv", "-q", "-p", "3.10", MT_VENV])
    py = f"{MT_VENV}/bin/python"
    run(["uv", "pip", "install", "-q", "-p", py, "torch==2.0.1", "torchvision==0.15.2", "--index-url",
         "https://download.pytorch.org/whl/cu118"])
    run(["uv", "pip", "install", "-q", "-p", py, "diffusers==0.30.2", "accelerate==0.28.0", "transformers==4.39.2",
         "huggingface_hub==0.30.2", "numpy==1.23.5", "opencv-python-headless==4.9.0.80", "librosa==0.11.0", "soundfile",
         "einops", "omegaconf"])
    open(f"{TMP}/mt_dl.py", "w").write(
        "from huggingface_hub import snapshot_download as s\n"
        f"s('TMElyralab/MuseTalk', local_dir='{MT_REPO}/models', allow_patterns=['musetalkV15/*'])\n"
        f"s('stabilityai/sd-vae-ft-mse', local_dir='{MT_REPO}/models/sd-vae', allow_patterns=['config.json','diffusion_pytorch_model.bin'])\n"
        f"s('openai/whisper-tiny', local_dir='{MT_REPO}/models/whisper', allow_patterns=['config.json','pytorch_model.bin','preprocessor_config.json'])\n")
    run([py, f"{TMP}/mt_dl.py"])
    open(f"{TMP}/mt_run.py", "w").write(MT_RUN)
    json.dump(jobs, open(f"{TMP}/mt_jobs.json", "w"))
    run([py, f"{TMP}/mt_run.py", MT_REPO, OUT, f"{TMP}/mt_jobs.json"], check=False,
        env={**os.environ, "CUDA_VISIBLE_DEVICES": "0"})


def main():
    T0 = time.time()
    os.makedirs(OUT, exist_ok=True)
    run(["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv"], check=False)
    import torch
    if not torch.cuda.is_available():
        raise SystemExit("no GPU in this session")
    summary = {"mode": CONFIG["mode"], "gpu": torch.cuda.get_device_name(0), "gpus": torch.cuda.device_count()}
    try:
        if CONFIG["mode"] == "library":
            summary["exit"] = stage_library(T0 + 60 * CONFIG.get("budget_min", 680))
        else:
            stage_lipsync()
    except Exception as e:
        summary["error"] = f"{type(e).__name__}: {str(e)[:300]}"
    summary["session_s"] = round(time.time() - T0)
    if os.path.exists(f"{OUT}/results.jsonl"):
        summary["clips"] = [json.loads(l) for l in open(f"{OUT}/results.jsonl")]
    json.dump(summary, open(f"{OUT}/results.json", "w"), indent=2)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "encode":
        wan_encode()
    elif len(sys.argv) > 1 and sys.argv[1] == "wan":
        wan_worker(int(sys.argv[2]), [k for k in sys.argv[3].split(",") if k], float(sys.argv[4]))
    else:
        main()
