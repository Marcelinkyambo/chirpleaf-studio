"""The upload shelf: finished videos wait here and leave oldest first, never more than 5 uploads in any 24 hours (Zapier free/trial limit).
  shelf.py add <episode id>          put a finished set on the shelf (only videos that passed)
  shelf.py next                      what may be uploaded right now, with all fields; says when the next slot opens
  shelf.py done <file> <videoId> [public|<publish time>]
  shelf.py list"""
import json, os, sys, time, datetime as D
H = os.path.dirname(os.path.abspath(__file__)); F = H + "/shelf.json"; LIM = 5; DAY = 86400 + 240
S = json.load(open(F)) if os.path.exists(F) else {"videos": [], "uploads": []}
kg = lambda t: D.datetime.fromtimestamp(t, D.timezone(D.timedelta(hours=2))).strftime("%a %d %b %H:%M"); now = time.time(); cmd = sys.argv[1] if len(sys.argv) > 1 else "list"
def slots(): r = sorted(t for t in S["uploads"] if now - t < DAY); return LIM - len(r), r
if cmd == "add":
    i = sys.argv[2]; M = json.load(open(f"{H}/out/{i}/upload.json")); have = {v["path"] for v in S["videos"]}
    for m in M:
        p = f"out/{i}/up/{m['file']}"; assert os.path.exists(f"{H}/{p}"), p + " is missing (run fit.sh / copy into up/)"
        if m["passed"] and p not in have: S["videos"].append(dict(path=p, set=i, format=m["format"], title=m["title"], description=m["description"], tags=m["tags"], thumbnail=f"out/{i}/up/{m['thumbnail']}" if m["thumbnail"] else None, state="waiting"))
elif cmd == "done":
    v = next(v for v in S["videos"] if v["path"].endswith("/" + sys.argv[2])); v.update(state="uploaded", id=sys.argv[3], when=sys.argv[4] if len(sys.argv) > 4 else "public"); S["uploads"].append(now)
elif cmd == "next":
    n, r = slots(); w = [v for v in S["videos"] if v["state"] == "waiting"]; print(f"{n} upload slots free now, {len(w)} videos waiting." + (f" Slots open at: {', '.join(kg(t + DAY) for t in r)}" if r else ""))
    for v in w[:max(n, 0)]: print(json.dumps({k: v[k] for k in ("path", "format", "title", "description", "tags", "thumbnail")}))
else:
    print(slots()[0], "slots free"); [print(v["state"], v["path"], v.get("id", ""), v.get("when", "")) for v in S["videos"]]
json.dump(S, open(F, "w"), indent=1, ensure_ascii=False)
