"""Transcribe a take with word times and score it against the written lyrics. usage: hear.py episode.json take.wav [model]"""
import sys, json, re, difflib, time, subprocess, numpy as np
from faster_whisper import WhisperModel
ep=json.load(open(sys.argv[1])); wav=sys.argv[2]; mod=sys.argv[3] if len(sys.argv)>3 else "small.en"
norm=lambda s: re.sub(r"[^a-z' ]"," ",s.lower()).replace("'","").split()
lines=[x["sing"] for s in ep["song"]["sections"] for x in s.get("lines",[])]
want=[(w,i) for i,l in enumerate(lines) for w in norm(l)]
t=time.time(); m=WhisperModel(mod,device="cpu",compute_type="int8",cpu_threads=2)
pcm=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',wav,'-ac','1','-ar','16000','-f','f32le','-'],capture_output=True,check=True).stdout,np.float32)
segs,_=m.transcribe(pcm,language="en",word_timestamps=True,beam_size=5,condition_on_previous_text=False,vad_filter=False)
heard=[]
for s in segs:
    print(f"{s.start:6.1f} {s.end:6.1f} {s.text}")
    for w in s.words:
        for k in norm(w.word): heard.append((k,round(w.start,2),round(w.end,2)))
sm=difflib.SequenceMatcher(None,[w for w,_ in want],[h[0] for h in heard],autojunk=False)
hit=sum(b.size for b in sm.get_matching_blocks())
bad={}
got=set(i for b in sm.get_matching_blocks() for i in range(b.a,b.a+b.size))
for k,(w,i) in enumerate(want): bad.setdefault(i,[0,0]); bad[i][1]+=1; bad[i][0]+= k in got
print(f"\nSCORE {hit/len(want):.3f} words matched {hit}/{len(want)}, {time.time()-t:.0f}s")
for i,(a,b) in bad.items():
    if a/b<.6: print("  weak line:",lines[i],f"{a}/{b}")
json.dump(heard,open(wav.replace(".wav",".words.json"),"w"))
