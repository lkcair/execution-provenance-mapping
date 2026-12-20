"""Hybrid search strategy of Mourao et al. (ESEM 2017) applied to the map (10/12/2026): the search string runs on Scopus,
the database of the strategy, and on arXiv for the preprints; the studies selected from their records are the seed set; backward snowballing (BS) and forward snowballing (FS)
each run in iterations from the seed set (BS reads the reference lists of the studies of the iteration before, FS the
works that cite them), and a study enters when it passes the selection. Citation links are directed (citing, cited):
the snowballing records of the map (snow_candidates.tsv), the OpenAlex reference lists, the reference lists in the
full texts, and final/links_manual.tsv. Pool of studies that pass the selection: the 500 of final/selection.tsv, the studies selected from the CAPES full
texts (final/capes_selection.tsv), and the new inclusions of final/ft_new.tsv. Writes final/hybrid.tsv (id, origin) and final/hybrid.json.
Run: .venv/bin/python -I tools/hybrid_selection.py
"""
import csv, json, re, sys, unicodedata
from pathlib import Path
csv.field_size_limit(10**9)
R = Path("."); S = R / "research/search"; F = S / "final"
sys.path.insert(0, str(R / "tools")); import genresults
cand = genresults.load_candidates()
norm = lambda t: re.sub(r"[^a-z0-9]+", " ", unicodedata.normalize("NFKD", t or "").encode("ascii", "ignore").decode().lower()).strip()
q = lambda r: sum(float(r[f"qa{i}"] or 0) for i in range(1, 6))
sel = list(csv.DictReader(open(F / "selection.tsv"), delimiter="\t"))
# studies selected from the CAPES full texts of the records that EC6 had excluded (15/12/2026), research/search/final/capes_selection.tsv
_ids = {r["id"] for r in sel}
_capes = {r["id"] for r in csv.DictReader(open(F / "capes_selection.tsv"), delimiter="\t")}
PILOT = [r for r in sel if r["id"] not in _capes]   # the 500 studies of the earlier selection (pilot phase)
sel = PILOT + [r for r in csv.DictReader(open(F / "capes_selection.tsv"), delimiter="\t")]
new = [r["key"] for r in csv.DictReader(open(F / "ft_new.tsv"), delimiter="\t") if r["ft_decision"] == "include" and q(r) >= 3]
# studies that a later full-text decision or final-stage exclusion took out (final/ft_all.tsv of genresults; for
# example the adjudicated blind reading of 16/12/2026) leave the pool; "refined FS" is this script's own outcome
_out = set()
if (F / "ft_all.tsv").exists():
    for r in csv.DictReader(open(F / "ft_all.tsv"), delimiter="\t", quoting=csv.QUOTE_NONE):
        d, rc = r["ft_decision"].strip().lower(), (r.get("refine_criterion") or "").strip()
        if d == "ex" or (d == "refined" and rc != "FS"):
            _out.add(r["id"])
sel = [r for r in sel if r["id"] not in _out]
POOL = {r["id"] for r in sel} | set(new)
kind = {r["id"]: r["system_type"] for r in sel}
kind.update({r["key"]: r["system_type"] for r in csv.DictReader(open(F / "ft_new.tsv"), delimiter="\t") if r["key"] in POOL})
rec = list(csv.DictReader(open(F / "records_final.tsv"), delimiter="\t", quoting=csv.QUOTE_NONE, escapechar="\\"))   # records of the final string (tools/final_corpus_v3.py)
_al = dict(l.rstrip("\n").split("\t") for l in list(open(S / "snow_alias.tsv"))[1:] if l.strip())   # S id -> N id
SEED = set()
for r in rec:
    for k in (r["map_id"], r["key"], _al.get(r["map_id"], "")):   # the string runs on Scopus and on arXiv (author, 10/12/2026: "keep arxiv")
        if k in POOL: SEED.add(k)
by = {}
for i in POOL:
    c = cand.get(i) or {}
    if (c.get("doi") or "").strip(): by["d:" + c["doi"].strip().lower().removeprefix("https://doi.org/")] = i
    a = re.sub(r"v\d+$", "", (c.get("arxiv") or "").strip().removeprefix("arXiv:"))
    if a: by["a:" + a] = i
    t = norm(c.get("title"))
    if len(t) > 25: by["t:" + t] = i
alias = {}
for line in list(open(S / "snow_alias.tsv"))[1:]:
    if line.strip():
        a, b = line.rstrip("\n").split("\t"); alias[a] = b; alias[b] = a
E_ = set(); src = {}
def edge(a, b, s):
    if a != b and a in POOL and b in POOL: E_.add((a, b)); src.setdefault((a, b), s)
for r in csv.DictReader(open(S / "snow_candidates.tsv"), delimiter="\t", quoting=csv.QUOTE_NONE):
    s = r["source_id"]; s = s if s in POOL else alias.get(s)
    hit = next((by[k] for k in ("d:" + (r.get("doi") or "").strip().lower(), "a:" + re.sub(r"v\d+$", "", (r.get("arxiv") or "").strip()), "t:" + norm(r.get("title"))) if len(k) > 4 and k in by), None)
    if hit and s in POOL:
        if r["direction"].startswith("back"): edge(s, hit, "index")
        else: edge(hit, s, "index")
oa = {}; nrefs = {}; ncit = {}
for i in POOL:
    p = S / "enrich/openalex" / (i + ".json")
    if p.exists():
        j = json.load(open(p)); oa[j["openalex"]] = i; nrefs[i] = len(j.get("referenced_works") or []); ncit[i] = j.get("cited_by_count") or 0
