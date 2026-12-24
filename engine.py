"""Chirpleaf director + compositor.
  engine.py plan  workdir                 -> poses for the robin and every prop, one per video frame (from timeline.json)
  engine.py bake  workdir                 -> renders worlds, letters, robin and props in 3D (cached, resumable)
  engine.py film  workdir wide|tall out.mp4 [t0 t1]   -> composites the video
  engine.py still workdir wide|tall t out.png"""
import re, sys, os, json, math, subprocess, hashlib, random
import numpy as np, cv2, cairocffi as cairo
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from toon import text, rr, setc, rgb, clamp, smooth, pop, lerp, FONT
cv2.setNumThreads(1); FPS = 30; sin, cos, pi = math.sin, math.cos, math.pi
COL = ['#ea2f35', '#f58a1f', '#2f9fe0', '#4fb13a', '#8e5be0', '#ec4f96']
FMT = {"wide": dict(W=1920, H=1080, hz=532, k=165, robin=(430, 905), hero=(1290, 800), big=(770, 240), lyric=(960, 1003), label=(1290, 886), lw=1500, rs=1., ls=.74),
       "tall": dict(W=1080, H=1920, hz=905, k=150, robin=(268, 1405), hero=(655, 1090), big=(540, 330), lyric=(540, 1545), label=(760, 1230), lw=960, rs=.93, ls=.96)}
RB = dict(W=840, H=800, k=150, b=48); WIDE = {"T": 1300, "Z": 1240, "K": 940, "P": 1000}; PK = 140
def pbox(L): return WIDE.get(L, 900), (960 if L in "KY" else 860), PK, 60
SKY = {"night": ("#1a2a6c", "#6f8fd6"), "rain": ("#8ba6c2", "#dfeaf0"), "patch": ("#f8b96e", "#fff0d2"), "woods": ("#fbc67e", "#fff1d8"), "savanna": ("#ffae54", "#ffeec4"), "royal": ("#b9a2f3", "#ffeaf3"), "stage": ("#3a2570", "#3a2570"), "sea": ("#5cc4f2", "#eafaff"), "sunny": ("#4fbdf2", "#fff3cc"), "hill": ("#4db4ee", "#e4f6fb")}
FRIENDS = ["F", "H", "D"]; TROUPE = ["F", "H", "X", "D"]; LOOP = 90; HOLD = .5; cardcol = lambda q: ["#ffcf33", "#3fbdf2", "#7ad451"][q["i"] % 3] if q["bg"] == "stage" else COL[q["i"] % 6]          # words, letter and lyric are gone half a second after their line

