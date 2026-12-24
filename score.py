"""Joins the best sung parts on the beat, masters the sound, and writes the timeline every picture is driven by.
usage: score.py episode.json takesdir workdir"""
import sys, json, re, difflib, subprocess, os
import numpy as np, soundfile as sf
SR = 48000
norm = lambda s: re.sub(r"[^a-z' ]", " ", s.lower()).replace("'", "").split()

def beats(mono, bpm):
    """tempo and phase from the drum/onset energy, searched close to the requested bpm"""
    hop = 480; n = len(mono) // hop; e = np.array([np.sum(np.diff(mono[i * hop:(i + 1) * hop + 1]) ** 2) for i in range(n - 1)]); e = np.log1p(e / (e.mean() + 1e-9)); on = np.maximum(0, np.diff(e, prepend=e[0])); best = (-1, 0, 0)
    t = np.arange(len(on)) * hop / SR
    for b in np.arange(bpm - 5, bpm + 5.01, .1):
        P = 60 / b; ph = np.exp(-2j * np.pi * t / P); z = (on * ph).sum(); s = (abs(z) + .5 * abs((on * ph ** 2).sum())) * (1 - .05 * abs(b - bpm))
        if s > best[0]: best = (s, P, (-np.angle(z) / (2 * np.pi) * P) % P)
    return best[1], best[2]

def letter_grid(lines, ex, P, ph):
    """verse lines like 'B is for ...' repeat every 8 beats: find that grid and return the beat each letter name is sung on"""
    k = 0; I = {}
    for i, l in enumerate(lines):
        w = norm(l["sing"] if isinstance(l, dict) else l)
        if len(w) > 2 and len(w[0]) == 1 and w[1] in ("is", "says"): I[i] = (ex[k + 1][1] - ph) / P
        k += len(w)
    if not I: return {}
    o = max(np.arange(0, 8), key=lambda o: sum(.15 <= (b - o) % 8 <= 1.3 for b in I.values())); return {i: (b - ((b - o) % 8) if (b - o) % 8 <= 2 else np.floor(b + .02)) for i, b in I.items()}

def heard(wav, part, lines):
    """word numbers that the listener (whisper) also hears, as a second opinion on words the aligner is unsure of"""
    import subprocess, difflib
    f = wav + ".heard.txt"
    if not os.path.exists(f) or os.path.getmtime(f) < os.path.getmtime(wav): open(f, "w").write(subprocess.run([sys.executable, os.path.dirname(os.path.abspath(__file__)) + "/hear.py", part, wav, "small.en"], capture_output=True, text=True).stdout)
    N = dict(zip("1 2 3 4 5 6 7 8 9 10".split(), "one two three four five six seven eight nine ten".split())); t = open(f).read().split("SCORE")[0]; h = [N.get(w, w) for w in re.findall(r"[a-z']+|\d+", re.sub(r"(?m)^\s*[\d.]+\s+[\d.]+\s+", "", t).lower())]; e = [w for l in lines for w in norm(l["sing"])]
    return {b.a + j for b in difflib.SequenceMatcher(None, e, h, autojunk=False).get_matching_blocks() for j in range(b.size)}

def align(lines, ex, P, ph, also=()):
    """times from the exact aligner; letter names sit on the beat they are sung on"""
    k = 0; out = []; good = 0; B = lambda t: (t - ph) / P; Tm = lambda b: ph + b * P
    LG = letter_grid(lines, ex, P, ph)
    for li, l in enumerate(lines):
        toks = l["sing"].split(); ws = []
        for tk in toks:
            n = len(norm(tk)); q = ex[k:k + n]
            if len(q[0][0]) > 2 and max(c for *_, c in q) < -8 and k not in also: print('  not sung, so not shown:', tk, 'in', l['sing'])
            else: ws.append([tk, q[0][1], q[-1][2]])
            good += sum(c > -3 or len(w) == 1 for w, _, _, c in q); k += n
        one = [len(norm(w[0])[0]) == 1 and w[0][0].isupper() for w in ws]
        for i, w in enumerate(ws):
            if not one[i]: continue
            if i == 0 and li in LG: b = LG[li]
            elif one[max(0, i - 1)] or (i + 1 < len(ws) and one[i + 1]) or ws[i - 1][0] == "to": b = round(B(w[1])) if abs(B(w[1]) - round(B(w[1]))) < .35 else B(w[1])
            else: continue
            w[1] = float(Tm(b)); w[2] = max(w[2], w[1] + .3)
        for a, b in zip(ws, ws[1:]): b[1] = max(b[1], a[1] + .1); a[2] = min(max(a[2], a[1] + .1), b[1])
        ws = [[w, round(p, 3), round(q, 3)] for w, p, q in ws]
        if ws[-1][1] - ws[-2][1] > 2.6: ws[-1][1] = round(ws[-2][1] + .55, 3); ws[-1][2] = round(ws[-1][1] + .5, 3)     # a stretched last word
        out.append({**l, "words": ws, "start": ws[0][1], "end": max(ws[-1][2] + .12, ws[-1][1] + .35)})
    return out, good / len(ex)

