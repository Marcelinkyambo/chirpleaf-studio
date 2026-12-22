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
    for n in (2, 4, 6):
        if os.path.exists(comp): break
        env = {"PARTS": str(i), "SKIP": str(n - 2)}; first = f"{T}/comp0.wav"
        if i and os.path.exists(first): env["REF"] = first
        run(py, "song.py", epf, T, .96, n, env=env); takes = sorted(glob.glob(f"{T}/p{i}_*.wav")); r = subprocess.run([py, "comp.py", pj, str(ep["song"]["bpm"]), comp + ".try.wav", *takes], capture_output=True, text=True, check=True).stdout; print(r[-400:]); worst = float(r.split("worst line")[1].split()[0])
        if worst >= .42 or n == 6: os.replace(comp + ".try.wav", comp)
    best.append({"wav": comp, "part": pj})
json.dump(best, open(f"{T}/best.json", "w"))
run(py, "score.py", epf, T, W); TL = json.load(open(W + "/timeline.json")); TL["title"] = ep.get("card", ep["title"].split("|")[0].split()[:2]); json.dump(TL, open(W + "/timeline.json", "w"))
run(py, "engine.py", "plan", W); run(py, "engine.py", "bake", W)
V = [("wide", f"{O}/{ID}.mp4", 0, TL["dur"])] + [("tall", f"{O}/{ID}_short{k + 1}.mp4", a, b) for k, (a, b) in enumerate(ep.get("shorts") or TL["parts"])]; good = []
for fm, f, a, b in V:                                      # 2. film and gate each video
    if not os.path.exists(f): run(py, "engine.py", "film", W, fm, f, a, b)
    ok = subprocess.run([py, "pack.py", "check", W, f, fm, str(a), str(b)], capture_output=True, text=True); open(f + ".qa.txt", "w").write(ok.stdout); print(ok.stdout, ok.stderr[-500:]); good.append(ok.returncode == 0)
run(py, "pack.py", "thumb", epf, W, f"{O}/{ID}.jpg")
M = [dict(file=os.path.basename(f), format=fm, passed=g, thumbnail=f"{ID}.jpg" if fm == "wide" else None, title=(ep["title"] if fm == "wide" else ep["short_titles"][k - 1]), description=ep["description"] if fm == "wide" else ep["short_description"], tags=ep["tags"], categoryId="27", defaultLanguage="en", madeForKids=True, privacyStatus="private") for k, ((fm, f, a, b), g) in enumerate(zip(V, good))]
json.dump(M, open(f"{O}/upload.json", "w"), indent=1, ensure_ascii=False); print("READY" if all(good) else "HELD: a check failed", f"{time.time() - t0:.0f}s"); sys.exit(0 if all(good) else 2)
