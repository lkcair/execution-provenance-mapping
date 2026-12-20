"""Backward and forward snowballing per iteration, for the studies that full-text screening included (first_in) and
for the final selection. Writes snow_directions.tsv (one row per snowballing record that reached full text) and prints
the summary used by tools/genmap.py (macros SnowB*, SnowF*, SnowIter*).
Run from research/search: python3 -I scripts/snow_directions.py"""
import csv, re, sys
from collections import Counter, defaultdict
csv.field_size_limit(10**9)

def norm(t): return re.sub(r"[^a-z0-9]", "", (t or "").lower())[:120]
def rd(p): return list(csv.DictReader(open(p), delimiter="\t", quoting=csv.QUOTE_NONE))

edges = defaultdict(set)   # s2id -> {(source_id, direction)}
by_doi, by_ax, by_title = {}, {}, {}
for r in rd("snow_candidates.tsv"):
    k = r["s2id"] or ("doi:" + r["doi"].lower() if r["doi"] else "t:" + norm(r["title"]))
    edges[k].add((r["source_id"], r["direction"]))
    if r["doi"]: by_doi.setdefault(r["doi"].lower(), k)
    if r["arxiv"]: by_ax.setdefault(r["arxiv"], k)
    if r["title"]: by_title.setdefault(norm(r["title"]), k)
key = {r["id"]: r["key"] for r in rd("snow_ta_ids.tsv")}
for r in rd("snow_pending.tsv"):
    k = by_doi.get((r["doi"] or "").lower()) or by_ax.get(r["arxiv"] or "") or by_title.get(norm(r["title"]))
    if k: key.setdefault(r["id"], k)
alias = {r["s_id"]: r["n_id"] for r in rd("snow_alias.tsv")}
for s, n in alias.items():
    if s in key and n not in key: key[n] = key[s]

final = {r["id"] for r in rd("included.tsv")}
refined = {r["id"] for r in rd("refined_out.tsv")}
first = final | refined
snow_ids = {i for i in first if i[:1] in "SN"}
# iteration: database/recall studies are iteration 0; a snowballing record is one more than its earliest seed
it = {i: 0 for i in first if i[:1] not in "SN"}
changed = True
while changed:
    changed = False
    for i in snow_ids:
        srcs = [it[s] for s, _ in edges.get(key.get(i, ""), ()) if s in it]
        if srcs and it.get(i, 99) > min(srcs) + 1:
            it[i] = min(srcs) + 1; changed = True

def dirs(i):
    d = {dd for s, dd in edges.get(key.get(i, ""), ()) if s in first or s in alias.values() or True}
    return "both" if d == {"backward", "forward"} else (d.pop() if d else "unknown")

rows = []
for i in sorted(snow_ids):
    rows.append({"id": i, "direction": dirs(i), "iteration": it.get(i, ""), "final": "yes" if i in final else "no"})
with open("snow_directions.tsv", "w") as f:
    w = csv.DictWriter(f, fieldnames=["id", "direction", "iteration", "final"], delimiter="\t"); w.writeheader(); w.writerows(rows)
cand = Counter()
for k, e in edges.items():
    d = {dd for _, dd in e}
    cand["both" if len(d) == 2 else d.pop()] += 1
print("candidates (distinct records):", dict(cand), "edges:", sum(len(e) for e in edges.values()))
seeds = list(dict.fromkeys(l.split("\t")[0] for l in open("snow_done.txt") if l.strip()))   # distinct studies (a study can have a line per index)
print("seeds snowballed:", len(seeds), "seeds in final:", len(set(seeds) & final))
for scope, ids in (("first_in", snow_ids), ("final", {i for i in snow_ids if i in final})):
    print(scope, len(ids), Counter(dirs(i) for i in ids), Counter(it.get(i, "?") for i in ids))

# macros and table for the paper (gen-snow.tex at the project root)
fin = {i for i in snow_ids if i in final}
fd, ff = Counter(dirs(i) for i in snow_ids), Counter(dirs(i) for i in fin)
ft, fi = Counter(it.get(i) for i in snow_ids), Counter(it.get(i) for i in fin)
M = {"SnowSeeds": len(seeds), "SnowCandB": cand["backward"], "SnowCandF": cand["forward"],
     "SnowFirstB": fd["backward"], "SnowFirstF": fd["forward"], "SnowFinalB": ff["backward"], "SnowFinalF": ff["forward"],
     "SnowFirstN": len(snow_ids), "SnowFinalN": len(fin), "SnowIters": max(k for k in ft if k is not None) + 1}
words = {1: "One", 2: "Two", 3: "Three", 4: "Four"}
for k in range(1, max(k for k in ft if k is not None) + 1):
    M["SnowFirstIter" + words[k]], M["SnowFinalIter" + words[k]] = ft[k], fi[k]
with open("../../gen/gen-snow.tex", "w") as f:
    for k, v in M.items():
        f.write("\\newcommand{\\%s}{%s}\n" % (k, f"{v:,}"))
    f.write("\\newcommand{\\SnowTable}{\\begin{tabular}{@{}lrrr@{}}\\toprule\n"
            "Snowballing & Records found & Included at full text & Selected \\\\\\midrule\n")
    f.write(f"Backward (reference lists) & {cand['backward']:,} & {fd['backward']} & {ff['backward']} \\\\\n")
    f.write(f"Forward (citation lists) & {cand['forward']:,} & {fd['forward']} & {ff['forward']} \\\\\\midrule\n")
    for k in range(1, max(k for k in ft if k is not None) + 1):
        f.write(f"Iteration {k} & & {ft[k]} & {fi[k]} \\\\\n")
    f.write(f"Iteration {max(k for k in ft if k is not None) + 1} & & 0 & 0 \\\\\\midrule\n")
    f.write(f"Total & {cand['backward'] + cand['forward']:,} & {len(snow_ids)} & {len(fin)} \\\\\\bottomrule\\end{{tabular}}}}\n")
