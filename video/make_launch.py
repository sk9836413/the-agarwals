"""Build the one-video comedy launch Short from video/specs/launch.json.

Layout: blurred banner background, show title on top, a "camera" panel cropped
from the family banner on whoever is talking, name tag + caption below.
Voices: edge-tts (pitch/rate per character). SFX and dhol are synthesized.
Usage: python video/make_launch.py video/specs/launch.json [--prep]
Talking clips: a line spoken on its own close-up (shot == who) can be a moving, lip-synced clip made on the GPU
(animate/): `--prep` writes each such line's trimmed voice (tmp/t<i>.wav) and talk_jobs.json, then stops. A build that
finds video/out/<slug>/talk/l<i>.mp4 (or $TALK_DIR/l<i>.mp4) plays that clip full-screen under the captions;
any line without a clip keeps the still panel.
"""
import asyncio, json, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageEnhance
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_intro import ROOT, SR, W, H, FPS, FONT_B, FONT_X, FONT_EMOJI, ff, read_wav, write_wav, tts, dhol, text_block

PANEL_Y, PANEL_W, PANEL_H = 320, 1080, 1100
CROP_W, CROP_H, CROP_Y = 780, 864, 113   # window inside the 2720x1530 banner (above the banner's own title)
GAP, PUNCH = 0.14, 0.62
MONT = 0.6


def noise(n, rng):
    return rng.standard_normal(n)


def sfx(kind):
    rng = np.random.default_rng(3)
    t = lambda s: np.arange(int(s * SR)) / SR
    if kind == "whoosh":
        x = t(0.35); n = noise(x.size, rng)
        n = np.convolve(n, np.ones(12) / 12, "same")
        return 0.35 * n * np.sin(np.pi * x / x[-1]) ** 2
    if kind == "rim":  # ba-dum-tss
        out = np.zeros(int(0.9 * SR))
        def drum(f, dur, g):
            x = t(dur); return g * (np.sin(2 * np.pi * f * x) * np.exp(-x * 25) + 0.5 * noise(x.size, rng) * np.exp(-x * 45))
        b1, b2 = drum(180, 0.15, 0.7), drum(120, 0.18, 0.8)
        out[:b1.size] += b1; i = int(0.16 * SR); out[i:i + b2.size] += b2
        x = t(0.55); cym = 0.35 * noise(x.size, rng) * np.exp(-x * 6)
        cym = cym - np.convolve(cym, np.ones(4) / 4, "same")  # crude high-pass
        i = int(0.34 * SR); out[i:i + cym.size] += cym[: out.size - i]
        return out
    if kind == "roll":  # snare drum roll, rising
        x = t(1.3); out = np.zeros(x.size)
        for k in range(0, x.size, int(SR / 22)):
            seg = noise(int(0.04 * SR), rng) * np.exp(-np.arange(int(0.04 * SR)) / SR * 60)
            out[k:k + seg.size] += seg[: out.size - k] * (0.15 + 0.35 * k / x.size)
        return out
    if kind == "crash":
        x = t(1.6); c = noise(x.size, rng) * np.exp(-x * 2.5)
        return 0.45 * (c - np.convolve(c, np.ones(3) / 3, "same")) + 0.3 * np.sin(2 * np.pi * 70 * x) * np.exp(-x * 8)
    return np.zeros(1)


def rounded(im, r):
    m = Image.new("L", im.size, 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, im.width - 1, im.height - 1], r, fill=255)
    out = Image.new("RGBA", im.size); out.paste(im, (0, 0), m); return out