class Show:
    def __init__(s, wd):
        s.wd = wd; s.T = json.load(open(wd + "/timeline.json")); s.L = s.T["lines"]; s.dur = s.T["dur"]; s.n = int(s.dur * FPS); s.B = np.array(s.T["beats"]); s.shots = []; prev = 0.
        for i, l in enumerate(s.L):                                             # a shot lives only as long as its own lyric
            a = l["start"] - .32; a = max(a, s.L[i - 1]["end"] - .05) if i else a; nx = s.L[i + 1]["start"] - .32 if i + 1 < len(s.L) else s.dur
            if a - prev > (.12 if i and "scene" in s.L[i - 1] else .9) or i == 0: s.shots.append(dict(kind="title" if i == 0 else "dance", bg="party", a=prev, b=a))
            elif s.shots: s.shots[-1]["b"] = a
            b = max(nx, l["end"] - .05) if nx - l["end"] < (.6 if "scene" in l else 1.1) else l["end"] + .45; s.shots.append(dict(kind="line", bg=l["bg"], a=a, b=b, i=i, **{k: l[k] for k in ("prop", "scene", "big", "label", "move", "card", "n", "item") if k in l})); prev = b
        s.shots.append(dict(kind="bye", bg="party", a=prev, b=s.dur + 1)); ci = 0
        for q in s.shots:
            if "prop" in q: q["col"] = COL[ci % 6]; ci += 1
    def at(s, t):
        for i, q in enumerate(s.shots):
            if q["a"] <= t < q["b"]: return i
        return len(s.shots) - 1
    def beat(s, t):
        k = np.searchsorted(s.B, t) - 1
        if k < 0 or k + 1 >= len(s.B): return t / .536
        return k + (t - s.B[k]) / (s.B[k + 1] - s.B[k])
    def w(s, l, word, d=None):
        for w, a, b in l["words"]:
            if w.lower().strip(",.!?").startswith(word): return a
        return d
    def mouth(s, t):
        for l in s.L:
            if l["start"] - .1 <= t <= l["end"] + .1:
                for w, a, b in l["words"]:
                    b2 = max(b, a + .16)
                    if a - .04 <= t <= b2: n = max(1, sum(c in "aeiouy" for c in w.lower()) - (w.lower().rstrip(",").endswith("e"))); x = (t - a + .04) / (b2 - a + .04); return .28 + .62 * abs(sin(x * n * pi)) ** .7
        return 0.
    # ------------------------------------------------------------ what Chirpleaf does, moment by moment
    def target(s, t):
        i = s.at(t); q = s.shots[i]; p = t - q["a"]; bt = s.beat(t); hit = max(0, cos(bt * 2 * pi)); sway = sin(bt * pi)
        P = dict(wl=.38 + .1 * hit, wr=.38 + .1 * hit, yaw=.12, lean=.05 * sway, sq=.045 * hit, lift=0, step=0, stride=0, lx=0, ly=0, nod=0, eyes="open", mouth=s.mouth(t), flap=.05 * hit, brow=.2, cl=0, co=0)
        walk = i > 0 and q["bg"] != s.shots[i - 1]["bg"] and p < .62
        if q["kind"] in ("title", "dance"):
            k = math.floor(bt / 2) % 2; P.update(wl=2.3 if k else 1.0, wr=1.0 if k else 2.3, lean=.14 * sway, lift=20 * abs(sin(bt * pi)), eyes="happy" if int(bt / 4) % 2 else "open", step=bt * pi, mouth=0 if q["kind"] == "dance" else .0)
            if q["kind"] == "title" and p > 1.2: P.update(wr=2.35 + .45 * sin(t * 9), wl=.5, yaw=.1, eyes="open", mouth=.5 if 1.4 < p < 2.6 else 0)
        elif q["kind"] == "bye": P.update(wr=2.35 + .45 * sin(t * 9), wl=.6, eyes="happy" if p > 1.2 else "open", mouth=.55 if .5 < p < 1.6 else 0, lift=16 * abs(sin(bt * pi)))
        elif "scene" in q:
            l = s.L[q["i"]]; W = lambda w, d: (s.w(l, w, l["start"] + d) - q["a"]); sc = q["scene"]
            if sc == "move":
                m = q["move"]; pr = smooth((p - .15) * 4); b2 = sin(bt * pi)
                if m == "clap": P.update(cl=1, co=.5 - .5 * cos(bt * 2 * pi), lift=16 * hit, eyes="happy")
                elif m == "stomp": P.update(step=bt * pi, leg=2.6, lean=.13 * b2, wl=1.0 + .35 * b2, wr=1.0 - .35 * b2, sq=.09 * hit, brow=.8)
                elif m == "march": P.update(step=bt * pi, leg=2.2, lift=10 * hit, wl=1.1 + .6 * b2, wr=1.1 - .6 * b2)
                elif m == "flap": c = 1.55 + .95 * sin(bt * 2 * pi); P.update(wl=c, wr=c, lift=46 * abs(b2), eyes="happy")
                elif m == "spin": k = clamp((p - W("spin", .3) if s.w(l, "spin") else p - .3) / max(1.4, q["b"] - q["a"] - 1.2)); P.update(yaw=4 * pi * smooth(k), wl=1.55, wr=1.55, lift=18 * abs(b2), eyes="happy")
                elif m == "jump": h = abs(sin(bt * pi / 2)); P.update(lift=165 * h, sq=.12 * (h < .12) - .07 * h, wl=.6 + 2.1 * h, wr=.6 + 2.1 * h, eyes="happy", ly=.7 * h)
                elif m == "bend": k = pr * (.5 - .5 * cos(bt * pi / 2)); P.update(nod=.62 * k, sq=.13 * k, wl=lerp(1.9, .15, k), wr=lerp(1.9, .15, k), ly=-k)
                elif m == "wiggle": P.update(lean=.25 * sin(bt * 2 * pi), yaw=.38 * sin(bt * 2 * pi), wl=1.15 + .3 * sin(bt * 2 * pi), wr=1.15 - .3 * sin(bt * 2 * pi), sq=.05, step=bt * 2 * pi, eyes="happy")
                elif m == "sway": P.update(lean=.24 * sin(bt * pi / 2), wl=1.9 + .5 * sin(bt * pi / 2), wr=1.9 - .5 * sin(bt * pi / 2), eyes="closed" if hit > .97 else "open")
                elif m == "wave": P.update(wr=2.35 + .5 * sin(bt * 2 * pi), wl=.7, lean=.07 * sway, lift=12 * hit)
                elif m == "reach": k = pr * (.55 + .45 * b2 * b2); P.update(wl=lerp(.6, 2.75, k), wr=lerp(.6, 2.75, k), ly=.9, nod=-.14 * k, lift=26 * hit)
                elif m == "freeze":
                    z = W("freeze", 1.2) + .12
                    if p < z: P.update(wl=1.4 + .8 * b2, wr=1.4 - .8 * b2, lift=20 * abs(b2), step=bt * pi)
                    else: P.update(wl=2.5, wr=1.25, lean=.2, yaw=.3, eyes="open", brow=1, lift=0, sq=0, step=1.2, leg=2.2, flap=0, mouth=0, frozen=1)
                elif m == "robin":
                    k = int(bt / 2) % 4; P.update(**[dict(cl=1, co=.5 - .5 * cos(bt * 2 * pi), lift=16 * hit), dict(wl=1. + .35 * b2, wr=1. - .35 * b2, step=bt * pi, leg=2.2, lean=.12 * b2), dict(wl=1.55 + .9 * sin(bt * 2 * pi), wr=1.55 + .9 * sin(bt * 2 * pi), lift=40 * abs(b2)), dict(lean=.2 * sin(bt * 2 * pi), wl=1.4, wr=1.4)][k]); P["eyes"] = "happy" if k % 2 else "open"
            if sc == "count": k = int(clamp((p - .6) * 2, 0, 9)); P.update(yaw=.5, wr=1.8 + .22 * sin(bt * 2 * pi), nod=.09 * hit, lx=.9, eyes="happy" if p > (q["b"] - q["a"]) - 1.1 else "open")
            if sc == "abc": P.update(wl=1.5 + .7 * sway, wr=1.5 - .7 * sway, lean=.13 * sway, lift=14 * abs(sin(bt * pi)), step=bt * pi, eyes="happy" if p > W("sing", 1.6) else "open")
            if sc == "garden": k = smooth((p - W("garden", .8)) * 3); P.update(wl=lerp(.5, 1.9, k), wr=lerp(.5, 1.9, k), yaw=.6 * sin(p * 1.6), ly=.5, lift=10 * hit)
            if sc == "clap":
                o = min(max(0, p - W(x, 9)) for x in ("one", "two", "three")) if p > W("one", 1.8) else 9; n = [p - W(x, 9) for x in ("one", "two", "three")]; h = max([sin(clamp(x / .32) * pi) for x in n]); P.update(cl=1, co=.5 - .5 * cos(bt * 2 * pi), lift=58 * h, sq=-.06 * h + .04 * hit, eyes="happy", lean=.06 * sway)
            if sc == "atoz": k = clamp((p - W("a", 1.5)) / 1.1); P.update(yaw=.12 + 2 * pi * smooth(k), wl=1.2 + .9 * sin(k * pi), wr=1.2 + .9 * sin(k * pi), lift=46 * sin(clamp((p - W("z", 2.4)) / .4) * pi), eyes="happy" if k >= 1 else "open"); P["spin"] = 2 * pi if k >= 1 else 0
        else:
            l = s.L[q["i"]]; W = lambda w, d: (s.w(l, w, l["start"] + d) - q["a"]); L = q["prop"]; lab = W((q.get("label") or "~").split()[0][:4], .9); on = lambda w, d, r=6: smooth((p - W(w, d) + .08) * r)
            pt = smooth((p - lab + .35) * 5) * (1 - smooth((p - lab - 1.15) * 3)); P.update(yaw=lerp(.18, .62, max(pt, 1 - smooth(p * 2.2))), wr=lerp(P["wr"], 1.78 + .12 * hit, pt), lx=.9 * pt, brow=.2 + .8 * pt)
            if L == "A": P.update(ly=1 - smooth((p - .3) * 6));
            elif L == "B": k = on("over", 1.6); P.update(ly=k, nod=-.22 * k, wl=lerp(P["wl"], 1.2, k), wr=lerp(P["wr"], 1.2, k), yaw=lerp(P["yaw"], .1, k), eyes="open")
            elif L == "C": k = on("crunchy", 1.7); P.update(eyes="happy" if k > .5 else "open", mouth=max(P["mouth"], .8 * abs(sin(t * 14)) * k * (p < W("sweet", 2.8))), wl=lerp(P["wl"], 1.0, k), wr=lerp(P["wr"], 1.3, k))
            elif L == "D": k = on("two", 2.0); P.update(step=t * 8, lean=.12 * sin(t * 8), wl=.9, stride=.25, lift=0); P["wr"] = max(.9, P["wr"])
            elif L == "E": k = clamp((p - W("smooth", 1.5)) / 1.5); P.update(wl=lerp(P["wl"], 1.6 + .5 * sin(k * 12), sin(k * pi)), wr=lerp(P["wr"], 1.6 - .5 * sin(k * 12), sin(k * pi)), lean=.05 * sway + .14 * sin(k * 2 * pi))
            elif L == "F": n = (p - W("jumps", 1.5)) / .66; h = sin(clamp(n % 1) * pi) if 0 < n < 3 else 0; P.update(lift=105 * h, sq=-.08 * h if h > .05 else .1 * (0 < n < 3), wl=.5 + 1.7 * h, wr=max(P["wr"], .5 + 1.7 * h), eyes="happy" if n > 0 else "open")
            elif L == "G": k = on("count", 1.7); P.update(nod=.1 * abs(sin(p * 6)) * k, wr=lerp(P["wr"], 1.8 + .25 * sin(p * 12), k), lx=k, yaw=lerp(P["yaw"], .5, k))
            elif L == "H": k = on("garden", 1.8); P.update(wl=lerp(P["wl"], 1.1 + .6 * sin(t * 22), k * (p < W("garden", 1.8) + 1.3)), wr=lerp(P["wr"], 1.1 + .6 * sin(t * 22), k * (p < W("garden", 1.8) + 1.3)), lift=26 * k * abs(sin(t * 7)))
            elif L == "I": k = on("yum", 2.6); P.update(ly=.8 * (p < 1.3), eyes="happy" if k > .4 else "open", lift=34 * abs(sin(t * 8)) * k, wl=lerp(P["wl"], 1.4, k), wr=lerp(P["wr"], 1.4, k))
            elif L == "J": k = on("my", 1.6, 4); P.update(wr=lerp(P["wr"], 2.25 + .12 * sin(t * 8), k), jam=1 if k > .3 else 0, lx=.8, ly=.6 * k, yaw=lerp(P["yaw"], .15, k), eyes="happy" if p > W("thumb", 2.6) else "open")
            elif L == "K": k = on("way", 1.7, 3); P.update(wr=2.2 + .2 * sin(t * 2.6), ly=1, lx=.8, nod=-.18 * k, yaw=.4)
            elif L == "L": k = on("learning", 1.9); P.update(wl=lerp(P["wl"], 1.35 + .65 * sin(t * 13), k), wr=lerp(P["wr"], 1.35 + .65 * sin(t * 13), k), lift=30 * k * abs(sin(t * 6.5)), ly=k * .8)
            elif L == "M": k = on("big", 1.6, 3); P.update(ly=.9, nod=-.12, wl=lerp(P["wl"], 1.9, k), wr=lerp(P["wr"], 1.9, k), lean=.1 * sin(t * 2.2))
            elif L == "N": k = on("all", 1.8, 3); P.update(eyes="closed" if k > .5 else "open", lean=lerp(0, .2, k) + .03 * sin(t * 2), wl=.2, wr=lerp(P["wr"], .2, k), sq=.03 + .025 * sin(t * 2.2), flap=-.1 * k)
            elif L == "O": h = W("hoo", 2.4); k = max(sin(clamp((p - x) / .45) * pi) for x in (h, h + .55)); P.update(wl=lerp(P["wl"], 1.7, k), wr=lerp(P["wr"], 1.7, k), mouth=max(P["mouth"], .9 * k), brow=1)
            elif L == "P": k = on("two", 2.5); P.update(wl=lerp(P["wl"], 2.4, k), wr=lerp(P["wr"], 2.4, k), eyes="happy" if k > .6 else "open", lift=30 * k * abs(sin(t * 6)))
            elif L == "Q": c = W("crown", 2.4) - .1; k = clamp((p - c) / .35); P.update(hat="crown" if p > c else None, hatY=3.2 * (1 - k * k), ly=1 - k, sq=P["sq"] + .13 * sin(clamp((p - c - .33) / .25) * pi), wl=lerp(P["wl"], 1.25, k), wr=lerp(P["wr"], 1.25, k), eyes="happy" if k >= 1 else "open", yaw=lerp(P["yaw"], .1, k))
            elif L == "R": k = on("falling", 1.7, 3); P.update(ly=.9, nod=-.16, wl=lerp(P["wl"], 1.65 + .12 * sin(t * 5), k), wr=lerp(P["wr"], 1.65 - .12 * sin(t * 5), k), eyes="open")
            elif L == "S": k = on("warms", 1.8, 3); P.update(eyes="happy" if k > .4 else "open", nod=-.16 * k, wl=lerp(P["wl"], 1.75, k), wr=lerp(P["wr"], 1.75, k), lean=.05 * sin(t * 2))
            elif L == "T": k = on("won", 2.0); P.update(lx=1 - 2 * clamp(p / 2) + 1, wl=lerp(P["wl"], 2.6, k), wr=lerp(P["wr"], 2.6, k), lift=64 * k * abs(sin(t * 7)), eyes="happy" if k > .5 else "open")
            elif L == "U": k = on("wide", 2.4, 3); P.update(wr=lerp(P["wr"], 2.62, k), ly=.8, yaw=lerp(P["yaw"], .12, k), eyes="happy" if k > .8 else "open")
            elif L == "V": k = on("music", 1.9, 3); P.update(lean=.2 * sin(t * 2.9) * k, wl=lerp(P["wl"], 1.9, k), wr=lerp(P["wr"], 1.35 + .45 * sin(t * 5.8), k), eyes="happy" if k > .5 else "open")
            elif L == "W": k = on("waves", 2.0); P.update(wr=lerp(P["wr"], 2.4 + .45 * sin(t * 11), k), yaw=lerp(P["yaw"], .3, k), eyes="happy" if k > .5 else "open")
            elif L == "X": k = on("tail", 2.0, 4); P.update(wl=lerp(P["wl"], 1.6, k), brow=1, lean=.08 * sin(t * 4))
            elif L == "Y": k = abs(sin(p * pi / .6)); P.update(wr=lerp(P["wr"], 1.2 + 1.0 * (1 - k), on("to", 2.0, 4)), ly=1 - 1.4 * k, nod=.08 * k)
            elif L == "Z": k = on("way", 2.0); P.update(lift=88 * k * abs(sin((p - W("way", 2.)) * 6)), wl=lerp(P["wl"], 2.6, k), wr=lerp(P["wr"], 2.6, k), eyes="happy" if k > .5 else "open")
        if walk: k = sin(clamp(p / .62) * pi); P.update(step=t * 21, stride=1, yaw=lerp(P["yaw"], 1.0, k), lean=.09 * k, lift=10 * abs(sin(t * 21)), wl=.7 + .3 * sin(t * 21), wr=.7 - .3 * sin(t * 21))
        return P
    def plan(s):
        """smooth the acting (overlap, springy sprout, natural blinks) and list every 3D frame that is needed"""
        rnd = random.Random(4); bl = []; t = 1.5
        while t < s.dur: bl.append(t); t += rnd.uniform(1.8, 4.2)
        X = []; S = None; spr = vs = spx = vx = 0.; K = ("wl", "wr", "yaw", "lean", "sq", "lift", "lx", "ly", "nod", "flap", "brow", "stride", "mouth", "cl", "co"); R = dict(cl=.34, co=.62, wl=.34, wr=.34, yaw=.26, lean=.3, sq=.55, lift=.62, lx=.3, ly=.3, nod=.25, flap=.3, brow=.3, stride=.4, mouth=.6); base = 0.; hold = None
        for f in range(s.n):
            t = f / FPS; P = s.target(t)
            if S is None: S = {k: P[k] for k in K}
            while S["yaw"] - P["yaw"] > pi: S["yaw"] -= 2 * pi                                      # finished a spin: carry on facing the same way
            o = dict(S)
            for k in K: S[k] += (P[k] - S[k]) * R[k]
            ax = -(S["lean"] - o["lean"]) * 9 - (S["yaw"] - o["yaw"]) * 1.1; ay = (S["lift"] - o["lift"]) * -.012; vs = (vs + ax * .5 - spr * .16) * .84; spr += vs; vx = (vx + ay - spx * .16) * .84; spx += vx
            b = max([max(0, 1 - abs(t - q - .07) / .07) for q in bl if abs(t - q) < .3] or [0]); q = {k: round(S[k], 3) for k in K}; q.update(t=round(t, 3), step=round(P["step"], 3), eyes=P["eyes"], blink=round(b, 2), spr=round(clamp(spr, -.5, .5), 3), spx=round(clamp(spx, -.5, .5), 3), flap=round(S["flap"] + abs(vs) * .5, 3), wt=round(.12 * sin(t * 3), 3))
            if P.get("leg"): q["leg"] = P["leg"]
            if P.get("frozen"): hold = hold or dict(q); q = dict(hold)
            else: hold = None
            if P.get("jam"): q["jam"] = 1
            if P.get("hat"): q["hat"] = P["hat"]; q["hatY"] = round(P["hatY"], 3)
            if q["mouth"] < .06: q["mouth"] = 0
            X.append(q)
        J = {}
        for q in s.shots:
            if "prop" in q:
                l = s.L[q["i"]]; W = {}; [W.setdefault(w.lower().strip(",.!?"), round(a - q["a"], 3)) for w, a, b in l["words"]]; hoo = [a for w, a, b in l["words"] if w.lower().startswith("hoo")]
                J[q["prop"]] = [dict(p=round(f / FPS - q["a"], 3), t=round(f / FPS, 3), w=W, f=f) for f in range(math.ceil(q["a"] * FPS), min(s.n, math.ceil((q["b"] + .6) * FPS)))]
        json.dump(dict(robin=X, props=J), open(s.wd + "/plan.json", "w")); print(s.n, "frames,", sum(map(len, J.values())), "prop frames,", len(s.shots), "shots")
    # ------------------------------------------------------------ 3D rendering, only what is missing
    def bake(s, only=None):
        A = HERE + "/cache"; pl = json.load(open(s.wd + "/plan.json")); J = []; WJ = []
        for fm, F in FMT.items():
            for n in sorted({q["bg"] for q in s.shots}):
                for ly in ("back", "front"):
                    if ly == "front" and n in ("stage", "sea", "track"): continue
                    if not os.path.exists(f"{A}/{fm}/{n}_{ly}.png"): WJ.append(dict(fn="world", args=[n, round(F["W"] * 1.1), round(F["H"] * 1.1), F["hz"] * 1.1, F["k"] * 1.1, ly], ids=[f"{n}_{ly}"], dir=f"{A}/{fm}"))
        def add(fn, args, id, dir=A + "/spr", **k):
            if not os.path.exists(f"{dir}/{id}.png"): J.append(dict(fn=fn, args=args, ids=[id], dir=dir, **k))
        for q in s.shots:
            if q.get("big"): add("letter", [q["big"], q["col"], 760, 460, 150], "L_" + q["big"] + q["col"][1:])
            if q.get("card"): add("letter", [q["card"], cardcol(q), min(1500, 230 + 150 * len(q["card"])), 380, 150, 0, 1.55], "K_" + re.sub(r"\W", "", q["card"]) + cardcol(q)[1:])
            if q.get("item"): add("prop", None, "i_" + q["item"]) if False else None
        for i in range(26): add("letter", [chr(65 + i), "#ffffff", 120, 120, 66, 0, 1.2, 0], "a_" + chr(65 + i))
        for i, c in enumerate(list("ABC123456789") + ["10"]): add("letter", [c, COL[i % 6], 420 if len(c) < 2 else 620, 420, 150], "n_" + c)
        for i, c in enumerate(["#ff7fa0", "#ffa23d", "#b98cf2", "#5cc3ee", "#ff8a6b"]): J += [dict(fn="prop", L=f"flower:{c}", args=[420, 460, 150, 40], poses=[dict(p=9, t=1.)], ids=[f"fl{i}"], dir=A + "/spr")] if not os.path.exists(f"{A}/spr/fl{i}.png") else []
        for i, c in enumerate(["#6dbb3c", "#93d65c", "#f2a534"]): J += [dict(fn="prop", L=f"leafone:{c}", args=[240, 160, 110, 40], poses=[dict(p=9, t=1.)], ids=[f"lf{i}"], dir=A + "/spr")] if not os.path.exists(f"{A}/spr/lf{i}.png") else []
        if not os.path.exists(f"{A}/spr/boat.png"): J.append(dict(fn="prop", L="boat", args=[620, 330, 165, 30], poses=[dict(p=9, t=1.)], ids=["boat"], dir=A + "/spr"))
        for n, c in [("note", x) for x in COL[:5]] + [("star", "#ffd23c"), ("heart", "#ff5d7d"), ("cloud", "#ffffff"), ("cloud", "#ffe9d2"), ("cloud", "#c3d0e0"), ("cloud", "#8ea6e6")]:
            if not os.path.exists(f"{A}/spr/{n}{c[1:]}.png"): J.append(dict(fn="prop", L=f"{n}:{c}", args=[520, 330, 110, 20] if n == "cloud" else [360, 360, 110, 30], poses=[dict(p=9, t=1.)], ids=[n + c[1:]], dir=A + "/spr"))
        idle = {k: 99 for k in "jumps garden two shiny count all".split()}
        for L in sorted(set(FRIENDS + TROUPE + [q["item"] for q in s.shots if q.get("item")])) + ["treeface"]:
            miss = [k for k in range(LOOP) if not os.path.exists(f"{A}/{L}/{k:05d}.png")]
            if miss: J.append(dict(fn="prop", L=L, args=[620, 640, 110, 40] if L != "treeface" else [560, 760, 130, 40], poses=[dict(p=1.3 if L == "D" else 9 if L == "treeface" else .8 if L not in "FH" else .62, t=k / FPS, w=idle) for k in miss], ids=[f"{k:05d}" for k in miss], dir=f"{A}/{L}"))
        h = lambda q: hashlib.md5(json.dumps(q, sort_keys=True).encode()).hexdigest()[:16]; seen = set(); need = {}
        for q in pl["robin"]:
            k = h({x: v for x, v in q.items()}); need.setdefault(k, q)
        os.makedirs(s.wd + "/robin", exist_ok=True); os.makedirs(s.wd + "/prop", exist_ok=True); ids = [h(q) for q in pl["robin"]]; json.dump(ids, open(s.wd + "/robin.json", "w")); mi = [i for i in dict.fromkeys(ids) if not os.path.exists(f"{s.wd}/robin/{i}.png")]
        if only: fr = {ids[f] for f in only if f < len(ids)}; mi = [i for i in mi if i in fr]
        J.append(dict(fn="robin", args=[RB["W"], RB["H"], RB["k"], RB["b"]], poses=[need[i] for i in mi], ids=mi, dir=s.wd + "/robin"))
        for L, P in pl["props"].items():
            P = [p for p in P if (only is None or p["f"] in only) and not os.path.exists(f"{s.wd}/prop/{L}{p['f']:05d}.png")]; J.append(dict(fn="prop", L=L, args=list(pbox(L)), poses=P, ids=[f"{L}{p['f']:05d}" for p in P], dir=s.wd + "/prop"))
        for jobs, js in ((WJ, "worlds.min.js"), (J, "main.min.js")):
            if not jobs: continue
            run = []
            for k in (0, 1):                                # two render servers share the work
                part = [{**j, "poses": j["poses"][k::2], "ids": j["ids"][k::2]} if j.get("poses") is not None else j for j in jobs if j.get("poses") is not None or k == 0]; f = f"{s.wd}/jobs{k}_{js}.json"; json.dump(part, open(f, "w")); run.append(subprocess.Popen(["node", HERE + "/r3d/studio.mjs", f, js], stdout=subprocess.PIPE, text=True))
            for r in run: o = r.communicate()[0]; print(js, o.strip()[-300:], flush=True); assert r.returncode == 0, "3D render failed"

