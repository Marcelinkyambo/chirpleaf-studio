"""Exact word onsets: aligns the known lyrics to the singing with a speech model (wav2vec2, Apache-2.0). usage: tighten.py part.json take.wav -> take.exact.json"""
import sys, json, re, subprocess, numpy as np, torch
from transformers import Wav2Vec2ForCTC, Wav2Vec2Processor
torch.set_num_threads(2); M = "facebook/wav2vec2-large-960h-lv60-self"
def run(pj, wav, model=None):
    ep = json.load(open(pj)); lines = [l["sing"] for s in ep["song"]["sections"] for l in s.get("lines", [])]; words = [w for l in lines for w in re.sub(r"[^A-Z' ]", " ", l.upper()).split()]
    pcm = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", wav, "-af", "pan=mono|c0=.5*c0+.5*c1,highpass=f=170,lowpass=f=6500", "-ar", "16000", "-f", "f32le", "-"], capture_output=True, check=True).stdout, np.float32).copy()
    P = Wav2Vec2Processor.from_pretrained(M); m = Wav2Vec2ForCTC.from_pretrained(M).eval(); x = (pcm - pcm.mean()) / (pcm.std() + 1e-6)
    with torch.inference_mode():
        E = []; C, O = 16000 * 20, 16000 * 2                              # overlapping windows
        for a in range(0, len(x), C): l, r = max(0, a - O), min(len(x), a + C + O); e = m(torch.from_numpy(x[l:r])[None]).logits[0].log_softmax(-1); E.append(e[(a - l) // 320:(a - l) // 320 + min(C, len(x) - a) // 320])
    E = torch.cat(E).numpy(); V = P.tokenizer.get_vocab(); bl = V["<pad>"]; sep = V["|"]; tok = []; own = []
    for i, w in enumerate(words): tok += [V[c] for c in w] + [sep]; own += [i] * len(w) + [-1]
    N, T = len(tok), len(E); S = np.full(N + 1, -1e9); S[0] = 0; bp = np.zeros((T, N + 1), np.int8); tk = np.array(tok); stay = np.concatenate([[0], np.zeros(N)])
    for t in range(T):                                                   # viterbi over blank / token emission
        em = E[t]; st = S + np.maximum(em[bl], np.concatenate([[-1e9], em[tk]])); ad = np.concatenate([[-1e9], S[:-1] + em[tk]]); bp[t] = ad > st; S = np.maximum(st, ad)
    j = N; first = np.zeros(N, int); last = np.zeros(N, int); seen = set()
    for t in range(T - 1, -1, -1):
        if j == 0: break
        if j - 1 not in seen: last[j - 1] = t; seen.add(j - 1)
        if bp[t, j]: first[j - 1] = t; j -= 1
    out = []
    for i, w in enumerate(words): k = [q for q, o in enumerate(own) if o == i]; out.append([w.lower(), round(first[k[0]] * .02, 3), round(first[k[-1]] * .02 + .10, 3), round(float(np.mean([E[first[q], tok[q]] for q in k])), 2)])
    return out
if __name__ == "__main__": o = run(*sys.argv[1:3]); json.dump(o, open(sys.argv[2].replace(".wav", ".exact.json"), "w")); print(np.mean([q[3] for q in o]))
