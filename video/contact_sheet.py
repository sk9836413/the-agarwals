"""Make a labelled contact sheet of the looks/g-*.png images (to check names)."""
import glob, os, sys
from PIL import Image, ImageDraw, ImageFont
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
files = sorted(f for f in glob.glob(os.path.join(ROOT, "looks", "g-*.png")) if "banner" not in f and "logo" not in f)
tw, th, cols = 216, 384, 7
rows = (len(files) + cols - 1) // cols
sheet = Image.new("RGB", (cols * tw, rows * (th + 34)), (255, 248, 236))
fnt = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 20)
d = ImageDraw.Draw(sheet)
for k, f in enumerate(files):
    im = Image.open(f).convert("RGB"); im.thumbnail((tw, th))
    x, y = (k % cols) * tw, (k // cols) * (th + 34)
    sheet.paste(im, (x + (tw - im.width) // 2, y))
    name = os.path.basename(f)[2:-4]
    d.text((x + (tw - d.textlength(name, font=fnt)) / 2, y + th + 6), name, font=fnt, fill=(90, 20, 20))
out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "preview", "gemini-looks.jpg")
sheet.save(out, quality=88); print(out, len(files))
