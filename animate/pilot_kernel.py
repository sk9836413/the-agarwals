# Kaggle GPU kernel (T4 x2), PILOT ONLY: talking + moving character clips for The Agarwals.
# Two methods side by side, for the same two medium shots (animate/pilot/*.png) and voice lines (tests/lipsync/*.wav):
#   A. Wan 2.2 TI2V-5B image-to-video (Apache-2.0) makes a 5 s clip with body/hand/head motion, then
#      MuseTalk 1.5 (MIT; weights allow commercial use) replaces the mouth so it follows the voice line.
#   B. EchoMimicV3-Flash (Apache-2.0, 1.3B on Wan2.1-Fun-1.3B-InP): audio + image -> half-body talking video directly.
# Inputs are fetched from the public repo; outputs go to /kaggle/working/out (+ results.json). Holds no secret.
import glob, json, os, shutil, subprocess, sys, time, urllib.request

PILOT_KERNEL = True  # marker used by self_path()
RAW = "https://raw.githubusercontent.com/sk9836413/the-agarwals/main"
WORK = "/kaggle/working"
OUT = f"{WORK}/out"
TMP = "/kaggle/tmp" if os.path.isdir("/kaggle/tmp") else "/tmp"
os.environ.setdefault("HF_HOME", f"{TMP}/hf")
INP = f"{TMP}/inp"
BUDGET_MIN = 170  # whole session; method B gets what is left after A

WAN = "Wan-AI/Wan2.2-TI2V-5B-Diffusers"
W, H, FPS, FRAMES, STEPS = 576, 1024, 24, 121, 30
# Face boxes (x1, y1, x2, y2 on the 576x1024 start frame) and a lips-only blend ellipse (cx, cy, rx, ry as box fractions).
JOBS = [
    {"id": "golu", "image": "animate/pilot/golu.png", "audio": "tests/lipsync/golu.wav", "seed": 7,
     "box": [200, 190, 385, 395], "mask": [0.5, 0.62, 0.27, 0.17],
     "prompt": "A cute chubby 3D animated cartoon Indian boy in a yellow kurta talks excitedly to the camera in his "
               "family's sweet shop, clear natural mouth movement, lively expressive face, small head nods, he lifts the "
               "calculator and gestures with his free hand, slight body sway, background stays still, soft warm light, "
               "Pixar-like 3D animation, smooth motion"},
    {"id": "seth", "image": "animate/pilot/seth.png", "audio": "tests/lipsync/seth.wav", "seed": 11,
     "box": [200, 205, 380, 400], "mask": [0.5, 0.58, 0.25, 0.16],
     "prompt": "A jolly 3D animated cartoon Indian grandfather with an orange turban, round glasses and a grey moustache "
               "sits cross-legged and talks warmly to the camera, clear natural mouth movement under the moustache, "
               "small head nods, he taps the red ledger book and gestures with one open hand, slight body sway, "
               "background stays still, soft warm light, Pixar-like 3D animation, smooth motion"},
]
NEG = ("text, letters, words, watermark, logo, subtitles, deformed face, distorted face, asymmetric eyes, extra fingers, "
       "deformed hands, extra limbs, blurry, low quality, jpeg artifacts, flicker, static frame, overexposed, ugly, morphing, "
       "melting, sudden flash, scene cut, camera shake, changing face, "
       "色调艳丽，过曝，静态，细节模糊不清，字幕，最差质量，低质量，JPEG压缩残留，丑陋的，残缺的，多余的手指，画得不好的手部，"
       "画得不好的脸部，畸形的，毁容的，形态畸形的肢体，手指融合，静止不动的画面，杂乱的背景")


# All shell commands below are built from constants in this file (no outside input).
def sh(cmd, check=True):
    print("+", cmd, flush=True)
    return subprocess.run(cmd, shell=True, check=check)


def self_path():
    f = globals().get("__file__")
    if f and os.path.exists(f):
        return os.path.abspath(f)
    for c in glob.glob("/kaggle/src/**/*.py", recursive=True) + glob.glob("/kaggle/**/*.py", recursive=True):
        if "PILOT_KERNEL = True" in open(c, errors="ignore").read():
            return c
    raise SystemExit("cannot locate this script")


def log(rec):
    print(json.dumps(rec), flush=True)
    with open(f"{OUT}/results.jsonl", "a") as f:
        f.write(json.dumps(rec) + "\n")


# ---------------- A1: Wan 2.2 TI2V-5B motion clips ----------------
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

    neg = enc(NEG)
    torch.save({j["id"]: {"pos": enc(j["prompt"]), "neg": neg} for j in JOBS}, f"{TMP}/emb.pt")