for i in POOL:
    p = S / "enrich/openalex" / (i + ".json")
    if p.exists():
        for w in json.load(open(p)).get("referenced_works") or []:
            if w in oa: edge(i, oa[w], "openalex")
titles = {i: norm((cand.get(i) or {}).get("title")) for i in POOL}
titles = {i: t for i, t in titles.items() if len(t) > 30}
for i in POOL:
    p = S / "txt" / (i + ".txt")
    if not p.exists(): continue
    t = open(p, errors="replace").read()
    m = list(re.finditer(r"\n\s*(references|bibliography|refer[eê]ncias)\s*\n", t, re.I))
    refs = t[m[-1].start():] if m else t[len(t) // 2:]
    n = len(re.findall(r"\n\s*\[\d+\]", refs)) or len(re.findall(r"\(\s*(?:19|20)\d\d[a-z]?\s*\)|\b(?:19|20)\d\d[a-z]?\.", refs))
    nrefs[i] = max(nrefs.get(i, 0), n)
    refs = norm(refs)
    for j, tj in titles.items():
        if j != i and tj in refs: edge(i, j, "full text")
for r in csv.DictReader(open(F / "links_manual.tsv"), delimiter="\t"): edge(r["citing"], r["cited"], "manual")
cites = {}; citedby = {}
for a, b in E_: cites.setdefault(a, set()).add(b); citedby.setdefault(b, set()).add(a)
def run(seed, graph):
    got, front, its = set(seed), set(seed), []
    while front:
        nxt = set().union(*[graph.get(i, set()) for i in front]) - got
        its.append({"from": len(front), "analysed": sum((nrefs if graph is cites else ncit).get(i, 0) for i in front), "added": len(nxt), "ids": sorted(nxt)})
        got |= nxt; front = nxt
    return got - set(seed), its
B, bits = run(SEED, cites); Fw, fits = run(SEED, citedby)       # the restricted variant evaluated in the article
# the strategy with snowballing by the guidelines of Wohlin (2014), which the article recommends: every iteration
# applies BS and FS to the studies that the iteration before added, until an iteration adds none
got, front, its, origin, how = set(SEED), set(SEED), [], {i: "search" for i in SEED}, {}
while front:
    bs = set().union(*[cites.get(i, set()) for i in front]) - got
    fs = set().union(*[citedby.get(i, set()) for i in front]) - got
    its.append({"from": len(front), "references": sum(nrefs.get(i, 0) for i in front), "citing": sum(ncit.get(i, 0) for i in front),
                "bs": len(bs), "fs": len(fs), "both": len(bs & fs), "added": len(bs | fs)})
    for i in bs | fs:
        origin[i] = f"snowball round {len(its)}"; how[i] = "BS and FS" if i in bs and i in fs else ("BS" if i in bs else "FS")
    got |= bs | fs; front = bs | fs
if its and its[-1]["added"] == 0: last = its.pop()
else: last = None
bench = {r["id"]: r["role"] for r in csv.DictReader(open(S / "benchmark.tsv"), delimiter="\t")}
final = got
isag = lambda i: "agent" in (kind.get(i) or "agent")
out = {"pool": len(POOL), "seed": len(SEED), "iterations": its, "closing_iteration": last, "snowballing": len(final) - len(SEED),
       "by_bs": sum(1 for v in how.values() if v == "BS"), "by_fs": sum(1 for v in how.values() if v == "FS"), "by_both": sum(1 for v in how.values() if v == "BS and FS"),
       "selected": len(final), "not_reached": len(POOL - final), "agent": sum(1 for i in final if isag(i)), "wfml": sum(1 for i in final if not isag(i)),
       "seed_agent": sum(1 for i in SEED if isag(i)), "seed_wfml": sum(1 for i in SEED if not isag(i)),
       "bench": len(bench), "bench_seed": sum(1 for i in bench if i in SEED), "bench_final": sum(1 for i in bench if i in final), "bench_lost": sorted(i for i in bench if i not in final),
       "control_seed": sorted(i for i, r in bench.items() if r == "control" and i in SEED),
       "restricted_variant": {"bs_added": len(B), "fs_added": len(Fw), "both": len(B & Fw), "selected": len(SEED | B | Fw), "bs_iterations": [it["added"] for it in bits], "fs_iterations": [it["added"] for it in fits],
                              "bench_final": sum(1 for i in bench if i in SEED | B | Fw)},
       "edges": len(E_), "new_reached": sorted(i for i in new if i in final), "new_not_reached": sorted(i for i in new if i not in final)}
with open(F / "hybrid.tsv", "w", newline="") as f:
    w = csv.writer(f, delimiter="\t"); w.writerow(["id", "origin", "direction", "system_type", "benchmark"])
    for i in sorted(POOL): w.writerow([i, origin.get(i, "not reached"), how.get(i, ""), kind.get(i, ""), bench.get(i, "")])
# the selection that tools/genresults.py applies to the 500 studies of the earlier selection
with open(F / "selection.tsv", "w", newline="") as f:
    w = csv.writer(f, delimiter="\t"); w.writerow(["id", "origin", "system_type", "benchmark"])
    for r in PILOT: w.writerow([r["id"], origin.get(r["id"], "not reached"), r["system_type"], r["benchmark"]])
# the citation links between the studies of the pool (citing, cited, source of the link), for the replication package
with open(F / "links.tsv", "w", newline="") as f:
    w = csv.writer(f, delimiter="\t"); w.writerow(["citing", "cited", "source"])
    for a, b in sorted(E_): w.writerow([a, b, src[(a, b)]])
json.dump(out, open(F / "hybrid.json", "w"), indent=1); print(json.dumps(out, indent=1))
