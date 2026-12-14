"""Build a 9:16 character intro Short from a spec JSON (free tools only).

Photo + slow zoom, edge-tts Hinglish voice, burned-in captions, synth dhol, end card.
No lip-sync yet. Usage:  python video/make_intro.py video/specs/01-seth-ji.json
"""
import asyncio, json, os, subprocess, sys, wave
import numpy as np
import edge_tts, imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FF = imageio_ffmpeg.get_ffmpeg_exe()
SR = 44100
W, H, FPS = 1080, 1920, 30
FONT_B = os.environ.get("FONT_B", "C:/Windows/Fonts/arialbd.ttf")
FONT_X = os.environ.get("FONT_X", "C:/Windows/Fonts/seguibl.ttf")
FONT_EMOJI = os.environ.get("FONT_EMOJI", "C:/Windows/Fonts/seguiemj.ttf")
LEAD, GAP, TAIL_END = 0.8, 0.28, 2.8


def ff(*args):
    subprocess.run([FF, "-y", "-loglevel", "error", *args], check=True)


def read_wav(p):
    with wave.open(p) as w:
        a = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
    return a


def write_wav(p, a):
    a = np.clip(a, -1, 1)
    with wave.open(p, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((a * 32767).astype(np.int16).tobytes())


async def tts(text, voice, rate, pitch, out):
    """edge-tts with a voice cache in the repo (voice/), plus retries.
    The cloud runner's IP is sometimes refused by the service, so lines made once are reused."""
    import hashlib, shutil, time
    key = hashlib.sha1(f"{voice}|{rate}|{pitch}|{text}".encode()).hexdigest()[:16]
    cache = os.path.join(ROOT, "voice", key + ".mp3")
    if os.path.exists(cache):
        shutil.copy(cache, out); return
    for attempt in range(5):
        try:
            await edge_tts.Communicate(text, voice, rate=rate, pitch=pitch).save(out)
            os.makedirs(os.path.dirname(cache), exist_ok=True); shutil.copy(out, cache); return
        except Exception as e:
            print("tts retry", attempt + 1, type(e).__name__, flush=True)
            await asyncio.sleep(5 * (attempt + 1))
    raise RuntimeError("edge-tts failed after retries")


def dhol(n):
    """Simple synthesized dhol loop (dha on beats, ta on off-beats), ~104 BPM."""
    t = np.arange(int(0.35 * SR)) / SR
    rng = np.random.default_rng(7)
    f = 95 * np.exp(-t * 6) + 48
    dha = (np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 9) + 0.25 * rng.standard_normal(t.size) * np.exp(-t * 40))
    ta = (0.5 * np.sin(2 * np.pi * 420 * t) * np.exp(-t * 30) + 0.4 * rng.standard_normal(t.size) * np.exp(-t * 55))
    beat = 60 / 104
    out = np.zeros(n + dha.size)
    pattern = [(0, dha, 1.0), (0.5, ta, 0.7), (0.75, ta, 0.5), (1, dha, 0.8), (1.5, ta, 0.7), (1.75, dha, 0.6)]
    bar = 2 * beat
    k = 0
    while k * bar * SR < n:
        for off, s, g in pattern:
            i = int((k * bar + off * beat) * SR)
            if i < n:
                out[i:i + s.size] += g * s
        k += 1
    return out[:n] / np.max(np.abs(out))


