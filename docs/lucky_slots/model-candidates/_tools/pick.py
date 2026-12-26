import glob, io, json, os, sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
api_dir, out_tsv = sys.argv[1], sys.argv[2]
PICKS = [l.strip() for l in io.open(os.path.join(os.path.dirname(out_tsv), "api", "_picks.txt"), encoding="utf-8") if l.strip() and not l.startswith("#")]
clean = lambda s: " ".join(str(s).split())


def thumb(r):
    imgs = sorted(r["thumbnails"]["images"], key=lambda x: x["width"])
    best = None
    for im in imgs:
        if im["width"] <= 1024:
            best = im
    return best or imgs[-1]


seen = {}
for p in sorted(glob.glob(os.path.join(api_dir, "sf_*.json"))):
    try:
        d = json.load(open(p, encoding="utf-8"))
    except Exception:
        continue
    for r in d.get("results", []):
        seen[r["uid"]] = r
rows = []
for i, uid in enumerate(PICKS, 1):
    r = seen.get(uid)
    if not r:
        print("MISSING", uid)
        continue
    best = thumb(r)
    rows.append((
        i, uid, clean(r["name"]), clean(r["user"]["displayName"]), r.get("faceCount"), clean((r.get("license") or {}).get("label", "?")),
        r["viewerUrl"], best["url"], best["width"], best["height"], r.get("likeCount"), clean(r.get("description") or "")[:160],
    ))
with open(out_tsv, "w", encoding="utf-8", newline="\n") as f:
    for row in rows:
        f.write("\t".join(str(x) for x in row) + "\n")
with open(os.path.join(os.path.dirname(out_tsv), "thumbs", "_urls.txt"), "w", encoding="utf-8", newline="\n") as f:
    for row in rows:
        f.write("url=%s\noutput=%02d.jpg\n" % (row[7], row[0]))
print("picked", len(rows))