def wan_worker(gpu, ids):
    import numpy as np, torch
    from diffusers import AutoencoderKLWan, WanImageToVideoPipeline, WanTransformer3DModel
    from diffusers.utils import export_to_video, load_image
    emb = torch.load(f"{TMP}/emb.pt", weights_only=True)
    t0 = time.time()
    tr = WanTransformer3DModel.from_pretrained(WAN, subfolder="transformer", torch_dtype=torch.float16)
    # fp16 weights (10 GB) + activations do not fit a 15 GB T4: store as fp8, compute each layer in fp16.
    tr.enable_layerwise_casting(storage_dtype=torch.float8_e4m3fn, compute_dtype=torch.float16)
    vae = AutoencoderKLWan.from_pretrained(WAN, subfolder="vae", torch_dtype=torch.float32)
    pipe = WanImageToVideoPipeline.from_pretrained(WAN, transformer=tr, vae=vae, text_encoder=None, image_encoder=None,
                                                   image_processor=None, torch_dtype=torch.float16)
    pipe.vae.enable_tiling()
    pipe.enable_model_cpu_offload()
    open(f"{TMP}/ready-{gpu}", "w").write("1")
    print(f"[gpu{gpu}] wan loaded in {time.time() - t0:.0f}s", flush=True)
    jobs = {j["id"]: j for j in JOBS}
    for cid in ids:
        j = jobs[cid]
        img = load_image(f"{INP}/{j['image']}").convert("RGB").resize((W, H))
        torch.cuda.reset_peak_memory_stats(); s = time.time()
        try:
            fr = pipe(image=img, prompt_embeds=emb[cid]["pos"].to("cuda", torch.float16),
                      negative_prompt_embeds=emb[cid]["neg"].to("cuda", torch.float16), height=H, width=W,
                      num_frames=FRAMES, num_inference_steps=STEPS, guidance_scale=5.0,
                      generator=torch.Generator("cuda").manual_seed(j["seed"]), output_type="np").frames[0]
        except Exception as e:
            log({"stage": "wan", "id": cid, "ok": False, "error": f"{type(e).__name__}: {str(e)[:300]}"})
            torch.cuda.empty_cache(); continue
        secs = time.time() - s
        bad = bool(np.isnan(fr).any() or fr.max() < 0.02)
        export_to_video(list(np.nan_to_num(fr)), f"{OUT}/A-motion-{cid}.mp4", fps=FPS)
        log({"stage": "wan", "id": cid, "ok": not bad, "seconds": round(secs), "frames": FRAMES,
             "peak_vram_gb": round(torch.cuda.max_memory_allocated() / 2**30, 2)})


def stage_wan():
    s = time.time()
    sh(f"{sys.executable} -m pip install -q -U 'diffusers>=0.35.1' 'transformers>=4.51,<5' accelerate ftfy imageio-ffmpeg")
    from huggingface_hub import snapshot_download
    snapshot_download(WAN, allow_patterns=["model_index.json", "scheduler/*", "tokenizer/*", "text_encoder/*", "transformer/*", "vae/*"])
    t_dl = time.time() - s
    subprocess.run([sys.executable, self_path(), "encode"], check=True)
    procs = []
    for g, ids in enumerate([["golu"], ["seth"]]):
        procs.append(subprocess.Popen([sys.executable, self_path(), "wan", str(g), ",".join(ids)],
                                      env={**os.environ, "CUDA_VISIBLE_DEVICES": str(g)}))
        while procs[-1].poll() is None and not os.path.exists(f"{TMP}/ready-{g}"):
            time.sleep(5)  # load one at a time so CPU RAM never holds two checkpoints at once
    codes = [p.wait() for p in procs]
    return {"download_s": round(t_dl), "total_s": round(time.time() - s), "exit": codes}


