"""Thumbnail + YouTube metadata + quality gate.  pack.py thumb ep.json wd out.jpg | pack.py meta ep.json wd key out.json | pack.py check wd video.mp4 wide|tall [t0 t1]"""
import sys, json, os, re, subprocess
from engine import *
def thumb(ep, wd, out):
    T = ep["thumb"]; d = wd + "/thumb"; os.makedirs(d, exist_ok=True); J = [dict(fn="robin", args=[1100, 1060, 205, 60], poses=[dict(wl=1.5, wr=2.45, yaw=.22, eyes="open", mouth=1, lean=.06, brow=1, lx=.2, spr=-.15)], ids=["robin"], dir=d)]
    word = T.get("word")
    if word: J.append(dict(fn="letter", args=[word, T.get("color", "#ea2f35"), min(1900, 260 + 190 * len(word)), 520, 190, .1, 2], ids=["word"], dir=d))
    for i, (c, col) in enumerate(zip(T.get("big", ""), ['#ea2f35', '#ffb321', '#2f9fe0', '#4fb13a'])): J.append(dict(fn="letter", args=[c, col, 520, 520, 200, (-.18, 0, .18, .2)[i]], ids=[f"b{i}"], dir=d))
    for L in T["props"]: J.append(dict(fn="prop", L=L, args=[pbox(L)[0], 860, 140, 60], poses=[dict(p=1.5 if L not in "TZ" else 1.6, t=T.get("t", 3.1), w={"crunchy": 9, "over": 9, "jumps": 9})], ids=["p" + L], dir=d))
    json.dump(J, open(d + "/j.json", "w")); subprocess.run(["node", HERE + "/r3d/studio.mjs", d + "/j.json", "main.min.js"], check=True, capture_output=True); f = Film.__new__(Film); f.F = FMT["wide"]; f.fm = "wide"; f.A = HERE + "/cache"; f.c = {}; f.tall = False; f.shadow = Film.__dict__ and cairo_sprite(400, 80, lambda c: [(c.save(), c.translate(200, 40), c.scale(196 * (1 - i / 14), 38 * (1 - i / 14)), c.arc(0, 0, 1, 0, 2 * pi), c.set_source_rgba(.03, .09, .1, .05), c.fill(), c.restore()) for i in range(13)])
    fr = np.zeros((1080, 1920, 3), np.uint8); f.bg(fr, T["bg"], 8., 0, 1.1, 960, 700, "back"); b = cv2.GaussianBlur(fr, (0, 0), 5); fr[:] = cv2.addWeighted(b, 1.06, b, 0, 6); g = lambda n: trim(load(f"{d}/{n}.png"))[0]
    put(fr, f.shadow, 440, 1010, 1.5); put(fr, g("robin"), 470, 1040, 1.16, 0, .5, 1.); n = len(T.get("big", ""))
    for i in range(n): put(fr, g(f"b{i}"), 960 + 330 * i, 300 + (0, -26, 0, 12)[i], 1.12, (-.09, .02, .1, .1)[i])
    if word: a = g("word"); put(fr, a, 1290, 300, min(1.35, 1130 / a.shape[1], 460 / a.shape[0]), -.03)
    for i, L in enumerate(T["props"]): x = 930 + 340 * i; a = g("p" + L); put(fr, f.shadow, x, 925, .9); put(fr, a, x, 935, min(T.get("ps", .72), 262 / a.shape[0]), 0, .5, 1.)
    w = cairo_sprite(1100, 170, lambda c: [rr(c, 14, 14 + j, 1070, 128, 64, '#0b2b28', .03) for j in range(12)] + [rr(c, 14, 8, 1070, 128, 64, '#ffffff'), rr(c, 22, 16, 1054, 112, 56, '#ea2f35'), text(c, T["sub"], 549, 108, 96, '#ffffff')]); put(fr, w, 1290, 585, 1.)
    cv2.imwrite(out, cv2.resize(fr, (1280, 720), interpolation=cv2.INTER_AREA), [1, 93]); print(out, os.path.getsize(out) // 1024, "KB")
def check(wd, v, fm, t0=0., t1=None):
    F = FMT[fm]; T = json.load(open(wd + "/timeline.json")); t1 = t1 or T["dur"]; R = []; ok = lambda n, c, d="": R.append((bool(c), n, d)); P = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", v], capture_output=True, text=True).stdout); vs = [s for s in P["streams"] if s["codec_type"] == "video"][0]; au = [s for s in P["streams"] if s["codec_type"] == "audio"]; D = float(P["format"]["duration"])
    ok("frame size", (vs["width"], vs["height"]) == (F["W"], F["H"]), f'{vs["width"]}x{vs["height"]} {vs["r_frame_rate"]}'); ok("complete length", abs(D - (t1 - t0)) < .3, f"{D:.1f}s"); ok("sound present", au and abs(float(au[0]["duration"]) - D) < .4)
    e = subprocess.run(["ffmpeg", "-hide_banner", "-i", v, "-vf", "scale=480:-2,blackdetect=d=0.2:pix_th=0.06,freezedetect=n=0.0006:d=0.8", "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr; I = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", e)[-1]); pk = float(re.findall(r"Peak:\s+(-?[\d.]+) dBFS", e)[-1]); ok("loudness", -15.5 < I < -12.5 and pk < -.5, f"{I} LUFS, peak {pk}"); ok("no black frames", "black_start" not in e); ok("no frozen picture", "freeze_start" not in e, str(re.findall(r"freeze_start: ([\d.]+)", e)[:4]))
    c = cv2.VideoCapture(v); bad = 0
    for k in range(12): c.set(cv2.CAP_PROP_POS_MSEC, 1000 * D * (k + .5) / 12); g, im = c.read(); bad += not g or min(im[:4].max(), im[-4:].max(), im[:, :4].max(), im[:, -4:].max()) < 24
    ok("picture fills the frame (no bars)", bad == 0); s = Show(wd); late = [round(min(q["b"], s.L[q["i"]]["end"] + HOLD) - s.L[q["i"]]["end"], 2) for q in s.shots if "i" in q]; ok("lyrics leave when their line ends", max(late) <= .55, f"longest hold {max(late)}s"); hold = [round(q["b"] - s.L[q["i"]]["end"], 2) for q in s.shots if "i" in q]; ok("pictures leave before the next line", max(hold) <= 1.4, f"longest {max(hold)}s"); lead = [round(q["a"] - s.L[q["i"]]["start"], 2) for q in s.shots if "i" in q]; ok("picture arrives with its line", all(-.5 <= x <= .15 for x in lead), f"{min(lead)}..{max(lead)}s")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", v, "-vn", wd + "/chk.wav"], check=True); json.dump({"song": {"sections": [{"tag": "x", "lines": [{"sing": " ".join(w for w, _, _ in l["words"])} for l in T["lines"] if l["start"] >= t0 - .2 and l["end"] <= t1 + .2]}]}}, open(wd + "/chk.json", "w")); h = subprocess.run([sys.executable, HERE + "/hear.py", wd + "/chk.json", wd + "/chk.wav", "small.en"], capture_output=True, text=True).stdout; sc = float(h.split("SCORE")[1].split()[0]); ok("words understood by an independent listener", sc >= .85, f"{sc:.0%}")
    for g, n, d in R: print("PASS" if g else "FAIL", n, d)
    return all(g for g, _, _ in R)
if __name__ == "__main__":
    c = sys.argv[1]
    if c == "thumb": thumb(json.load(open(sys.argv[2])), sys.argv[3], sys.argv[4])
    if c == "check": sys.exit(0 if check(sys.argv[2], sys.argv[3], sys.argv[4], *map(float, sys.argv[5:7])) else 1)