if __name__ == "__main__":
    ep = json.load(open(sys.argv[1])); tk, wd = sys.argv[2:4]; os.makedirs(wd, exist_ok=True); best = json.load(open(tk + "/best.json")); s = ep["song"]
    out = np.zeros((0, 2), np.float32); L = []; B = []; parts = []; F = int(.05 * SR)
    for i, (part, b) in enumerate(zip(s["parts"], best)):
        a, _ = sf.read(b["wav"], dtype="float32"); ef = b["wav"].replace(".wav", ".exact.json"); (os.path.exists(ef) and os.path.getmtime(ef) >= os.path.getmtime(b["wav"])) or subprocess.run([sys.executable, os.path.dirname(os.path.abspath(__file__)) + "/tighten.py", os.path.dirname(b["wav"]) + f"/part{i}.json" if "part" not in b else b["part"], b["wav"]], check=True, capture_output=True); ex = json.load(open(ef)); lines = [l for q in part["sections"] for l in q.get("lines", [])]; P, ph = beats(a.mean(1), s["bpm"]); pf = os.path.dirname(b["wav"]) + f"/part{i}.json" if "part" not in b else b["part"]; al, ok = align(lines, ex, P, ph, heard(b["wav"], pf, lines))
        snap = lambda t, up: ph + P * (np.ceil if up else np.floor)((t - ph) / P)
        t0 = max(0, snap(al[0]["start"] - (8 if i == 0 else 4) * P, False)); t1 = min(len(a) / SR - .05, snap(al[-1]["end"] + (6 if i == len(best) - 1 else 2.2) * P, True))
        LG = letter_grid(lines, ex, P, ph)
        if part.get("flow"): t1 = ph + P * (LG[max(LG)] + 8 - .3)                    # the next part carries straight on, no gap
        if i and s["parts"][i - 1].get("flow"): t0 = ph + P * (LG[0] - .3)
        x = a[int(t0 * SR):int(t1 * SR)].copy()
        x *= 10 ** ((-17 - 20 * np.log10(np.sqrt((x ** 2).mean()) + 1e-9)) / 20); fo = int((2.2 if i == len(best) - 1 else .05) * SR); F2 = F; x[:F] *= np.linspace(0, 1, F)[:, None]; x[-fo:] *= np.linspace(1, 0, fo)[:, None] ** 1.5
        off = max(0, len(out) - F) / SR; new = np.zeros((int(off * SR) + len(x), 2), np.float32); new[:len(out)] += out; new[int(off * SR):] += x; out = new
        for l in al: l["words"] = [[w, round(p - t0 + off, 3), round(q - t0 + off, 3)] for w, p, q in l["words"]]; l["start"] = round(l["start"] - t0 + off, 3); l["end"] = round(l["end"] - t0 + off, 3); L.append(l)
        n0 = int(np.ceil((t0 - ph) / P)); B += [round(ph + k * P - t0 + off, 3) for k in range(n0, int((t1 - ph) / P))]; parts.append([round(off, 3), round(off + len(x) / SR, 3)]); print(f"part {i}: {t1 - t0:.1f}s, {60 / P:.1f} bpm, {ok:.1%} of words confirmed sung")
    sf.write(wd + "/raw.wav", out, SR)
    m = json.loads(re.search(r"\{[^{}]+\}\s*$", subprocess.run(["ffmpeg", "-hide_banner", "-i", wd + "/raw.wav", "-af", "loudnorm=I=-14:TP=-1.5:LRA=9:print_format=json", "-f", "null", "-"], capture_output=True, text=True).stderr).group(0))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", wd + "/raw.wav", "-af", f"loudnorm=I=-14:TP=-1.5:LRA=9:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true", "-ar", "48000", wd + "/song.wav"], check=True)
    json.dump({"dur": len(out) / SR, "lines": L, "beats": sorted(set(B)), "parts": parts}, open(wd + "/timeline.json", "w"), indent=0); print("song", round(len(out) / SR, 1), "s,", len(L), "lines")
