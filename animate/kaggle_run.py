"""Run animate/talk_kernel.py on Kaggle (T4 x2) and bring its output back.

  python animate/kaggle_run.py library [name ...]   motion clips missing from animate/library/ (all cast, 3 variants),
                                                    or only for the names given; waits, then copies the new clips into
                                                    animate/library/ (commit them afterwards).
  python animate/kaggle_run.py lipsync <slug>       talking clips for video/out/<slug>/talk_jobs.json (make_launch.py
                                                    --prep): pushes the voice lines to the `jobs` branch, runs MuseTalk on
                                                    the library clips and writes video/out/<slug>/talk/l<i>.mp4.

Kaggle auth: KAGGLE_API_TOKEN (CI secret) or ~/.kaggle. Kaggle account: theagarwals (its own GPU quota).
Options: --no-wait (library: push only), --collect (library: only download the last run's output).
"""
import json, os, re, shutil, subprocess, sys, tempfile, time, zlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = "sk9836413/the-agarwals"
USER = "theagarwals"
LIB = os.path.join(ROOT, "animate", "library")
VARIANTS = (1, 2, 3)
KAGGLE = os.environ.get("KAGGLE_BIN") or shutil.which("kaggle") or "kaggle"


def run(args, **kw):
    print("+", " ".join(args), flush=True)
    return subprocess.run(args, check=True, text=True, **kw)


def out(args):
    return subprocess.run(args, check=True, text=True, capture_output=True).stdout.strip()


def git(*a, cwd=ROOT):
    return out(["git", "-C", cwd, *a])


def cast():
    return json.load(open(os.path.join(ROOT, "animate", "cast.json"), encoding="utf-8"))


def raw(sha):
    return f"https://raw.githubusercontent.com/{REPO}/{sha}"


def pushed_head():
    """The commit the kernel reads animate/ from: HEAD, which must already be on GitHub."""
    sha = git("rev-parse", "HEAD")
    run(["git", "-C", ROOT, "fetch", "-q", "origin"])
    if not out(["git", "-C", ROOT, "branch", "-r", "--contains", sha]):
        raise SystemExit(f"HEAD {sha[:7]} is not on GitHub yet: push it first")
    return sha


def push_kernel(slug, config, title):
    d = tempfile.mkdtemp(prefix="kg-")
    src = open(os.path.join(ROOT, "animate", "talk_kernel.py"), encoding="utf-8").read()
    line = "CONFIG = None  # replaced by kaggle_run.py"
    assert line in src
    src = src.replace(line, f"CONFIG = json.loads({json.dumps(json.dumps(config))})", 1)
    open(os.path.join(d, "talk_kernel.py"), "w", encoding="utf-8").write(src)
    json.dump({"id": f"{USER}/{slug}", "title": title, "code_file": "talk_kernel.py", "language": "python",
               "kernel_type": "script", "is_private": True, "enable_gpu": True, "enable_internet": True,
               "machine_shape": "NvidiaTeslaT4", "dataset_sources": [], "competition_sources": [], "kernel_sources": []},
              open(os.path.join(d, "kernel-metadata.json"), "w"), indent=1)
    for attempt in range(3):
        r = subprocess.run([KAGGLE, "kernels", "push", "-p", d, "--accelerator", "NvidiaTeslaT4"], text=True, capture_output=True)
        print(r.stdout.strip(), r.stderr.strip(), flush=True)
        if r.returncode == 0 and "error" not in (r.stdout + r.stderr).lower():
            return
        time.sleep(30 * (attempt + 1))
    raise SystemExit("kaggle push failed")


def wait(slug, timeout_min):
    end = time.time() + timeout_min * 60
    time.sleep(60)
    while True:
        s = subprocess.run([KAGGLE, "kernels", "status", f"{USER}/{slug}"], text=True, capture_output=True).stdout
        m = re.search(r'status "?(?:KernelWorkerStatus\.)?(\w+)', s)
        st = m.group(1).upper() if m else "?"
        print(time.strftime("%H:%M"), st, flush=True)
        if st in ("COMPLETE", "ERROR", "CANCELACKNOWLEDGED", "CANCELREQUESTED"):
            return st
        if time.time() > end:
            raise SystemExit(f"kernel still {st} after {timeout_min} min")
        time.sleep(60)


def collect(slug):
    d = tempfile.mkdtemp(prefix="kgo-")
    run([KAGGLE, "kernels", "output", f"{USER}/{slug}", "-p", d])
    res = os.path.join(d, "out", "results.json")
    summary = json.load(open(res)) if os.path.exists(res) else {}
    print(json.dumps({k: v for k, v in summary.items() if k != "clips"}), flush=True)
    for c in summary.get("clips", []):
        if not c.get("ok"):
            print("FAILED", json.dumps(c)[:400], flush=True)
    return d, summary