# ---------------- A2: MuseTalk 1.5 lip-sync on the Wan clips ----------------
MT_REPO, MT_VENV = f"{TMP}/MuseTalk", f"{TMP}/venv-mt"
MT_RUN = r'''
import json, os, sys, time, cv2, numpy as np, torch
REPO, OUT, INP = sys.argv[1], sys.argv[2], sys.argv[3]
jobs = json.load(open(sys.argv[4]))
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
    jid = job["id"]; t0 = time.time()
    try:
        frames, fps = read(f"{OUT}/A-motion-{jid}.mp4"); Hh, Ww = frames[0].shape[:2]
        boxes, match = track(frames, job["box"])
        feats, n = ap.get_audio_feature(f"{INP}/{job['audio']}")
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
        raw = f"{OUT}/{jid}-raw.avi"
        vw = cv2.VideoWriter(raw, cv2.VideoWriter_fourcc(*"MJPG"), fps, (Ww, Hh))
        for i, face in enumerate(outs):
            f = fc[i % len(fc)].copy(); x1, y1, x2, y2 = bc[i % len(bc)]; y2 = min(Hh, y2 + 10)
            face = cv2.resize(face.astype(np.uint8), (x2 - x1, y2 - y1), interpolation=cv2.INTER_LANCZOS4)
            m = blend_mask(x2 - x1, y2 - y1, job["mask"]); face = enhance(face, f[y1:y2, x1:x2], m); mm = m[..., None]
            f[y1:y2, x1:x2] = (face * mm + f[y1:y2, x1:x2] * (1 - mm)).astype(np.uint8); vw.write(f)
        vw.release()
        os.system(f"ffmpeg -v error -y -i {raw} -i {INP}/{job['audio']} -c:v libx264 -crf 17 -pix_fmt yuv420p -c:a aac "
                  f"-shortest {OUT}/A-lipsync-{jid}.mp4 && rm {raw}")
        rec = {"stage": "musetalk", "id": jid, "ok": os.path.exists(f"{OUT}/A-lipsync-{jid}.mp4"), "frames": len(outs),
               "seconds": round(time.time() - t0, 1), "track_match": round(match, 3)}
    except Exception as e:
        rec = {"stage": "musetalk", "id": jid, "ok": False, "error": f"{type(e).__name__}: {str(e)[:300]}"}
    print(json.dumps(rec), flush=True)
    open(f"{OUT}/results.jsonl", "a").write(json.dumps(rec) + "\n")
'''


def stage_musetalk():
    s = time.time()
    jobs = [j for j in JOBS if os.path.exists(f"{OUT}/A-motion-{j['id']}.mp4")]
    if not jobs:
        return {"skipped": "no Wan clips"}
    sh(f"{sys.executable} -m pip install -q uv")
    sh(f"git clone -q --depth 1 https://github.com/TMElyralab/MuseTalk {MT_REPO}")
    sh(f"uv venv -q -p 3.10 {MT_VENV}")
    sh(f"uv pip install -q -p {MT_VENV}/bin/python torch==2.0.1 torchvision==0.15.2 --index-url https://download.pytorch.org/whl/cu118")
    sh(f"uv pip install -q -p {MT_VENV}/bin/python diffusers==0.30.2 accelerate==0.28.0 transformers==4.39.2 huggingface_hub==0.30.2 "
       f"numpy==1.23.5 opencv-python-headless==4.9.0.80 librosa==0.11.0 soundfile einops omegaconf")
    open(f"{TMP}/mt_dl.py", "w").write(
        "from huggingface_hub import snapshot_download as s\n"
        f"s('TMElyralab/MuseTalk', local_dir='{MT_REPO}/models', allow_patterns=['musetalkV15/*'])\n"
        f"s('stabilityai/sd-vae-ft-mse', local_dir='{MT_REPO}/models/sd-vae', allow_patterns=['config.json','diffusion_pytorch_model.bin'])\n"
        f"s('openai/whisper-tiny', local_dir='{MT_REPO}/models/whisper', allow_patterns=['config.json','pytorch_model.bin','preprocessor_config.json'])\n")
    sh(f"{MT_VENV}/bin/python {TMP}/mt_dl.py")
    open(f"{TMP}/mt_run.py", "w").write(MT_RUN)
    json.dump(jobs, open(f"{TMP}/mt_jobs.json", "w"))
    subprocess.run([f"{MT_VENV}/bin/python", f"{TMP}/mt_run.py", MT_REPO, OUT, INP, f"{TMP}/mt_jobs.json"],
                   env={**os.environ, "CUDA_VISIBLE_DEVICES": "0"})
    return {"total_s": round(time.time() - s)}


# ---------------- B: EchoMimicV3-Flash ----------------
EM_REPO = f"{TMP}/echomimic_v3"
EM_COMMIT = "main"