# ---------------------------------------------------------------- compositing (uint8, premultiplied)
def load(f):
    a = cv2.imread(f, cv2.IMREAD_UNCHANGED); al = cv2.cvtColor(a[:, :, 3], cv2.COLOR_GRAY2BGR); return cv2.merge([cv2.multiply(a[:, :, :3], al, scale=1 / 255), a[:, :, 3]])
def trim(a, m=2):
    y = np.flatnonzero(a[:, :, 3].max(1)); x = np.flatnonzero(a[:, :, 3].max(0))
    if len(y) == 0: return a[:1, :1], 0, 0
    x0, y0 = max(0, x[0] - m), max(0, y[0] - m); return a[y0:y[-1] + m + 1, x0:x[-1] + m + 1], x0, y0
def over(fr, spr, x, y):                                    # spr: BGRA premultiplied, top-left at integer x, y
    H, W = fr.shape[:2]; h, w = spr.shape[:2]; x0, y0, x1, y1 = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
    if x1 <= x0 or y1 <= y0: return
    s = spr[y0 - y:y1 - y, x0 - x:x1 - x]; r = fr[y0:y1, x0:x1]; ia = cv2.cvtColor(cv2.bitwise_not(s[:, :, 3]), cv2.COLOR_GRAY2BGR); cv2.add(cv2.multiply(r, ia, scale=1 / 255), s[:, :, :3], dst=r)
