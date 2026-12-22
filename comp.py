"""Vocal comping: picks the best-sung take for every line and splices them on the beat. usage: comp.py part.json bpm out.wav take.wav [take.wav ...]"""
import sys, json, re, os, subprocess, numpy as np, soundfile as sf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from score import beats, norm, letter_grid
def quality(ex, lines):
    k = 0; Q = []; S = []
    for l in lines:
        n = len(norm(l)); q = ex[k:k + n]; k += n; big = [c for w, _, _, c in q if len(w) > 2]; dur = q[-1][2] - q[1][1] if n > 1 else 1; Q.append(float(np.mean([min(1, max(0, 1 + c / 2.5)) for c in big])) * (1 if .8 < dur < 5.5 else .4)); S.append((q[0][1], q[1][1], q[-1][2]))
    return Q, S
if __name__ == "__main__":
    pj, bpm, out, takes = sys.argv[1], float(sys.argv[2]), sys.argv[3], sys.argv[4:]; lines = [l["sing"] for s in json.load(open(pj))["song"]["sections"] for l in s.get("lines", [])]; D = []
    for t in takes:
        ef = t.replace(".wav", ".exact.json")
        if not os.path.exists(ef): subprocess.run([sys.executable, os.path.dirname(os.path.abspath(__file__)) + "/tighten.py", pj, t], check=True, capture_output=True)
        a, _ = sf.read(t, dtype="float32"); a = a * 10 ** ((-17 - 20 * np.log10(np.sqrt((a ** 2).mean()) + 1e-9)) / 20); P, ph = beats(a.mean(1), bpm); Q, S = quality(json.load(open(ef)), lines); D.append(dict(a=a, P=P, ph=ph, Q=Q, S=S, t=t)); print(os.path.basename(t), [round(q, 2) for q in Q])
    n = len(lines); m = len(D); C = np.full((n, m), 1e9); B = np.zeros((n, m), int)
    for i in range(n):
        for j in range(m):
            e = (1 - D[j]["Q"][i]) * 3 + (3 if D[j]["Q"][i] < .6 else 0)
            if i == 0: C[i, j] = e
            else: p = [C[i - 1, k] + (.8 if k != j else 0) for k in range(m)]; B[i, j] = int(np.argmin(p)); C[i, j] = e + min(p)
    j = int(np.argmin(C[-1])); pick = [j]
    for i in range(n - 1, 0, -1): j = B[i, j]; pick.insert(0, j)
    print("picked", [os.path.basename(D[j]["t"])[:-4] for j in pick], "worst line", round(min(D[j]["Q"][i] for i, j in enumerate(pick)), 2))
    # letter names land on the beat just before "is"; cut a quarter beat ahead of it
    for d in D: d["G"] = letter_grid(lines, json.load(open(d["t"].replace(".wav", ".exact.json"))), d["P"], d["ph"])
    def cut(d, i): k = d["G"][i] if i in d["G"] else round((d["S"][i][0] - d["ph"]) / d["P"]); return d["ph"] + (k - .3) * d["P"]
    parts = []; j0 = pick[0]; st = 0.
    for i in range(1, n + 1):
        if i == n or pick[i] != j0:
            d = D[j0]; en = cut(d, i) if i < n else len(d["a"]) / 48000; parts.append(d["a"][int(st * 48000):int(en * 48000) + 1440])
            if i < n: j0 = pick[i]; st = cut(D[j0], i)
    o = parts[0]
    for p in parts[1:]: k = 1440; w = np.linspace(0, 1, k)[:, None]; mix = o[-k:] * np.cos(w * np.pi / 2) + p[:k] * np.sin(w * np.pi / 2); o = np.concatenate([o[:-k], mix, p[k:]])
    sf.write(out, o / max(1, np.abs(o).max() / .95), 48000); print(out, round(len(o) / 48000, 1), "s,", len(parts), "splices")
