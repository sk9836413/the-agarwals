"""Pick the next spec from queue.txt that is not in posted.txt (or the one given), make its talking clips on Kaggle,
build it, write meta.json."""
import json, os, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
posted = set(open("posted.txt").read().split())
want = (sys.argv[1] if len(sys.argv) > 1 else "").strip()
queue = [q.strip() for q in open("queue.txt") if q.strip()]
name = want or next((q for q in queue if q not in posted), None)
if not name:
    print("queue empty"); sys.exit(0)
spec_path = f"video/specs/{name}.json"
spec = json.load(open(spec_path, encoding="utf-8"))
builder = "video/make_launch.py" if "cast" in spec else "video/make_intro.py"
if "cast" in spec and os.environ.get("TALK", "1") != "0":
    # Talking clips (animate/kaggle_run.py): voice lines first, then MuseTalk on Kaggle. If that fails the run fails,
    # so no still-picture Short goes out. TALK=0 builds the old still-panel version (local previews only).
    subprocess.run([sys.executable, builder, spec_path, "--prep"], check=True)
    subprocess.run([sys.executable, "animate/kaggle_run.py", "lipsync", spec["slug"]], check=True)
subprocess.run([sys.executable, builder, spec_path], check=True)
mp4 = f"video/out/{spec['slug']}/{spec['slug']}.mp4"
meta = dict(spec.get("upload") or {}, privacy="public")
json.dump(meta, open("meta.json", "w", encoding="utf-8"), ensure_ascii=False)
with open(os.environ.get("GITHUB_OUTPUT", os.devnull), "a") as o:
    o.write(f"name={name}\nmp4={mp4}\nhas_meta={'yes' if spec.get('upload') else 'no'}\n")
print("built", name, mp4)
