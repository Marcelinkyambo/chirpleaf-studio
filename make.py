"""One command from an episode file to finished, checked, upload-ready videos.
usage: make.py episodes/<name>.json         (safe to re-run: finished steps are skipped)
steps: sing (several takes) -> comp the best lines -> time every word -> master -> plan acting -> render 3D -> film -> thumbnail -> metadata -> quality gate"""
import sys, os, json, subprocess, glob, time
H = os.path.dirname(os.path.abspath(__file__)); os.chdir(H); epf = sys.argv[1]; ep = json.load(open(epf)); ID = ep["id"]; T, W, O = f"takes/{ID}", f"work/{ID}", f"out/{ID}"
for d in (T, W, O): os.makedirs(d, exist_ok=True)
py = sys.executable; t0 = time.time()
def run(*a, env=None): print(f"[{time.time() - t0:5.0f}s]", " ".join(map(str, a))[:140], flush=True); subprocess.run([str(x) for x in a], check=True, env={**os.environ, **(env or {})})
def lines(p): return [l for q in p["sections"] for l in q.get("lines", [])]
P = ep["song"]["parts"]; best = []
for i, p in enumerate(P):                                  # 1. sing until the comp has every line
    pj, comp = f"{T}/part{i}.json", f"{T}/comp{i}.wav"; json.dump({"song": {"sections": p["sections"]}}, open(pj, "w"))
    for n in (2, 4, 6, 8):
        if os.path.exists(comp): break
        env = {"PARTS": str(i), "SKIP": str(n - 2)}; first = f"{T}/comp0.wav"
        if i and os.path.exists(first): env["REF"] = first
        run(py, "song.py", epf, T, .98, n, env=env); takes = sorted(t for t in glob.glob(f"{T}/p{i}_*.wav") if os.path.exists(t + ".txt")); said = lambda t: float(open(t + ".txt").read().split("SCORE")[1].split()[0]); tr = comp + ".try.wav"
        def mix(ts): r = subprocess.run([py, "comp.py", pj, str(ep["song"]["bpm"]), tr, *ts], capture_output=True, text=True, check=True).stdout; return float(r.split("worst line")[1].split()[0])
        # a whole take where the words are clear (whisper) and every line sits in time (alignment) beats a patchwork of takes
        W1 = sorted(((mix([t]) + (.5 if said(t) >= .97 else 0), t) for t in takes if said(t) >= .95), reverse=True); print(i, "whole takes", [(round(q, 2), os.path.basename(t), said(t)) for q, t in W1], flush=True)
        if W1 and (W1[0][0] >= .6 or n == 8): mix([W1[0][1]]); os.replace(tr, comp)
        elif n == 8: print("patchwork", mix(takes)); os.replace(tr, comp)
    best.append({"wav": comp, "part": pj})
json.dump(best, open(f"{T}/best.json", "w"))
run(py, "score.py", epf, T, W); TL = json.load(open(W + "/timeline.json")); TL["title"] = ep.get("card", ep["title"].split("|")[0].split()[:2]); json.dump(TL, open(W + "/timeline.json", "w"))
for l in TL["lines"]:
    if l["end"] - l["start"] > 6: print("LOOK: this line lasts", round(l["end"] - l["start"], 1), "s, the singer may have repeated it (add the repeat as its own line, delete this part's comp and exact files, run again):", l["sing"], flush=True)
run(py, "engine.py", "plan", W)
for k in range(4):                                         # the 3D renderer now and then loses its browser: finished pictures are kept, so just go again
    try: run(py, "engine.py", "bake", W); break
    except subprocess.CalledProcessError: print("render server stopped, starting it again", flush=True); subprocess.run(["pkill", "-f", "studio.mjs"]); subprocess.run(["pkill", "chrome"]); time.sleep(3)
else: sys.exit("HELD: the 3D render kept failing")
V = [("wide", f"{O}/{ID}.mp4", 0, TL["dur"])] + [("tall", f"{O}/{ID}_short{k + 1}.mp4", a, b) for k, (a, b) in enumerate(ep.get("shorts") or TL["parts"])]; good = []
for fm, f, a, b in V:                                      # 2. film and gate each video
    if not os.path.exists(f): run(py, "engine.py", "film", W, fm, f, a, b)
    ok = subprocess.run([py, "pack.py", "check", W, f, fm, str(a), str(b)], capture_output=True, text=True); open(f + ".qa.txt", "w").write(ok.stdout); print(ok.stdout, ok.stderr[-500:]); good.append(ok.returncode == 0)
run(py, "pack.py", "thumb", epf, W, f"{O}/{ID}.jpg")
M = [dict(file=os.path.basename(f), format=fm, passed=g, thumbnail=f"{ID}.jpg" if fm == "wide" else None, title=(ep["title"] if fm == "wide" else ep["short_titles"][k - 1]), description=ep["description"] if fm == "wide" else ep["short_description"], tags=ep["tags"], categoryId="27", defaultLanguage="en", madeForKids=True, privacyStatus="private") for k, ((fm, f, a, b), g) in enumerate(zip(V, good))]
json.dump(M, open(f"{O}/upload.json", "w"), indent=1, ensure_ascii=False); print("READY" if all(good) else "HELD: a check failed", f"{time.time() - t0:.0f}s"); sys.exit(0 if all(good) else 2)
