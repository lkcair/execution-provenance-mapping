"""Records of the final search string on Scopus and arXiv (18/12/2026): research/search/final/records_final.tsv.
Scopus applies the string itself, so every Scopus record of research/search/final/records.tsv stays. For arXiv, whose
search interface matches terms loosely, the records are exactly the returned preprints whose title or abstract matches
the final string (research/search/final/string.json) as Scopus applies it: whole words and phrases, a plural s, any
ending for a term with *, and agent* within five words of a language-model term. The matcher runs over every preprint
that the arXiv harvests returned (research/search/scopus/arxiv_w6_raw.jsonl, arxiv_w7_raw_A1..A4.jsonl) and writes
the matching identifiers to research/search/final/arxiv_final_string.txt. An arXiv-only record of records.tsv that the
string does not match leaves the record set (records.tsv keeps it); a matching preprint that records.tsv lacks enters
with the key of research/search/ta3/batch_1.tsv (H0001 onward), where its title and abstract were read. A record that
the trial searches had screened keeps that status, as tools/final_corpus.py assigns it.
Run: .venv/bin/python -I tools/final_corpus_v3.py
"""
import csv, json, re
from collections import Counter
csv.field_size_limit(10**9)
src = open('tools/final_corpus.py').read()
head = src[src.index("import sys, re, csv, json"):src.index("ra, rb = rx(INTERVENTION), rx(POPULATION)")]
head = head.replace('json.dump({"intervention": INTERVENTION, "population": POPULATION}, open(F / "string.json", "w"), indent=1)', "")
exec(head)   # S, F, D, norm, allby, status
st = json.load(open(F / "string.json"))
def rxs(ts):
    parts = [re.escape(t.rstrip("*").lower()).replace(r"\ ", r"[\s-]+") + (r"\w*" if t.endswith("*") else r"s?") for t in ts]
    return re.compile(r"(?<![a-z0-9])(?:" + "|".join(parts) + r")(?![a-z0-9])")
RI, RP = rxs(st["intervention"]), rxs(st["population"])
LMT = rxs(["llm*", "large language model*", "language model*", "generative ai", "gpt*", "foundation model*"])
def prox(t):   # agent* W/5 (LLM* OR "large language model*" OR "language model*" OR "generative AI" OR GPT* OR "foundation model*")
    starts = [m.start() for m in re.finditer(r"[a-z0-9]+", t)]
    pos = lambda c: sum(1 for s in starts if s < c)
    ag = [pos(m.start()) for m in re.finditer(r"(?<![a-z0-9])agent\w*", t)]
    lm = [pos(m.start()) for m in LMT.finditer(t)] if ag else []
    return any(abs(a - b) <= 5 for a in ag for b in lm)
raw = {}
for f in ["arxiv_w6_raw.jsonl"] + [f"arxiv_w7_raw_A{i}.jsonl" for i in range(1, 5)]:
    for line in open(D / f):
        if line.strip():
            j = json.loads(line); raw.setdefault(j["arxiv"], j)
T = lambda j: (j["title"] + " . " + (j.get("abstract") or "")).lower()
fin = sorted(a for a, j in raw.items() if 2020 <= int(j["published"][:4]) <= 2026 and RI.search(T(j)) and (RP.search(T(j)) or prox(T(j))))
open(F / "arxiv_final_string.txt", "w").write("\n".join(fin) + "\n")
fin_ids, fin_t = set(fin), {norm(raw[a]["title"]) for a in fin}
rec = list(csv.DictReader(open(F / "records.tsv"), delimiter="\t", quoting=csv.QUOTE_NONE, escapechar="\\"))
cols = list(rec[0].keys())
match = lambda r: (r["arxiv"] and re.sub(r"v\d+$", "", r["arxiv"]) in fin_ids) or norm(r["title"]) in fin_t
out, dropped = [], []
for r in rec:
    srcs = set(r["source"].split("|"))
    if "arxiv" in srcs and not match(r):
        if srcs == {"arxiv"}:
            dropped.append(r["key"]); continue
        r = dict(r, source="scopus")
    out.append(r)
have_a = {re.sub(r"v\d+$", "", r["arxiv"]) for r in out if r["arxiv"]}; have_t = {norm(r["title"]) for r in out}
H = list(csv.DictReader(open(S / "ta3" / "batch_1.tsv"), delimiter="\t", quoting=csv.QUOTE_NONE))
hk = {h["arxiv"]: h["key"] for h in H}
added = []
for a in fin:
    j = raw[a]
    if a in have_a or norm(j["title"]) in have_t:
        continue
    ks = ["a:" + a, "t:" + norm(j["title"])]
    mid = next((allby[k] for k in ks if k in allby), "")
    out.append({**{c: "" for c in cols}, "key": hk[a], "source": "arxiv", "status": status(mid) if mid else "new", "map_id": mid,
                "doi": "10.48550/arxiv." + a, "arxiv": a, "year": j["published"][:4], "type": "Preprint", "title": " ".join(j["title"].split()),
                "venue": "arXiv", "abstract": " ".join((j.get("abstract") or "").split())})
    added.append(hk[a])
with open(F / "records_final.tsv", "w", newline="") as f:
    w = csv.DictWriter(f, cols, delimiter="\t", quoting=csv.QUOTE_NONE, escapechar="\\"); w.writeheader(); w.writerows(out)
print("arXiv returned", len(raw), "| matching the string", len(fin), "| records", len(rec), "->", len(out),
      "| arXiv-only records not matching", len(dropped), "| matching preprints added", len(added))
print("sources", dict(Counter(r["source"] for r in out)))
