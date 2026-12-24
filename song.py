"""Chirpleaf song maker (free, MIT-licensed ACE-Step 1.5). Sings each part, transcribes it, and re-sings with a new seed
until the words come through. usage: song.py episode.json outdir [target=.93] [tries=6]"""
import sys, json, os, time, gc, subprocess
import torch, soundfile as sf
from diffusers import AceStepPipeline
HERE = os.path.dirname(os.path.abspath(__file__)); epf, out = sys.argv[1:3]
target = float(sys.argv[3]) if len(sys.argv) > 3 else .93; tries = int(sys.argv[4]) if len(sys.argv) > 4 else 6
ep = json.load(open(epf)); s = ep["song"]; os.makedirs(out, exist_ok=True); torch.set_num_threads(2)
def decode(vae, lat):
    T, hop, C, O, parts = lat.shape[-1], 1920, 250, 16, []
    for a in range(0, T, C):
        l, r = max(0, a - O), min(T, a + C + O); w = vae.decode(lat[..., l:r].to(torch.bfloat16)).sample[0].float()
        parts.append(w[:, (a - l) * hop:(a - l + min(C, T - a)) * hop])
    w = torch.cat(parts, 1); return w / w.abs().max().clamp(min=1e-6) * .89
def sing(part, seed, ref, path):
    pipe = AceStepPipeline.from_pretrained(HERE + "/models/ace", torch_dtype=torch.bfloat16); t = time.time()
    ly = "\n".join(l for q in part["sections"] for l in [f"[{q['tag']}]"] + [x["sing"] for x in q.get("lines", [])] + [""])
    kw = dict(reference_audio=ref) if ref is not None else {}
    with torch.inference_mode():
        lat = pipe(prompt=s["style"], lyrics=ly, audio_duration=float(part["seconds"]), vocal_language="en", num_inference_steps=8, guidance_scale=1.0, shift=3.0,
                   bpm=s["bpm"], keyscale=s["key"], timesignature="4", generator=torch.Generator().manual_seed(seed), output_type="latent", **kw).audios
        if lat.shape[1] != 64: lat = lat.transpose(1, 2)
        w = decode(pipe.vae, lat.float())
    sf.write(path, w.T.numpy(), 48000); del pipe; gc.collect(); return time.time() - t
only = [int(x) for x in os.environ.get("PARTS", "").split(",") if x]; refw = os.environ.get("REF"); best = []; ref = None
if refw: a, _ = sf.read(refw); ref = torch.from_numpy(a).float().T[:, 48000 * 8:48000 * 38]
for i, part in enumerate(s["parts"]):
    if only and i not in only: continue
    pj = f"{out}/part{i}.json"; json.dump({"song": {"sections": part["sections"]}}, open(pj, "w")); top = (0, None)
    for k in range(int(os.environ.get("SKIP", 0)), tries):
        seed = s.get("seed", 100) + i * 50 + k; wav = f"{out}/p{i}_{seed}.wav"; done = os.path.exists(wav + ".txt") and "SCORE" in open(wav + ".txt").read(); dt = 0 if done else sing(part, seed, ref, wav)
        txt = open(wav + ".txt").read() if done else subprocess.run([sys.executable, HERE + "/hear.py", pj, wav, "small.en"], capture_output=True, text=True).stdout; open(wav + ".txt", "w").write(txt)
        sc = float(txt.split("SCORE")[1].split()[0]); print(f"part {i} seed {seed}: score {sc} ({dt:.0f}s)", [l.strip()[11:] for l in txt.splitlines() if "weak line" in l], flush=True)
        if sc > top[0]: top = (sc, wav)
        if sc >= target: break
    best.append({"wav": top[1], "score": top[0]})
    if ref is None: a, _ = sf.read(top[1]); ref = torch.from_numpy(a).float().T[:, 48000 * 8:48000 * 38]
    json.dump(best, open(f"{out}/best.json", "w"), indent=1)
print("DONE", best)