def main(path, prep=False):
    spec = json.load(open(path, encoding="utf-8"))
    out_dir = os.path.join(ROOT, "video", "out", spec["slug"]); tmp = os.path.join(out_dir, "tmp"); os.makedirs(tmp, exist_ok=True)
    talk_dir = os.environ.get("TALK_DIR") or os.path.join(out_dir, "talk")
    talk_jobs = []
    banner = Image.open(os.path.join(ROOT, spec["banner"])).convert("RGB")
    bw, bh = banner.size
    # background: cover-crop, blur, darken
    s = max(W / bw, H / bh); bg = banner.resize((round(bw * s), round(bh * s)))
    l = (bg.width - W) // 2; bg = bg.crop((l, 0, l + W, H)).filter(ImageFilter.GaussianBlur(28))
    bg = ImageEnhance.Brightness(bg).enhance(0.42).convert("RGBA")
    title = text_block(["THE AGARWALS"], FONT_X, 92, (255, 205, 70, 255), stroke=8)
    badge = text_block([spec.get("badge", "LAUNCH SHOW")], FONT_B, 40, (255, 255, 255, 255), stroke=3, box=(190, 20, 20, 255))
    gold = (226, 172, 60, 255)

    def portrait(c):
        pw, ph = PANEL_W - 40, PANEL_H - 40
        img = c.get("img")
        if img and os.path.exists(os.path.join(ROOT, img)):
            p = Image.open(os.path.join(ROOT, img)).convert("RGB")
            iw, ih = p.size; ch = int(iw * ph / pw); y0 = int(ih * 0.035)
            return p.crop((0, y0, iw, y0 + ch)).resize((pw, ph), Image.LANCZOS)
        cw = int(CROP_H * pw / ph); x0 = min(max(c["x"] - cw // 2, 0), bw - cw)
        return banner.crop((x0, CROP_Y, x0 + cw, CROP_Y + CROP_H)).resize((pw, ph), Image.LANCZOS)

    def frame(line, first_seen):
        im = bg.copy()
        im.paste(title, (0, 70), title); im.paste(badge, (0, 70 + title.height - 18), badge)
        shot = line["shot"]
        if shot == "wide":
            wide = banner.resize((W - 40, round((W - 40) * bh / bw)), Image.LANCZOS)
            y = PANEL_Y + (PANEL_H - wide.height) // 2
            ImageDraw.Draw(im).rounded_rectangle([14, y - 6, W - 14, y + wide.height + 6], 26, fill=gold)
            w2 = rounded(wide, 22); im.paste(w2, (20, y), w2)
        elif shot.startswith("card:"):
            a, b = shot[5:].split("|")
            cimg = line.get("img")
            if cimg and os.path.exists(os.path.join(ROOT, cimg)):
                ph_ = ImageEnhance.Brightness(portrait({"img": cimg})).enhance(0.55)
                ImageDraw.Draw(im).rounded_rectangle([14, PANEL_Y - 6, W - 14, PANEL_Y + PANEL_H - 34], 26, fill=gold)
                c2 = rounded(ph_, 22); im.paste(c2, (20, PANEL_Y), c2)
            else:
                ImageDraw.Draw(im).rounded_rectangle([40, PANEL_Y + 150, W - 40, PANEL_Y + PANEL_H - 150], 40, fill=(35, 10, 10, 235), outline=gold, width=6)
            t1 = text_block([a], FONT_X, 120, (255, 205, 70, 255), stroke=6)
            t2 = text_block([b], FONT_B, 58, (255, 255, 255, 255), stroke=4)
            t3 = text_block(["(jald aayenge... shaayad)"], FONT_B, 44, (255, 190, 190, 255), stroke=3)
            y = PANEL_Y + 330
            for t in (t1, t2, t3):
                im.paste(t, (0, y), t); y += t.height + 20
        else:
            crop = portrait(spec["cast"][shot])
            ImageDraw.Draw(im).rounded_rectangle([14, PANEL_Y - 6, W - 14, PANEL_Y + PANEL_H - 34], 26, fill=gold)
            c2 = rounded(crop, 22); im.paste(c2, (20, PANEL_Y), c2)
        # name tag
        who = line["who"]; y = PANEL_Y + PANEL_H
        if who in spec["cast"]:
            c = spec["cast"][who]
            tag = text_block([c["name"]], FONT_X, 54, (255, 214, 90, 255), stroke=4, box=(120, 20, 20, 240))
            y = PANEL_Y + PANEL_H - 30
            im.paste(tag, (0, y), tag); y += tag.height - 10
            if first_seen:
                r = text_block([c["role"]], FONT_B, 40, (255, 255, 255, 255), stroke=4)
                im.paste(r, (0, y), r)
        cap = text_block([line["en"]], FONT_B, 60 if len(line["en"]) < 70 else 54, (255, 255, 255, 255), stroke=6, box=(0, 0, 0, 165))
        cy = (y + 95 if first_seen else y + 10) if who in spec["cast"] else PANEL_Y + PANEL_H - 20
        im.paste(cap, (0, min(cy, H - cap.height - 30)), cap)
        if line.get("sfx") in ("rim", "crash"):
            try:
                ef = ImageFont.truetype(FONT_EMOJI, 109)
                st = Image.new("RGBA", (400, 160), (0, 0, 0, 0))
                ImageDraw.Draw(st).text((10, 10), "\U0001F602\U0001F602", font=ef, embedded_color=True)
                st = st.rotate(-12, expand=True, resample=Image.BICUBIC)
                im.paste(st, (W - st.width - 10, PANEL_Y + 10), st)
            except Exception as e:
                print("emoji skipped", e)
        return im

    def obase():
        """Transparent overlay with dark bands at top and bottom and the show title."""
        im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        shade = Image.new("L", (1, H)); px = shade.load()
        for yy in range(H):
            px[0, yy] = int(150 * max(0, 1 - yy / 330) + 190 * max(0, (yy - 1250) / (H - 1250)))
        im.paste(Image.new("RGBA", (W, H), (0, 0, 0, 255)), (0, 0), shade.resize((W, H)))
        t2 = title.resize((title.width * 3 // 4, title.height * 3 // 4), Image.LANCZOS)
        im.alpha_composite(t2, ((W - t2.width) // 2, 40))
        b2 = badge.resize((badge.width * 3 // 4, badge.height * 3 // 4), Image.LANCZOS)
        im.alpha_composite(b2, ((W - b2.width) // 2, 40 + t2.height - 14))
        return im

    def sticker(im):
        try:
            ef = ImageFont.truetype(FONT_EMOJI, 109)
            st = Image.new("RGBA", (400, 160), (0, 0, 0, 0))
            ImageDraw.Draw(st).text((10, 10), "\U0001F602\U0001F602", font=ef, embedded_color=True)
            st = st.rotate(-12, expand=True, resample=Image.BICUBIC)
            im.alpha_composite(st, (W - st.width - 10, 260))
        except Exception as e:
            print("emoji skipped", e)

    def gframe(line):
        """Overlay for a moving group grid or a moving card (who/caption at the bottom, card text in the middle)."""
        im = obase()
        shot = line["shot"]
        if shot.startswith("card:"):
            a, b = shot[5:].split("|")
            # the caption below already says the line, so the card keeps only the name and the joke
            ImageDraw.Draw(im).rounded_rectangle([140, 1000, W - 140, 1250], 40, fill=(25, 8, 8, 170), outline=gold, width=6)
            y = 1020
            for t_ in (text_block([a], FONT_X, 96, (255, 205, 70, 255), stroke=6),
                       text_block(["(jald aayenge... shaayad)"], FONT_B, 48, (255, 190, 190, 255), stroke=3)):
                im.alpha_composite(t_, (0, y)); y += t_.height + 20
        y = 1330
        if line["who"] in spec["cast"]:
            tag = text_block([spec["cast"][line["who"]]["name"]], FONT_X, 54, (255, 214, 90, 255), stroke=4, box=(120, 20, 20, 240))
            im.alpha_composite(tag, (0, y)); y += tag.height - 10
        cap = text_block([line["en"]], FONT_X if line["who"] == "all" else FONT_B, 96 if line["who"] == "all" else 60,
                         (255, 205, 70, 255) if line["who"] == "all" else (255, 255, 255, 255), stroke=6, box=(0, 0, 0, 165))
        im.alpha_composite(cap, (0, min(y + 10, H - cap.height - 40)))
        if line.get("sfx") in ("rim", "crash"):
            sticker(im)
        return im

    def mframe_clip(m):
        im = obase(); y = 1380
        tag = text_block([m["name"]], FONT_X, 64, (255, 214, 90, 255), stroke=4, box=(120, 20, 20, 240))
        im.alpha_composite(tag, (0, y)); y += tag.height
        r = text_block([m["tag"]], FONT_B, 52, (255, 255, 255, 255), stroke=5); im.alpha_composite(r, (0, y))
        return im

    def grid(paths, out):
        """3x3 grid of moving clips, each cover-cropped to a 9:16 tile."""
        tw, th = W // 3, H // 3; args, fl = [], []
        for k, p_ in enumerate(paths):
            args += ["-i", os.path.join(ROOT, p_)]
            fl.append(f"[{k}:v]scale={tw}:{th}:force_original_aspect_ratio=increase,crop={tw}:{th},fps={FPS},setpts=PTS-STARTPTS[g{k}]")
        lay = "|".join(f"{(k % 3) * tw}_{(k // 3) * th}" for k in range(len(paths)))
        ff(*args, "-filter_complex", ";".join(fl) + ";" + "".join(f"[g{k}]" for k in range(len(paths)))
           + f"xstack=inputs={len(paths)}:layout={lay}:fill=black,format=yuv420p", "-t", "5", "-an",
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", out)
        return out

    def tframe(line, first_seen):
        """Overlay (transparent) for a full-screen talking clip: show title, name tag, caption, sticker."""
        im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        shade = Image.new("L", (1, H)); px = shade.load()
        for yy in range(H):  # soft dark band at top and bottom so the text reads on any clip
            px[0, yy] = int(150 * max(0, 1 - yy / 330) + 190 * max(0, (yy - 1250) / (H - 1250)))
        im.paste(Image.new("RGBA", (W, H), (0, 0, 0, 255)), (0, 0), shade.resize((W, H)))
        t2 = title.resize((title.width * 3 // 4, title.height * 3 // 4), Image.LANCZOS)
        im.alpha_composite(t2, ((W - t2.width) // 2, 40))
        b2 = badge.resize((badge.width * 3 // 4, badge.height * 3 // 4), Image.LANCZOS)
        im.alpha_composite(b2, ((W - b2.width) // 2, 40 + t2.height - 14))
        c = spec["cast"][line["who"]]; y = 1330
        tag = text_block([c["name"]], FONT_X, 54, (255, 214, 90, 255), stroke=4, box=(120, 20, 20, 240))
        im.alpha_composite(tag, (0, y)); y += tag.height - 10
        if first_seen:
            r = text_block([c["role"]], FONT_B, 40, (255, 255, 255, 255), stroke=4); im.alpha_composite(r, (0, y)); y += r.height
        cap = text_block([line["en"]], FONT_B, 60 if len(line["en"]) < 70 else 54, (255, 255, 255, 255), stroke=6, box=(0, 0, 0, 165))
        im.alpha_composite(cap, (0, min(y + 10, H - cap.height - 40)))
        if line.get("sfx") in ("rim", "crash"):
            try:
                ef = ImageFont.truetype(FONT_EMOJI, 109)
                st = Image.new("RGBA", (400, 160), (0, 0, 0, 0))
                ImageDraw.Draw(st).text((10, 10), "\U0001F602\U0001F602", font=ef, embedded_color=True)
                st = st.rotate(-12, expand=True, resample=Image.BICUBIC)
                im.alpha_composite(st, (W - st.width - 10, 260))
            except Exception as e:
                print("emoji skipped", e)
        return im

    def mframe(m):
        im = bg.copy()
        im.paste(title, (0, 70), title); im.paste(badge, (0, 70 + title.height - 18), badge)
        crop = portrait({"img": m["img"]})
        ImageDraw.Draw(im).rounded_rectangle([14, PANEL_Y - 6, W - 14, PANEL_Y + PANEL_H - 34], 26, fill=gold)
        c2 = rounded(crop, 22); im.paste(c2, (20, PANEL_Y), c2)
        tag = text_block([m["name"]], FONT_X, 64, (255, 214, 90, 255), stroke=4, box=(120, 20, 20, 240))
        y = PANEL_Y + PANEL_H - 30; im.paste(tag, (0, y), tag); y += tag.height
        r = text_block([m["tag"]], FONT_B, 52, (255, 255, 255, 255), stroke=5); im.paste(r, (0, y), r)
        return im

    # audio per line
    clips, t, seen = [], 0.6, set()
    voice_track = []
    for i, ln in enumerate(spec["lines"]):
        if ln["who"] == "all":
            parts = []
            for v in ("seth", "kamla", "golu", "rajat", "pinky"):
                mp3 = os.path.join(tmp, f"a{i}{v}.mp3"); wav = mp3[:-4] + ".wav"
                vv = spec["voices"][v]; asyncio.run(tts(ln["hi"], vv[0], vv[1], vv[2], mp3)); ff("-i", mp3, "-ac", "1", "-ar", str(SR), wav)
                parts.append(read_wav(wav))
            n = max(p.size for p in parts); a = sum(np.pad(p, (0, n - p.size)) for p in parts) / 3
        else:
            vv = spec["voices"][ln["who"]]
            mp3 = os.path.join(tmp, f"l{i}.mp3"); wav = mp3[:-4] + ".wav"
            if not os.path.exists(wav):  # reuse the --prep voice so the talking clip's lips match the final audio
                asyncio.run(tts(ln["hi"], vv[0], vv[1], vv[2], mp3)); ff("-i", mp3, "-ac", "1", "-ar", str(SR), wav)
            a = read_wav(wav)
        nz = np.where(np.abs(a) > 0.01)[0]
        if nz.size: a = a[max(nz[0] - 600, 0): nz[-1] + 1500]
        pre = 1.2 if ln["sfx"] == "roll" else 0
        dur = a.size / SR + GAP + (PUNCH if ln["sfx"] in ("rim", "crash") else 0)
        first = ln["who"] in spec["cast"] and ln["who"] not in seen and ln["shot"] == ln["who"]
        if first: seen.add(ln["who"])
        clip = {"start": t, "dur": dur, "frame": frame(ln, first), "line": ln}
        if ln["who"] in spec["cast"] and ln["shot"] == ln["who"] and spec["cast"][ln["who"]].get("img"):
            tw = os.path.join(tmp, f"t{i}.wav"); write_wav(tw, a)
            talk_jobs.append({"i": i, "who": ln["who"], "img": spec["cast"][ln["who"]]["img"], "wav": os.path.relpath(tw, ROOT).replace(os.sep, "/"),
                              "seconds": round(a.size / SR, 2), "sfx": ln["sfx"]})
            tv = os.path.join(talk_dir, f"l{i}.mp4")
            if os.path.exists(tv):
                clip.update(talk=tv, frame=tframe(ln, first))
        if not prep and ln.get("grid"):
            clip.update(talk=grid(ln["grid"], os.path.join(tmp, f"grid{i}.mp4")), frame=gframe(ln))
        elif not prep and ln.get("clip") and os.path.exists(os.path.join(ROOT, ln["clip"])):
            clip.update(talk=os.path.join(ROOT, ln["clip"]), frame=gframe(ln))
        clips.append(clip)
        voice_track.append((t + 0.0, a, ln["sfx"]))
        t += dur
        for m in ln.get("montage", []):
            mc = {"start": t, "dur": m.get("dur", MONT), "frame": mframe(m), "line": {"shot": m["img"], "en": m["name"], "sfx": ""}}
            if not prep and m.get("clip") and os.path.exists(os.path.join(ROOT, m["clip"])):
                mc.update(talk=os.path.join(ROOT, m["clip"]), frame=mframe_clip(m))
            clips.append(mc)
            voice_track.append((t, np.zeros(1), "pop"))
            t += mc["dur"]
    if prep:
        json.dump({"slug": spec["slug"], "jobs": talk_jobs}, open(os.path.join(out_dir, "talk_jobs.json"), "w", encoding="utf-8"), indent=1)
        print("prep:", len(talk_jobs), "talking lines ->", os.path.join(out_dir, "talk_jobs.json")); return
    end_start = t; total = t + 2.8
    n = int(total * SR); voice = np.zeros(n + SR * 2); fx = np.zeros(n + SR * 2)
    for k, (st, a, kind) in enumerate(voice_track):
        i = int(st * SR); voice[i:i + a.size] += a
        if kind == "pop":
            w = sfx("whoosh") * 0.8; j = max(int(st * SR) - int(0.08 * SR), 0); fx[j:j + w.size] += w; continue
        if k > 0 and clips[k]["line"]["shot"] != clips[k - 1]["line"]["shot"]:
            w = sfx("whoosh"); j = max(int(st * SR) - int(0.12 * SR), 0); fx[j:j + w.size] += w
        if kind in ("rim", "crash"):
            s_ = sfx(kind); j = i + a.size; fx[j:j + s_.size] += s_
        if kind == "roll":
            s_ = sfx("roll"); j = i + a.size - int(0.2 * SR); fx[j:j + s_.size] += s_
    voice, fx = voice[:n], fx[:n]
    voice *= 0.9 / np.max(np.abs(voice))
    bed = dhol(n); env = np.full(n, 0.07); env[: int(0.6 * SR)] = 0.5; e = int(end_start * SR); env[e:] = 0.45
    fade = int(0.8 * SR); env[-fade:] *= np.linspace(1, 0, fade)
    mix = voice + 0.8 * fx + bed * env
    audio = os.path.join(tmp, "mix.wav"); write_wav(audio, mix / max(1.0, np.max(np.abs(mix)) / 0.95))

    # end card frame
    ec = bg.copy(); wide = banner.resize((W - 40, round((W - 40) * bh / bw)), Image.LANCZOS)
    w2 = rounded(wide, 22); ec.paste(w2, (20, 360), w2)
    y = 360 + wide.height + 80
    for txt, f, sz, col, box in [(spec["endcard"][1], FONT_B, 56, (255, 255, 255, 255), None),
                                 (spec["endcard"][2] + "  |  Subscribe", FONT_B, 60, (255, 255, 255, 255), (200, 20, 20, 255))]:
        b = text_block([txt], f, sz, col, stroke=5, box=box); ec.paste(b, (0, y), b); y += b.height + 40
    ec.paste(title, (0, 120), title)
    # intro card for the first 0.6s
    clips.insert(0, {"start": 0, "dur": 0.6, "frame": ec})
    clips.append({"start": end_start, "dur": total - end_start, "frame": ec})

    # video: each clip a still with a gentle push-in, concatenated
    lst = os.path.join(tmp, "clips.txt"); entries = []
    for k, c in enumerate(clips):
        p = os.path.join(tmp, f"f{k:02d}.png"); (c["frame"] if c.get("talk") else c["frame"].convert("RGB")).save(p)
        mp4 = os.path.join(tmp, f"c{k:02d}.mp4"); nf = max(int(round(c["dur"] * FPS)), 1)
        if c.get("talk"):  # moving clip, cover-cropped to 9:16, last frame held for the pause; overlay on top
            ff("-i", c["talk"], "-loop", "1", "-i", p, "-filter_complex",
               f"[0:v]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={FPS},"
               f"tpad=stop_mode=clone:stop_duration=10[v];[v][1:v]overlay=0:0,format=yuv420p",
               "-frames:v", str(nf), "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", mp4)
            entries.append(f"file '{mp4.replace(os.sep, '/')}'"); continue
        ff("-loop", "1", "-framerate", str(FPS), "-i", p, "-vf",
           f"scale=2160:3840,zoompan=z='1+0.035*on/{nf}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={nf}:s={W}x{H}:fps={FPS},format=yuv420p",
           "-frames:v", str(nf), "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", mp4)
        entries.append(f"file '{mp4.replace(os.sep, '/')}'")
    open(lst, "w").write("\n".join(entries))
    out = os.path.join(out_dir, f"{spec['slug']}.mp4")
    ff("-f", "concat", "-safe", "0", "-i", lst, "-i", audio, "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "medium",
       "-crf", "20", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", out)
    json.dump([{"t": round(c["start"], 2), "d": round(c["dur"], 2), "en": c.get("line", {}).get("en", "(card)")} for c in clips],
              open(os.path.join(out_dir, "timeline.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print(out, round(total, 1), "s")


if __name__ == "__main__":
    main(sys.argv[1], prep="--prep" in sys.argv[2:])