def library(names, wait_run=True, only_collect=False):
    slug = "agarwals-library"
    if not only_collect:
        cs = cast()
        names = names or list(cs)
        # variant 1 of every character first, so a run cut short still covers everyone
        todo = [{"name": n, "v": v} for v in VARIANTS for n in names
                if not os.path.exists(os.path.join(LIB, f"{n}-v{v}.mp4"))]
        if not todo:
            print("library complete"); return
        print(f"{len(todo)} clips to make:", ", ".join(f"{j['name']}-v{j['v']}" for j in todo), flush=True)
        push_kernel(slug, {"mode": "library", "raw": raw(pushed_head()), "clips": todo, "budget_min": 680},
                    "agarwals library")
        if not wait_run:
            return
        wait(slug, 720)
    d, _ = collect(slug)
    os.makedirs(LIB, exist_ok=True)
    got = []
    for f in sorted(os.listdir(os.path.join(d, "out", "library")) if os.path.isdir(os.path.join(d, "out", "library")) else []):
        if f.endswith(".mp4") and not os.path.exists(os.path.join(LIB, f)):
            shutil.copy(os.path.join(d, "out", "library", f), os.path.join(LIB, f)); got.append(f)
    print("new library clips:", got)


def pick_variant(slug, name, k):
    have = [v for v in VARIANTS if os.path.exists(os.path.join(LIB, f"{name}-v{v}.mp4"))]
    if not have:
        raise SystemExit(f"no library clip for {name}: run `python animate/kaggle_run.py library {name}`")
    return have[(zlib.crc32(slug.encode()) + k) % len(have)]


def lipsync(slug):
    jd = os.path.join(ROOT, "video", "out", slug)
    tj = json.load(open(os.path.join(jd, "talk_jobs.json"), encoding="utf-8"))
    if not tj["jobs"]:
        print("no talking lines"); return
    cs = cast()
    # the voice lines go to the `jobs` branch so the kernel can fetch them at a fixed commit
    wt = tempfile.mkdtemp(prefix="jobs-")
    shutil.rmtree(wt)
    has = subprocess.run(["git", "-C", ROOT, "fetch", "-q", "origin", "jobs:refs/remotes/origin/jobs"]).returncode == 0
    if has:
        run(["git", "-C", ROOT, "worktree", "add", "-q", "--detach", wt, "origin/jobs"])
    else:
        run(["git", "-C", ROOT, "worktree", "add", "-q", "--detach", wt])
        run(["git", "-C", wt, "checkout", "-q", "--orphan", "jobs"])
        run(["git", "-C", wt, "rm", "-rqf", "."])
    try:
        dst = os.path.join(wt, slug)
        shutil.rmtree(dst, ignore_errors=True); os.makedirs(dst)
        seen, jobs = {}, []
        for j in tj["jobs"]:
            name = os.path.splitext(os.path.basename(j["img"]))[0]
            if name not in cs:
                raise SystemExit(f"{name} is not in animate/cast.json")
            k = seen.get(name, 0); seen[name] = k + 1
            shutil.copy(os.path.join(ROOT, j["wav"]), os.path.join(dst, f"t{j['i']}.wav"))
            jobs.append({"i": j["i"], "name": name, "v": pick_variant(slug, name, k), "wav": f"{slug}/t{j['i']}.wav"})
        run(["git", "-C", wt, "add", "-A"])
        if subprocess.run(["git", "-C", wt, "diff", "--cached", "--quiet"]).returncode != 0:
            run(["git", "-C", wt, "-c", "user.name=github-actions[bot]",
                 "-c", "user.email=41898283+github-actions[bot]@users.noreply.github.com", "commit", "-q", "-m", f"Voice lines for {slug}"])
            run(["git", "-C", wt, "push", "-q", "origin", "HEAD:refs/heads/jobs"])
        jobs_sha = git("rev-parse", "HEAD", cwd=wt)
    finally:
        subprocess.run(["git", "-C", ROOT, "worktree", "remove", "--force", wt])
    # the kernel reads animate/ at HEAD and the voice lines at the jobs commit (fixed commits: no stale raw cache)
    cfg = {"mode": "lipsync", "raw": raw(pushed_head()),
           "jobs": [{**j, "wav": f"{raw(jobs_sha)}/{j['wav']}"} for j in jobs]}
    push_kernel("agarwals-talk", cfg, "agarwals talk")
    st = wait("agarwals-talk", 90)
    d, summary = collect("agarwals-talk")
    td = os.path.join(jd, "talk"); os.makedirs(td, exist_ok=True)
    missing = []
    for j in jobs:
        f = os.path.join(d, "out", "talk", f"l{j['i']}.mp4")
        if os.path.exists(f):
            shutil.copy(f, os.path.join(td, f"l{j['i']}.mp4"))
        else:
            missing.append(j["i"])
    if missing or st != "COMPLETE":
        raise SystemExit(f"kernel {st}; no talking clip for lines {missing}")
    print(f"{len(jobs)} talking clips ->", td)


if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    if not a:
        raise SystemExit(__doc__)
    if a[0] == "library":
        library(a[1:], wait_run="--no-wait" not in sys.argv, only_collect="--collect" in sys.argv)
    elif a[0] == "lipsync" and len(a) == 2:
        lipsync(a[1])
    else:
        raise SystemExit(__doc__)