def stage_echomimic(deadline):
    s = time.time()
    shutil.rmtree(f"{TMP}/hf/hub/models--Wan-AI--Wan2.2-TI2V-5B-Diffusers", ignore_errors=True)  # disk for B's weights
    sh(f"git clone -q https://github.com/antgroup/echomimic_v3 {EM_REPO}")
    sh(f"git -C {EM_REPO} checkout -q {EM_COMMIT}")
    sh(f"{sys.executable} -m pip install -q decord librosa 'moviepy==2.2.1' pyloudnorm omegaconf einops timm ftfy func_timeout "
       f"torchdiffeq torchsde SentencePiece 'imageio[ffmpeg]' 'imageio[pyav]'")
    from huggingface_hub import snapshot_download
    M = f"{TMP}/em"
    snapshot_download("alibaba-pai/Wan2.1-Fun-V1.1-1.3B-InP", local_dir=f"{M}/Wan2.1-Fun-V1.1-1.3B-InP")
    snapshot_download("TencentGameMate/chinese-wav2vec2-base", local_dir=f"{M}/chinese-wav2vec2-base",
                      allow_patterns=["config.json", "preprocessor_config.json", "pytorch_model.bin"])
    snapshot_download("BadToBest/EchoMimicV3", local_dir=f"{M}/flash", allow_patterns=["echomimicv3-flash-pro/*"])
    t_dl = time.time() - s
    # The script moves the whole pipeline (incl. the 11 GB UMT5 encoder) to the GPU: on a 15 GB T4 offload instead.
    src = open(f"{EM_REPO}/infer_flash.py").read()
    src = src.replace("pipeline.to(device=device)", "pipeline.enable_model_cpu_offload(device=device)")
    open(f"{EM_REPO}/infer_flash_t4.py", "w").write(src)
    procs = []
    for g, j in enumerate(JOBS):
        cmd = (f"cd {EM_REPO} && CUDA_VISIBLE_DEVICES={g} {sys.executable} infer_flash_t4.py --image_path {INP}/{j['image']} "
               f"--audio_path {INP}/{j['audio']} --prompt \"{j['prompt']}\" --num_inference_steps 8 --config_path config/config.yaml "
               f"--model_name {M}/Wan2.1-Fun-V1.1-1.3B-InP --transformer_path {M}/flash/echomimicv3-flash-pro/diffusion_pytorch_model.safetensors "
               f"--wav2vec_model_dir {M}/chinese-wav2vec2-base --save_path {TMP}/em-out-{j['id']} --sampler_name Flow_Unipc "
               f"--video_length 161 --guidance_scale 6.0 --audio_guidance_scale 3.0 --audio_scale 1.0 --neg_scale 1.0 --neg_steps 0 "
               f"--seed {j['seed']} --enable_teacache --teacache_threshold 0.1 --num_skip_start_steps 5 --weight_dtype float16 "
               f"--sample_size 768 768 --fps 25 --shift 5.0 > {OUT}/B-{j['id']}.log 2>&1")
        procs.append((j, time.time(), subprocess.Popen(cmd, shell=True)))
    while any(p.poll() is None for _, _, p in procs) and time.time() < deadline:
        time.sleep(15)
    for j, t0, p in procs:
        if p.poll() is None:
            p.kill()
        hits = glob.glob(f"{TMP}/em-out-{j['id']}/*_output.mp4")
        if hits:
            shutil.copy(hits[0], f"{OUT}/B-echomimic-{j['id']}.mp4")
        tail = open(f"{OUT}/B-{j['id']}.log", errors="ignore").read()[-600:]
        log({"stage": "echomimic", "id": j["id"], "ok": bool(hits), "exit": p.returncode, "seconds": round(time.time() - t0),
             **({} if hits else {"log_tail": tail})})
    return {"download_s": round(t_dl), "total_s": round(time.time() - s)}


def main():
    T0 = time.time()
    os.makedirs(OUT, exist_ok=True)
    sh("nvidia-smi --query-gpu=name,memory.total --format=csv", check=False)
    sh(f"df -h {TMP} {WORK}", check=False)
    import torch
    if not torch.cuda.is_available():
        raise SystemExit("no GPU in this session")
    for j in JOBS:
        for k in ("image", "audio"):
            os.makedirs(os.path.dirname(f"{INP}/{j[k]}"), exist_ok=True)
            urllib.request.urlretrieve(f"{RAW}/{j[k]}", f"{INP}/{j[k]}")
    summary = {"gpu": torch.cuda.get_device_name(0), "gpus": torch.cuda.device_count()}
    for name, fn in (("wan", stage_wan), ("musetalk", stage_musetalk)):
        try:
            summary[name] = fn()
        except Exception as e:
            summary[name] = {"error": f"{type(e).__name__}: {str(e)[:300]}"}
    try:
        summary["echomimic"] = stage_echomimic(T0 + 60 * BUDGET_MIN)
    except Exception as e:
        summary["echomimic"] = {"error": f"{type(e).__name__}: {str(e)[:300]}"}
    summary["session_s"] = round(time.time() - T0)
    if os.path.exists(f"{OUT}/results.jsonl"):
        summary["clips"] = [json.loads(l) for l in open(f"{OUT}/results.jsonl")]
    json.dump(summary, open(f"{OUT}/results.json", "w"), indent=2)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "encode":
        wan_encode()
    elif len(sys.argv) > 1 and sys.argv[1] == "wan":
        wan_worker(int(sys.argv[2]), sys.argv[3].split(","))
    else:
        main()