def put(fr, spr, x, y, sc=1., rot=0., ax=.5, ay=.5, a=1.):  # anchor (ax, ay) of the sprite lands on x, y
    if sc <= .01 or a <= .01: return
    h, w = spr.shape[:2]; co, si = cos(rot) * sc, sin(rot) * sc; P = np.array([[-ax * w, -ay * h], [(1 - ax) * w, -ay * h], [(1 - ax) * w, (1 - ay) * h], [-ax * w, (1 - ay) * h]]); Q = np.stack([P[:, 0] * co - P[:, 1] * si + x, P[:, 0] * si + P[:, 1] * co + y], 1); X0, Y0 = np.floor(Q.min(0)).astype(int) - 1; X1, Y1 = np.ceil(Q.max(0)).astype(int) + 1
    X0c, Y0c, X1c, Y1c = max(X0, 0), max(Y0, 0), min(X1, fr.shape[1]), min(Y1, fr.shape[0])
    if X1c <= X0c or Y1c <= Y0c: return
    M = np.array([[co, -si, x - (ax * w * co - ay * h * si) - X0c], [si, co, y - (ax * w * si + ay * h * co) - Y0c]]); o = cv2.warpAffine(spr, M, (int(X1c - X0c), int(Y1c - Y0c)), flags=cv2.INTER_AREA if sc < .5 else cv2.INTER_LINEAR)
    if a < 1: o = cv2.convertScaleAbs(o, alpha=a)
    over(fr, o, int(X0c), int(Y0c))
def cairo_sprite(w, h, draw):
    a = np.zeros((h, w, 4), np.uint8); s = cairo.ImageSurface.create_for_data(memoryview(a).cast("B"), cairo.FORMAT_ARGB32, w, h, w * 4); c = cairo.Context(s); draw(c); s.finish(); return a

def smooth_v(x): return x * x * (3 - 2 * x)