def text_block(lines, font, size, fill, stroke=6, box=None, width=W, pad=28):
    fnt = ImageFont.truetype(font, size)
    d0 = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    # wrap each line to fit
    wrapped = []
    for ln in lines:
        words, cur = ln.split(), ""
        for wd in words:
            test = (cur + " " + wd).strip()
            if d0.textlength(test, font=fnt) > width - 2 * pad - 80 and cur:
                wrapped.append(cur); cur = wd
            else:
                cur = test
        wrapped.append(cur)
    lh = int(size * 1.22)
    h = lh * len(wrapped) + 2 * pad
    img = Image.new("RGBA", (width, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    if box:
        tw = max(d.textlength(x, font=fnt) for x in wrapped)
        x0 = (width - tw) / 2 - pad
        d.rounded_rectangle([x0, 0, width - x0, h], radius=30, fill=box)
    for i, ln in enumerate(wrapped):
        tw = d.textlength(ln, font=fnt)
        d.text(((width - tw) / 2, pad + i * lh), ln, font=fnt, fill=fill, stroke_width=stroke, stroke_fill=(0, 0, 0, 255))
    return img


def main(spec_path):
    spec = json.load(open(spec_path, encoding="utf-8"))
    out_dir = os.path.join(ROOT, "video", "out", spec["slug"])
    tmp = os.path.join(out_dir, "tmp"); os.makedirs(tmp, exist_ok=True)

    # 1. voice, line by line, so caption timings are exact
    segs, t, cues = [], LEAD, []
    for i, (hi, roman) in enumerate(spec["lines"]):
        mp3 = os.path.join(tmp, f"l{i}.mp3"); wav = os.path.join(tmp, f"l{i}.wav")
        asyncio.run(tts(hi, spec["voice"], spec["rate"], spec["pitch"], mp3))
        ff("-i", mp3, "-ac", "1", "-ar", str(SR), wav)
        a = read_wav(wav)
        nz = np.where(np.abs(a) > 0.01)[0]
        a = a[max(nz[0] - 800, 0): nz[-1] + 1600] if nz.size else a
        cues.append((t, t + a.size / SR, roman))
        segs.append((t, a))
        t += a.size / SR + (0.45 if i == 0 else GAP)
    voice_end = t
    total = voice_end + TAIL_END
    n = int(total * SR)
    voice = np.zeros(n)
    for st, a in segs:
        i = int(st * SR); voice[i:i + a.size] += a
    voice *= 0.92 / np.max(np.abs(voice))

    # 2. music bed: loud at the entry and on the end card, low under the voice
    m = dhol(n)
    env = np.full(n, 0.10)
    env[: int(LEAD * SR)] = 0.55
    ramp = int(0.4 * SR)
    env[int(LEAD * SR): int(LEAD * SR) + ramp] = np.linspace(0.55, 0.10, ramp)
    e0 = int(voice_end * SR)
    env[e0:] = 0.45
    env[e0 - ramp: e0] = np.linspace(0.10, 0.45, ramp)
    fade = int(0.6 * SR); env[-fade:] *= np.linspace(1, 0, fade)
    mix = voice + m * env
    audio = os.path.join(tmp, "mix.wav")
    write_wav(audio, mix / max(1.0, np.max(np.abs(mix)) / 0.95))

    # 3. overlays (PNG) with on-screen time ranges
    overlays = []
    name = text_block([spec["name"]], FONT_X, 66, (255, 214, 90, 255), box=(110, 20, 20, 215))
    role = text_block([spec["role"]], FONT_B, 42, (255, 255, 255, 255), stroke=4)
    plate = Image.new("RGBA", (W, name.height + role.height), (0, 0, 0, 0))
    plate.paste(name, (0, 0), name); plate.paste(role, (0, name.height), role)
    mi = next((i for i, c in enumerate(cues) if c[2].lower().startswith("main hoon")), 1)
    overlays.append((plate, spec.get("plate_y", 60), LEAD, cues[mi][1] + GAP))
    for st, en, roman in cues:
        cap = text_block([roman], FONT_B, 68, (255, 255, 255, 255), stroke=7, box=(0, 0, 0, 140))
        overlays.append((cap, 1380, st, en + GAP * 0.8))
    # end card: dark veil + title
    ec = Image.new("RGBA", (W, H), (20, 6, 6, 185))
    l1 = text_block([spec["endcard"][0]], FONT_X, 120, (255, 205, 70, 255), stroke=8)
    l2 = text_block([spec["endcard"][1]], FONT_B, 54, (255, 255, 255, 255), stroke=5)
    l3 = text_block([spec["endcard"][2] + "  |  Subscribe"], FONT_B, 58, (255, 255, 255, 255), stroke=5, box=(200, 20, 20, 255))
    y = 700
    for im in (l1, l2, l3):
        ec.paste(im, (0, y), im); y += im.height + 30
    overlays.append((ec, 0, voice_end, total + 1))
    paths = []
    for k, (im, y, st, en) in enumerate(overlays):
        p = os.path.join(tmp, f"ov{k}.png"); im.save(p); paths.append((p, y, st, en))

    # 4. background: cover-crop to 9:16 at 2x, soft slow zoom
    src = Image.open(os.path.join(ROOT, spec["image"])).convert("RGB")
    ins = spec.get("inset", 0)
    if ins:
        iw, ih = src.size; src = src.crop((int(iw * ins), int(ih * ins), int(iw * (1 - ins)), int(ih * (1 - ins))))
    sw, sh = src.size; scale = max(2 * W / sw, 2 * H / sh)
    big = src.resize((round(sw * scale), round(sh * scale)), Image.LANCZOS)
    l, tp = (big.width - 2 * W) // 2, (big.height - 2 * H) // 2
    bg = os.path.join(tmp, "bg.png"); big.crop((l, tp, l + 2 * W, tp + 2 * H)).save(bg)
    frames = int(total * FPS) + 1

    inputs = ["-loop", "1", "-framerate", str(FPS), "-i", bg, "-i", audio]
    for p, *_ in paths:
        inputs += ["-loop", "1", "-framerate", str(FPS), "-i", p]
    fc = [f"[0:v]zoompan=z='1+0.13*on/{frames}':x='iw/2-(iw/zoom/2)':y='ih*0.42-(ih/zoom*0.42)':d={frames}:s={W}x{H}:fps={FPS},format=yuva420p[v0]"]
    last = "v0"
    for k, (p, y, st, en) in enumerate(paths):
        fade_in = f"fade=t=in:st={st:.2f}:d=0.18:alpha=1"
        fc.append(f"[{k + 2}:v]format=rgba,{fade_in}[o{k}]")
        fc.append(f"[{last}][o{k}]overlay=0:{y}:enable='between(t,{st:.2f},{en:.2f})'[v{k + 1}]")
        last = f"v{k + 1}"
    fc.append(f"[{last}]format=yuv420p[vout]")
    out = os.path.join(out_dir, f"{spec['slug']}.mp4")
    ff(*inputs, "-filter_complex", ";".join(fc), "-map", "[vout]", "-map", "1:a",
       "-t", f"{total:.2f}", "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-r", str(FPS),
       "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", out)
    json.dump({"duration": round(total, 2), "cues": cues}, open(os.path.join(out_dir, "cues.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(out, round(total, 2), "s")


if __name__ == "__main__":
    main(sys.argv[1])