class Film:
    def __init__(s, wd, fm):
        s.sh = Show(wd); s.wd = wd; s.fm = fm; s.F = FMT[fm]; s.A = HERE + "/cache"; s.ids = json.load(open(wd + "/robin.json")); s.c = {}; s.pl = json.load(open(wd + "/plan.json"))["robin"]; s.tall = fm == "tall"
        s.shadow = cairo_sprite(400, 80, lambda c: [(c.save(), c.translate(200, 40), c.scale(196 * (1 - i / 14), 38 * (1 - i / 14)), c.arc(0, 0, 1, 0, 2 * pi), c.set_source_rgba(.03, .09, .1, .052), c.fill(), c.restore()) for i in range(13)])
        s.glow = cairo_sprite(900, 900, lambda c: s._glow(c))
    def _glow(s, c): g = cairo.RadialGradient(450, 450, 60, 450, 450, 450); [g.add_color_stop_rgba(o, 1, .93, .62, a) for o, a in ((0, .75), (.45, .32), (1, 0))]; c.set_source(g); c.paint()
    def spr(s, n): return s.c.setdefault(n, None) if s.c.get(n) is not None else s.c.__setitem__(n, trim(load(f"{s.A}/spr/{n}.png"))[0]) or s.c[n]
    def world(s, n, ly):
        k = (n, ly)
        if k not in s.c:
            f = f"{s.A}/{s.fm}/{n}_{ly}.png"; a = load(f) if os.path.exists(f) else None
            if a is not None and ly == "front": y = np.flatnonzero(a[:, :, 3].max(1)); y0 = y[0] if len(y) else a.shape[0] - 1; a = (a[y0:], y0)
            s.c[k] = a
        return s.c[k]
    def sky(s, n):
        k = ("sky", n)
        if k not in s.c: a, b = [np.array(rgb(h)[::-1]) * 255 for h in SKY.get(n, ("#58bff0", "#fdf6dc"))]; H = s.F["H"]; t = np.clip(np.arange(H) / (s.F["hz"] * 1.02), 0, 1)[:, None]; g = a * (1 - t) + b * t; d = np.random.default_rng(1).uniform(-.5, .5, (H, s.F["W"], 1)); s.c[k] = np.clip(g[:, None] + d, 0, 255).astype(np.uint8)
        return s.c[k]
    def bg(s, fr, n, t, ox, z, cx, cy, layer):
        """one world, shifted sideways by ox, camera zoom z about (cx, cy)"""
        W, H = s.F["W"], s.F["H"]
        if layer == "back":
            sk = s.sky(n); x0, x1 = max(0, ox), min(W, W + ox)
            if x1 <= x0: return
            fr[:, x0:x1] = sk[:, x0 - ox:x1 - ox]; v = fr[:, x0:x1]
            if n == "night":
                for i in range(70): x, y = (i * 733 % 1000) / 1000 * W + ox, (i * 379 % 1000) / 1000 * s.F["hz"] * .8; b = .45 + .55 * abs(sin(t * 1.5 + i)); cv2.circle(fr, (int(x), int(y)), 2 + (i % 3 == 0), (int(230 * b), int(245 * b), int(255 * b)), -1, cv2.LINE_AA) if x0 < x < x1 else None
            elif n != "stage":
                c = s.spr("cloud" + {"rain": "c3d0e0", "patch": "ffe9d2", "woods": "ffe9d2", "savanna": "ffe9d2"}.get(n, "ffffff"))
                for i in range(4 if s.tall else 5): sc = (.62, .4, .8, .34, .52)[i]; w = c.shape[1] * sc; x = ((i * .27 + .08) * (W + 500) + t * (9 + 9 * sc)) % (W + 500) - 250; put(v, c, x + ox - x0, s.F["hz"] * (.16, .42, .3, .58, .1)[i] + 5 * sin(t * .5 + i), sc)
            a = s.world(n, "back"); M = np.array([[z / 1.1, 0, cx - z * cx + ox], [0, z / 1.1, cy - z * cy]]); M[0, 0] = M[1, 1] = z / 1.1
            o = cv2.warpAffine(a, M, (W, H), flags=cv2.INTER_LINEAR); over(v, o[:, x0:x1], 0, 0)
            if n == "rain":
                q = v.copy(); [cv2.line(q, (int(x), int(y)), (int(x - 7), int(y + 40)), (255, 246, 232), 3, cv2.LINE_AA) for i in range(90) for x, y in [((i * 137.5) % W + ox - x0, (i * 71.3 + t * 1300) % (H + 60) - 50)]]; cv2.addWeighted(q, .42, v, .58, 0, dst=v)
        else:
            r = s.world(n, "front")
            if r is None: return
            a, y0 = r; h, w = a.shape[:2]; k = ("map", h, w)
            if k not in s.c: yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); s.c[k] = (xx, yy, (1 - yy / h) ** 1.6 * 15, xx / 170)
            xx, yy, am, ph = s.c[k]; sw = np.sin(ph[0] + t * 1.9).astype(np.float32); o = cv2.remap(a, xx + am * sw, yy, cv2.INTER_LINEAR); z2 = (1 + (z - 1) * 1.8) / 1.1; put(fr, o, W / 2 + ox, H + 2, z2, 0, .5, 1.)
    def bar(s, l, t, col):
        """karaoke bar: each word lights up exactly while it is sung"""
        F = s.F; ws = l["words"]; act = max([i for i, (w, a, b) in enumerate(ws) if t >= a - .05] or [-1]); k = ("bar", l["start"], act)
        if k not in s.c:
            fs = 76 if not s.tall else 70; cc = cairo.Context(cairo.ImageSurface(cairo.FORMAT_ARGB32, 4, 4)); cc.select_font_face(FONT); cc.set_font_size(fs); sp = fs * .30; wd = [cc.text_extents(w)[4] for w, _, _ in ws]; rows = [[]]; x = 0
            for i, q in enumerate(wd):
                if x + q > F["lw"] - 110 and rows[-1]: rows.append([]); x = 0
                rows[-1].append(i); x += q + sp
            if len(rows) > 1 or (s.tall and sum(wd) + sp * (len(wd) - 1) > 720):          # two even lines, broken at the comma when there is one
                cost = lambda n: max(sum(wd[:n]) + sp * (n - 1), sum(wd[n:]) + sp * (len(wd) - n - 1)) - (170 if ws[n - 1][0].endswith(",") else 0); n = min(range(1, len(ws)), key=cost); rows = [list(range(n)), list(range(n, len(ws)))]
            RW = [sum(wd[i] for i in r) + sp * (len(r) - 1) for r in rows]; bw = int(max(RW) + 110); bh = int(fs * 1.18 * len(rows) + 46)
            def d(c):
                for j in range(8): rr(c, 14 - j, 18 - j * .6, bw + 2 * j, bh + 2 * j, 48, '#0b2b28', .03)
                rr(c, 14, 10, bw, bh, 48, '#ffffff'); rr(c, 20, 16, bw - 12, bh - 12, 42, '#fff8e4');
                for r, row in enumerate(rows):
                    x = 14 + (bw - RW[r]) / 2; y = 10 + 23 + fs * .90 + r * fs * 1.18
                    for i in row: big = i == 0 and "prop" in l; text(c, ws[i][0], x, y - (5 if i == act else 0), fs, (col or '#ea2f35') if i == act or (big and i < act) else '#1f5a4c' if i > act else '#3f9a55', 'l'); x += wd[i] + sp
            s.c[k] = cairo_sprite(bw + 28, bh + 34, d)
        return s.c[k]
    def pill(s, w, hi, col):
        k = ("pill", w)
        if k not in s.c:
            cc = cairo.Context(cairo.ImageSurface(cairo.FORMAT_ARGB32, 4, 4)); cc.select_font_face(FONT); cc.set_font_size(92); W = [cc.text_extents(x)[4] for x in w]; tw = sum(W); i = w.lower().find(hi.lower())
            def d(c):
                for j in range(8): rr(c, 12 - j, 16 - j * .6, tw + 90 + 2 * j, 118 + 2 * j, 59, '#0b2b28', .03)
                rr(c, 12, 8, tw + 90, 118, 59, '#ffffff'); x = 57
                for j, ch in enumerate(w): text(c, ch, x, 97, 92, col if j == i else '#1f5a4c', 'l'); x += W[j]
            s.c[k] = cairo_sprite(int(tw + 114), 146, d)
        return s.c[k]
    def water(s, fr, x, y, w, t, z):
        """a patch of moving sea drawn over whatever floats in it"""
        a = s.world("sea", "back"); H, W = fr.shape[:2]; k = ("wmask", w)
        if k not in s.c: hh = 150; yy, xx = np.mgrid[0:hh, -int(w):int(w)].astype(np.float32); edge = 10 * np.sin(xx / 34) + 6 * np.sin(xx / 15 + 1); m = np.clip((yy - 26 - edge) / 9, 0, 1) * np.clip((w - np.abs(xx)) / 60, 0, 1) * np.clip((hh - yy) / 40, 0, 1); fo = np.exp(-((yy - 30 - edge) / 5) ** 2) * np.clip((w - np.abs(xx)) / 60, 0, 1) * .85; s.c[k] = (m, fo)
        m, fo = s.c[k]; h, ww = m.shape; X, Y = int(x - ww / 2 + 8 * sin(t * 1.6)), int(y - 30); x0, y0, x1, y1 = max(0, X), max(0, Y), min(W, X + ww), min(H, Y + h)
        if x1 - x0 < 4 or y1 <= y0: return
        src = cv2.resize(a[int(y0 * 1.1):int(y1 * 1.1), int(x0 * 1.1):int(x1 * 1.1), :3], (x1 - x0, y1 - y0)).astype(np.float32); r = fr[y0:y1, x0:x1].astype(np.float32); M = m[y0 - Y:y1 - Y, x0 - X:x1 - X, None]; f = fo[y0 - Y:y1 - Y, x0 - X:x1 - X, None]; o = r * (1 - M) + src * M; fr[y0:y1, x0:x1] = np.clip(o * (1 - f) + 255 * f, 0, 255).astype(np.uint8)
    def confetti(s, fr, p, x, y, w):
        R = random.Random(5); C = [(77, 77, 255), (61, 201, 255), (236, 180, 66), (60, 201, 116), (240, 140, 176)]
        for i in range(46):
            X = x + R.uniform(-w, w); v = R.uniform(130, 300); Y = y - 60 + v * p + 60 * p * p - 260 * max(0, .5 - p); a = p * 6 + i; q = abs(cos(p * 7 + i)); c, z = cos(a), sin(a); P = np.array([[-13, -8 * q], [13, -8 * q], [13, 8 * q], [-13, 8 * q]]) @ np.array([[c, z], [-z, c]]) + [X + 24 * sin(p * 5 + i), Y]; cv2.fillConvexPoly(fr, np.round(P * 8).astype(np.int32), C[i % 5], cv2.LINE_AA, 3) if p < 3 else None
    def frame(s, f):
        t = f / FPS; F = s.F; W, H = F["W"], F["H"]; sh = s.sh; i = sh.at(t); q = sh.shots[i]; p = t - q["a"]; fr = np.zeros((H, W, 3), np.uint8); pv = sh.shots[i - 1] if i else None; bt = sh.beat(t); D = .62
        slide = pv is not None and pv["bg"] != q["bg"] and p < D; e = smooth(p / D) if slide else 1; cx, cy = F["hero"][0] * .5 + W * .25, F["hero"][1]
        zf = lambda S, x: 1 + .045 * smooth(x / max(1.5, S["b"] - S["a"])) * .999 if S["kind"] == "line" and "prop" in S else 1.0; z = zf(q, p); zp = zf(pv, pv["b"] - pv["a"]) if pv else 1
        cam = lambda x, y, k=1.: (cx + (x - cx) * z, cy + (y - cy) * z)
        if slide:
            ov = 300 * sin(pi * e); oa, ob = round(-e * W + ov / 2), round((1 - e) * W - ov / 2); s.bg(fr, pv["bg"], t, oa, zp, cx, cy, "back"); g = np.zeros_like(fr); s.bg(g, q["bg"], t, ob, z, cx, cy, "back"); x0, x1 = max(0, ob), min(W, oa + W)
            if x1 - x0 > 2: a = (smooth_v(np.linspace(0, 1, x1 - x0)) * 255).astype(np.uint8)[None, :, None]; a = np.broadcast_to(a, (H, x1 - x0, 3)).copy(); fr[:, x0:x1] = cv2.add(cv2.multiply(fr[:, x0:x1], cv2.bitwise_not(a), scale=1 / 255), cv2.multiply(g[:, x0:x1], a, scale=1 / 255))
            fr[:, max(0, x1):] = g[:, max(0, x1):]
        else: s.bg(fr, q["bg"], t, 0, z, cx, cy, "back")
        if slide and "prop" in pv: s.hero(fr, pv, f, t, -e * W, zp, cx, cy, 1)
        ox = (1 - e) * W
        if "prop" in q: s.hero(fr, q, f, t, ox, z, cx, cy, 1 if i + 1 < len(sh.shots) and sh.shots[i + 1]["bg"] != q["bg"] else smooth((q["b"] - t) / .16))
        if q["kind"] != "line" or "scene" in q: s.party(fr, q, f, t, p, bt, ox, i)
        r = s.pl[min(f, len(s.pl) - 1)]; (rx, ry), rs = s.place(i, p)
        if "prop" not in q or not slide: rx, ry = cam(rx, ry)
        g = 1 - min(.5, r["lift"] / 260); q["bg"] == "sea" or put(fr, s.shadow, rx, ry + 2, .92 * g * z); a = load(f"{s.wd}/robin/{s.ids[min(f, len(s.ids) - 1)]}.png"); put(fr, a, rx, ry, z * rs, 0, .5, 1 - RB["b"] / RB["H"])
        for S, o2 in ((pv, -e * W), (q, ox)) if slide else ((q, 0),):
            if S["bg"] == "sea": put(fr, s.spr("boat"), rx + (o2 if slide else 0), ry + 34 + 5 * sin(t * 2.2), 1.06 * z * F["rs"], .03 * sin(t * 1.7), .5, .5); s.water(fr, rx + (o2 if slide else 0), ry + 64, 330 * F["rs"], t, z)
        if "prop" in q and q["prop"] in ("U",): s.hero(fr, q, f, t, ox, z, cx, cy, 1, True)
        if slide: s.bg(fr, pv["bg"], t, -round(e * W), zp, cx, cy, "front"); s.bg(fr, q["bg"], t, W - round(e * W), z, cx, cy, "front")
        else: s.bg(fr, q["bg"], t, 0, z, cx, cy, "front")
        if slide:                                                 # a gust of leaves carries us to the next place
            sx = (1 - e) * W; R = random.Random(i)
            for j in range(20): put(fr, s.spr(f"lf{j % 3}"), sx + R.uniform(-260, 260) + 90 * sin(p * 8 + j), R.uniform(.05, .95) * H + 70 * sin(p * 6 + j * 2), R.uniform(.35, .85) * sin(pi * clamp(p / D)) ** .6, p * R.uniform(-8, 8) + j)
        # letters, word and lyric: on screen only while their own line is being sung
        if q["kind"] == "line":
            l = sh.L[q["i"]]; o = smooth((min(q["b"], l["end"] + HOLD) - t) / .14); col = q.get("col")
            if "prop" in q:
                k = (t - l["words"][0][1] + .1) / .5
                if k > 0 and q.get("big"): b = .035 * max(0, cos(bt * 2 * pi)); put(fr, s.spr("L_" + q["big"] + col[1:]), F["big"][0] + (330 if q["prop"] == "U" and not s.tall else 0), F["big"][1], pop(k) * o * (1.04 if not s.tall else 1.12) * (1 + b), .035 * sin(t * 3))
                wt = sh.w(l, (q.get("label") or "~").split()[0][:4], l["start"] + .8); k = (t - wt + .08) / .45
                if k > 0 and q.get("label"): put(fr, s.pill(q["label"], q["label"][0] if q["prop"] != "X" or "big" not in q else "x", col), *F["label"], pop(k) * o * F["ls"])
            put(fr, s.bar(l, t, col), *F["lyric"], min(1, .6 + .4 * smooth((p - .06) / .18)) * o if p > .06 else 0, 0, .5, .5)
        return fr
    def place(s, i, p):
        """where Chirpleaf stands: beside the picture, or centre stage for a dance; walks over between the two"""
        F = s.F; W = F["W"]
        def spot(q): return ((W / 2, F["robin"][1] - (0 if not s.tall else 10)), F["rs"] * (1.14 if not s.tall else 1.2)) if q.get("scene") == "move" else (F["robin"], F["rs"])
        a, ra = spot(s.sh.shots[max(0, i - 1)]); b, rb = spot(s.sh.shots[i]); e = smooth(p / .6); return (lerp(a[0], b[0], e), lerp(a[1], b[1], e)), lerp(ra, rb, e)
    def hero(s, fr, q, f, t, ox, z, cx, cy, vis, top=False):
        L = q["prop"]; F = s.F; p = t - q["a"]; fn = f"{s.wd}/prop/{L}{f:05d}.png"
        if vis <= .01 or not os.path.exists(fn) or (L == "U" and not top and p > 0 and s.sh.at(t) == s.sh.shots.index(q)): return
        l = s.sh.L[q["i"]]; W = lambda w, d: s.sh.w(l, w, l["start"] + d) - q["a"]; w, h, k, b = pbox(L); x, y = F["hero"]; rx, ry = F["robin"]; sc = 1.; rot = 0
        if L == "B": e = smooth((p - W("over", 1.6) + .3) / .9); x = lerp(x + 170 * sin(p * 2.2), rx + 24 * sin(t * 2), e); y = lerp(y - 20 + 80 * sin(p * 4.1), ry - 325 + 14 * sin(t * 4), e); sc = lerp(1.05, .62, e)
        if L == "U": e = smooth((p - W("wide", 2.4) + .25) * 1.8); x = lerp(x, rx + 118, e); y = lerp(y, ry - 205, e); sc = lerp(1, .98, e)
        if L == "T" and s.tall: x -= 75
        if L == "M" or L == "S": put(fr, s.glow, cx + (x + ox - cx) * z, cy + (y - 270 - cy) * z, 1.15 + .04 * sin(t * 3))
        if L in "ADEFGHJPTXZ" and L != "F": put(fr, s.shadow, cx + (x + ox + (100 * sin(p * 1.5) if L == "D" and p < W("two", 2.) else 0) - cx) * z, cy + (y + 2 - cy) * z, {"P": 1.9, "T": 1.2, "Z": 1.1}.get(L, .95) * z, 0, .5, .5, .9)
        a = load(fn); put(fr, a, cx + (x + ox - cx) * z, cy + (y - cy) * z, z * sc * vis, rot, .5, 1 - b / h)
        g = lambda w, d: p - W(w, d)
        if L == "W" and p > .1: s.water(fr, cx + (x + ox - 10 - cx) * z, cy + (y - 78 - cy) * z, 400, t, z)
        if L == "K": A = cx + (rx + 150 - cx) * z, cy + (ry - 330 - cy) * z; B = cx + (x + ox - 40 - cx) * z, cy + (y - 250 - cy) * z; P = [(lerp(A[0], B[0], j / 24), lerp(A[1], B[1], j / 24) + 60 * sin(pi * j / 24)) for j in range(25)]; cv2.polylines(fr, [np.round(np.array(P) * 8).astype(np.int32)], False, (255, 255, 255), 4, cv2.LINE_AA, 3) if abs(ox) < 5 else None
        if L in "TZ" and g({"T": "won", "Z": "way"}[L], 2.) > 0: s.confetti(fr, g({"T": "won", "Z": "way"}[L], 2.), F["W"] / 2, F["hero"][1] - 560, F["W"] * .5)
        if L == "V" and g("music", 1.9) > -.2:
            for j in range(6): e = (t * .45 + j / 6) % 1; put(fr, s.spr("note" + COL[j % 5][1:]), x + ox + 330 * e * cos(-1.5 + j * .55), y - 300 - 330 * e, .42 * sin(e * pi), .25 * sin(t * 4 + j))
        for w, d, n in {"A": [("shiny", .9, "star")], "C": [("sweet", 2.6, "heart")], "Q": [("crown", 2.4, "star")], "I": [("yum", 2.6, "heart")], "S": [("warms", 1.8, "heart")]}.get(L, []):
            e = g(w, d)
            if 0 < e < 1.5: [put(fr, s.spr(n + ("ffd23c" if n == "star" else "ff5d7d")), x + ox + cos(j * pi / 3 + .5) * (230 + 90 * e), y - 260 + sin(j * pi / 3 + .5) * (210 + 60 * e) - 40 * e, .3 * sin(clamp(e / 1.5) * pi), .3 * sin(t * 5 + j)) for j in range(6)]
    def party(s, fr, q, f, t, p, bt, ox, i):
        F = s.F; W, H = F["W"], F["H"]; hx, hy = F["hero"]; T = s.tall; hop = lambda k: 26 * abs(sin(bt * pi + k)); fk = int(t * FPS) % (2 * LOOP - 2); fk = fk if fk < LOOP else 2 * LOOP - 2 - fk
        if q.get("scene") == "move": return s.dance(fr, q, t, p, bt, ox, i, fk)
        if q.get("scene") == "count": return s.count(fr, q, t, p, bt, ox, i, fk)
        def friend(L, x, y, sc, k): put(fr, s.shadow, x, y, .6 * sc); put(fr, s.lp(L, fk), x, y - hop(k) * sc, sc, .05 * sin(bt * pi + k), .5, 1 - 40 / 640)
        sc = q.get("scene"); kind = q["kind"]; l = s.sh.L[q["i"]] if "i" in q else None; ws = {}
        if l: [ws.setdefault(w.lower().strip(",.!?"), a) for w, a, b in l["words"]]
        spots = [(.52, 0), (.70, 26), (.88, 0)] if not T else [(.47, -300), (.68, -235), (.865, -300)]; ents = clamp((t - q["a"]) / .3) if (i == 0 or s.sh.shots[i - 1].get("kind") == "line" and "prop" in s.sh.shots[i - 1]) else 1
        def friends():
            for (x, dy), L, k in zip(spots, FRIENDS, (0, 1.2, 2.2)): friend(L, x * W + ox, F["robin"][1] - 40 + dy, .92 if not T else .62, k)
        if sc not in ("atoz", "garden"): friends()
        if sc == "abc":
            for j, c in enumerate("ABC"): a = ws.get(c.lower(), q["a"] + .3 + j * .3); k = (t - a + .08) / .45; put(fr, s.spr("n_" + c), (.52 + .18 * j if not T else .22 + .28 * j) * W + ox, (H * .27 if not T else H * .20) - 14 * abs(sin(bt * pi + j)), pop(k) * (.98 if not T else .86), .06 * sin(t * 3 + j)) if k > 0 else None
        if sc == "garden":
            g = ws.get("garden", q["a"] + .9)
            for j in range(7): k = (t - g + .1 - j * .07) / .5; x = (.36 + .1 * j if not T else .08 + .14 * j) * W; put(fr, s.spr(f"fl{j % 5}"), x + ox, (H * .70 if not T else H * .60) - 18 * (j % 2), pop(k) * .62, .07 * sin(t * 3 + j), .5, 1.) if k > 0 else None
            g = ws.get("tree", q["a"] + 2.6); k = (t - g + .1) / .55
            if k > 0: put(fr, s.lp("treeface", fk), (.70 if not T else .60) * W + ox, H * (.655 if not T else .575), pop(k) * (.92 if not T else 1.05), .03 * sin(t * 3), .5, 1 - 40 / 760)
            friends()
        if sc == "clap":
            for j, c in enumerate(("one", "two", "three")): a = ws.get(c, q["a"] + 2 + .5 * j); k = (t - a + .06) / .45; put(fr, s.spr(f"n_{j + 1}"), (.52 + .18 * j if not T else .22 + .28 * j) * W + ox, (H * .27 if not T else H * .20) - 10 * abs(sin(bt * pi)), pop(k) * (1.02 if not T else .9), .05 * sin(t * 4 + j)) if k > 0 else None
            c = ws.get("clap", q["a"]);
            for j in range(4): a = s.sh.B[np.searchsorted(s.sh.B, c) + j] if np.searchsorted(s.sh.B, c) + j < len(s.sh.B) else 1e9; k = (t - a) / .4; [put(fr, s.spr("starffd23c"), F["robin"][0] + ox + cos(m * pi / 3 + j) * (110 + 130 * k), F["robin"][1] - 440 + sin(m * pi / 3 + j) * (60 + 90 * k), .2 * sin(k * pi), k * 2) for m in range(6)] if 0 < k < 1 else None
        if sc == "atoz":
            a0 = ws.get("alphabet", q["a"] + .3); a1 = ws.get("z", a0 + 2.6); R = 3 if not T else 5; N = [9, 9, 8] if not T else [5, 5, 5, 5, 6]; m = 0
            for r in range(R):
                for j in range(N[r]):
                    k = (t - a0 - (a1 - a0) * m / 27) / .4; x = ((.375 + .066 * j + (.033 if N[r] == 8 else 0)) if not T else (.12 + .19 * j if N[r] == 5 else .09 + .164 * j)) * W + ox; y = (H * (.21 + .185 * r) if not T else H * (.075 + .083 * r)) + 9 * sin(t * 3 + m * .7); S = (.60 if not T else .66) * (1 + .22 * max(0, 1 - abs(k - 1.2)))
                    if k > 0: e = pop(k) * S; o = s.spr(f"fl{m % 5}"); put(fr, o, x, y, e, .06 * sin(t * 3 + m), .5, .36); put(fr, s.disc(), x, y - 2, e * .94); put(fr, s.spr("a_" + chr(65 + m)), x, y - 2, e * 1.18)
                    m += 1
            if t > a1: s.confetti(fr, t - a1, W / 2, H * .1, W * .5)
        if kind == "title":
            k = (p - .15) / .6; o = smooth((q["b"] - t) / .25);
            if k > 0: put(fr, s.title(), (.66 if not T else .5) * W, (.27 if not T else .20) * H, pop(k) * o * (1 if not T else .86) * (1 + .02 * sin(t * 3)), .015 * sin(t * 2))
        if kind == "bye":
            k = (p - .3) / .5
            if k > 0: put(fr, s.title(1), (.66 if not T else .5) * W, (.27 if not T else .20) * H, pop(k) * (1 if not T else .86), .015 * sin(t * 2))
        if kind != "line" or sc in ("abc",):
            for j in range(7): e = (t * .22 + j / 7) % 1; put(fr, s.spr("note" + COL[j % 5][1:]), ((j * .37 + .12) % 1) * W + 30 * sin(t * 2 + j) + ox, H * (.62 - .5 * e), .34 * sin(e * pi), .25 * sin(t * 3 + j), .5, .5, .95)
    def dance(s, fr, q, t, p, bt, ox, i, fk):
        F = s.F; W, H = F["W"], F["H"]; T = s.tall; l = s.sh.L[q["i"]]; mv = q["move"]; z = s.sh.w(l, "freeze"); ice = mv == "freeze" and t > (z or l["start"] + 1.2) + .12
        if ice: b0 = s.sh.beat((z or l["start"] + 1.2) + .12); bt = b0; fk = 20
        o = smooth((min(q["b"], l["end"] + HOLD) - t) / .14); c = q.get("card"); base = F["robin"][1]
        for L, x, dy, k in zip(TROUPE if not T else ["F", "D"], (.125, .285, .715, .875) if not T else (.14, .86), (0, -46, -46, 0) if not T else (-330, -385, -385, -330), (0, 1.1, 2.1, .6)):
            sc = .80 if not T else .54; h = {"jump": 150 * abs(sin(bt * pi / 2)), "bend": 0, "sway": 8}.get(mv, 34 * abs(sin(bt * pi + k * .3))) * sc; ro = {"wiggle": .2 * sin(bt * 2 * pi), "sway": .16 * sin(bt * pi / 2), "stomp": .1 * sin(bt * pi)}.get(mv, .05 * sin(bt * pi + k)); sy = 1 - (.16 * (.5 - .5 * cos(bt * pi / 2)) if mv == "bend" else 0); sx = -1 if mv == "spin" and int(bt) % 2 else 1
            put(fr, s.shadow, x * W + ox, base + dy, .6 * sc); a = s.lp(L, fk); a = cv2.flip(a, 1) if sx < 0 else a; a = cv2.resize(a, None, fx=1, fy=sy) if sy < .995 else a; put(fr, a, x * W + ox, base + dy - h, sc, ro, .5, 1 - 40 / 640)
        if c and p > .1:
            n = s.spr("K_" + re.sub(r"\W", "", c) + cardcol(q)[1:]); fit = min(1., (W - 120) / n.shape[1]) * (1 if not T else 1.1); fit = min(fit, (W - 70) / n.shape[1]); tw = s.sh.w(l, re.sub(r"\W", "", c.split()[0].lower())[:4], l["start"]); k = (t - tw + .1) / .5
            side = mv == "jump" and not T; fit = min(fit, (.32 * W if side else W - 130) / n.shape[1])      # a jumping singer would cover a title above his head
            if k > 0: put(fr, n, (W / 2 if not side else .19 * W) + ox, (165 if not T else 330) + 95 * side - (0 if ice else 12 * abs(sin(bt * pi))), min(1.08, pop(k)) * o * fit, 0 if ice else .03 * sin(bt * pi))
        key = {"spin": "round"}.get(mv, mv)[:4]; hits = [a for w, a, b in l["words"] if w.lower().startswith(key)]; hits = hits[1:] if len(hits) > 2 else []
        cnt = [a for w, a, b in l["words"] if w.lower().strip(",.!?") in ("one", "two", "three")]
        for j, a in enumerate(hits or cnt):
            k = (t - a + .04) / .4; e = smooth((a + .75 - t) / .15); z = (-1) ** j * (390 if not T else 360); up = 0
            if not hits and len(cnt) == 3: z = (j - 1) * (390 if not T else 360); up = (j == 1) * (245 if not T else 330); e = o      # "one two three" reads left to right and stays
            if k > 0 and e > 0 and j < 9: put(fr, s.spr(f"n_{j + 1}"), W / 2 + z + ox, base - (520 if not T else 660) - up, pop(k) * e * .62, .1 * sin(t * 5 + j)); [put(fr, s.spr("starffd23c"), W / 2 + ox + cos(m * pi / 4 + j) * (230 + 150 * k), base - 230 + sin(m * pi / 4 + j) * (200 + 120 * k), .2 * sin(clamp(k / 1.6) * pi)) for m in range(8)]
        if not ice:
            for j in range(6): e = (t * .22 + j / 6) % 1; put(fr, s.spr("note" + COL[j % 5][1:]), ((j * .37 + .12) % 1) * W + 30 * sin(t * 2 + j) + ox, H * (.6 - .5 * e), .3 * sin(e * pi), .25 * sin(t * 3 + j))
    def count(s, fr, q, t, p, bt, ox, i, fk):
        """n friends pop in one by one with their number"""
        F = s.F; W, H = F["W"], F["H"]; T = s.tall; l = s.sh.L[q["i"]]; n = int(q.get("n", 3)); L = q["item"]; NUM = "one two three four five six seven eight nine ten".split(); a0 = l["start"] + .12; a1 = max(a0 + .9, l["start"] + .62 * (l["end"] - l["start"])); at = [s.sh.w(l, NUM[j]) for j in range(n)]; at = at if all(x is not None for x in at) else [a0 + (a1 - a0) * j / max(1, n - 1) for j in range(n)]; o = smooth((min(q["b"], l["end"] + HOLD) - t) / .14)
        rows = [n] if n <= (5 if not T else 3) else [(n + 1) // 2, n // 2]; m = 0
        for r, c in enumerate(rows):
            for j in range(c):
                w = min(.17, .60 / c) if not T else min(.30, .93 / c); x = ((.655 if not T else .5) + (j - (c - 1) / 2) * w) * W + ox; y = ((.735 if len(rows) == 1 else .56 + .26 * r) if not T else (.475 if len(rows) == 1 else .30 + .17 * r)) * H; sc = min(.95, (w * W) / 330) * (1 if len(rows) == 1 else .8 if not T or c <= 3 else .94); k = (t - at[m] + .06) / .5
                if k > 0: put(fr, s.shadow, x, y, .55 * sc); put(fr, s.lp(L, (fk + 11 * m) % LOOP), x, y - 18 * abs(sin(bt * pi + m)) * sc, pop(k) * sc, .05 * sin(bt * pi + m), .5, 1 - 40 / 640); put(fr, s.spr(f"n_{m + 1}"), x, y - {"K": 545, "C": 535, "B": 470, "O": 450, "L": 330, "E": 420}.get(L, 400) * sc, pop(k) * o * .5 * max(.8, sc), .06 * sin(t * 3 + m))
                m += 1
    def lp(s, L, k):
        if (L, k) not in s.c: s.c[(L, k)] = load(f"{s.A}/{L}/{k:05d}.png")
        return s.c[(L, k)]
    def disc(s): return s.c.setdefault("disc", cairo_sprite(140, 140, lambda c: (c.arc(70, 70, 62, 0, 2 * pi), c.set_source_rgba(1, .72, .16, 1), c.fill(), c.arc(70, 70, 55, 0, 2 * pi), c.set_source_rgba(.98, .62, .12, 1), c.fill()))) if "disc" not in s.c else s.c["disc"]
    def title(s, bye=0):
        k = ("title", bye)
        if k not in s.c:
            a, b = ("See you", "soon!") if bye else s.sh.T.get("title", ["Alphabet", "Garden"])
            def d(c):
                for tx, y, fs, co in ((a, 190, 190, '#ffffff'), (b, 370, 190, '#ffe14d')):
                    for j in range(7): text(c, tx, 500, y + 16 + j, fs, '#0b2b28', outline='#0b2b28', ow=20, a=.05)
                    text(c, tx, 500, y + 8, fs, '#1c6b48', outline='#1c6b48', ow=22); text(c, tx, 500, y, fs, co, outline='#2f9a5c', ow=15)
                if not bye: rr(c, 285, 415, 430, 66, 33, '#ffffff'); text(c, 'Chirpleaf Club', 500, 462, 50, '#ea5a35')
            s.c[k] = cairo_sprite(1000, 500, d)
        return s.c[k]

def encode(film, a, b, out):
    W, H = film.F["W"], film.F["H"]; tmp = out + ".part.mp4"
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", "-g", "60", "-threads", "1", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-vf", "scale=out_color_matrix=bt709:out_range=tv", tmp], stdin=subprocess.PIPE)
    for f in range(a, b): p.stdin.write(film.frame(f).tobytes()); film.c = {k: v for k, v in film.c.items() if not (isinstance(k, tuple) and k[0] == "bar" and f % 300 == 0)}
    p.stdin.close(); assert p.wait() == 0; os.replace(tmp, out)

if __name__ == "__main__":
    cmd, wd = sys.argv[1:3]
    if cmd == "plan": Show(wd).plan()
    elif cmd == "bake": Show(wd).bake([int(x) for x in sys.argv[3].split(",")] if len(sys.argv) > 3 else None)
    elif cmd == "still": cv2.imwrite(sys.argv[5], Film(wd, sys.argv[3]).frame(int(float(sys.argv[4]) * FPS)))
    elif cmd == "seg": encode(Film(wd, sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]), sys.argv[6])
    elif cmd == "film":
        fm, out = sys.argv[3:5]; T = json.load(open(wd + "/timeline.json")); t0, t1 = (float(sys.argv[5]), float(sys.argv[6])) if len(sys.argv) > 6 else (0, T["dur"]); a, b = round(t0 * FPS), round(t1 * FPS); N = max(2, round((b - a) / 450)); N += N % 2; cut = [a + (b - a) * i // N for i in range(N + 1)]; segs = [f"{wd}/{fm}_{x}_{y}.mp4" for x, y in zip(cut, cut[1:])]; todo = [(x, y, z) for x, y, z in zip(cut, cut[1:], segs) if not os.path.exists(z)]; run = []
        while todo or run:
            while todo and len(run) < 2: x, y, z = todo.pop(0); run.append(subprocess.Popen([sys.executable, __file__, "seg", wd, fm, str(x), str(y), z]))
            run[0].wait() if len(run) == 2 or not todo else None; bad = [r for r in run if r.poll() not in (None, 0)]; assert not bad, "segment failed"; run = [r for r in run if r.poll() is None]
        open(f"{wd}/{fm}.txt", "w").writelines(f"file '{os.path.abspath(x)}'\n" for x in segs); fade = t1 < T["dur"] - .1
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", f"{wd}/{fm}.txt", "-ss", str(t0), "-t", str(t1 - t0), "-i", wd + "/song.wav", "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k"] + (["-af", f"afade=t=out:st={t1 - t0 - 0.8:.3f}:d=0.8"] if fade else []) + ["-movflags", "+faststart", "-shortest", out], check=True); print("wrote", out)
