"""Bring the new inclusions of the final search into the map's data (04/12/2026): writes
research/search/final/new_candidates.tsv with the candidate columns (title, authors, venue, DOI, abstract) of every
record decided at full text in final/ft_new.tsv, from the Scopus export and the arXiv harvest, and copies their full
texts to research/search/txt/. tools/genresults.py reads both. Run: python3 -I tools/final_merge.py"""
import csv, json, re, shutil
from pathlib import Path
csv.field_size_limit(10**9)
S = Path("research/search"); F = S / "final"
norm = lambda t: re.sub(r"[^a-z0-9]+", " ", (t or "").lower()).strip()
rec = {r["key"]: r for r in csv.DictReader(open(F / "records.tsv"), delimiter="\t", quoting=csv.QUOTE_NONE, escapechar="\\")}
rec.update({r["key"]: r for r in csv.DictReader(open(F / "records_final.tsv"), delimiter="\t", quoting=csv.QUOTE_NONE, escapechar="\\")})   # H records (tools/final_corpus_v3.py)
ft = list(csv.DictReader(open(F / "ft_new.tsv"), delimiter="\t"))
sc = list(csv.DictReader(open(S / "scopus" / "scopus_6_2026-12-04.csv", encoding="utf-8-sig")))
# the revised string (16/12/2026): the Scopus export of the records that only it returns, and its arXiv harvest
sc += list(csv.DictReader(open(S / "scopus" / "scopus_7_new_2026-12-16.csv", encoding="utf-8-sig")))
scd = {(x.get("DOI") or "").lower(): x for x in sc if x.get("DOI")}; sct = {norm(x["Title"]): x for x in sc}
ax = {}
for src in ("arxiv_w6_raw.jsonl", "arxiv_new_2026-12-16.jsonl", *(f"arxiv_w7_raw_A{i}.jsonl" for i in range(1, 5))):
    for l in open(S / "scopus" / src):
        j = json.loads(l); ax.setdefault(j["arxiv"], j)
snow = {r["key"]: r for r in csv.DictReader(open(F / "snow_new.tsv"), delimiter="\t", quoting=csv.QUOTE_NONE, escapechar="\\")} if (F / "snow_new.tsv").exists() else {}
cols = ["id", "title", "authors", "year", "venue", "venue_type", "doi", "arxiv", "url", "abstract", "sources_found_in", "citation_count", "queries", "oa_pdf", "prior_file"]
out = []
for r in ft:
    k = r["key"]
    if k not in rec:   # a study that snowballing from the new inclusions found (final/snow_new.tsv)
        n = snow[k]
        out.append({"id": k, "title": n["title"], "authors": n["authors"], "year": n["year"], "venue": n["venue"], "venue_type": r.get("venue_type") or "", "doi": n["doi"], "arxiv": n["arxiv"],
                    "url": "https://doi.org/" + n["doi"], "abstract": n["abstract"], "sources_found_in": "snowballing", "citation_count": "", "queries": "final", "oa_pdf": "", "prior_file": ""})
        t = F / "txt" / (k + ".txt")
        if t.exists(): shutil.copy(t, S / "txt" / (k + ".txt"))
        continue
    c = rec[k]
    s = scd.get(c["doi"]) or sct.get(norm(c["title"])); a = ax.get(c["arxiv"])
    authors = "; ".join(x.strip() for x in (s.get("Author full names") or s.get("Authors") or "").split(";")) if s else "; ".join((a or {}).get("authors", []))
    authors = re.sub(r"\s*\(\d+\)", "", authors)
    out.append({"id": k, "title": c["title"], "authors": authors, "year": r.get("year") or c["year"], "venue": r.get("venue") or c["venue"],
                "venue_type": r.get("venue_type") or "", "doi": c["doi"], "arxiv": c["arxiv"], "url": ("https://doi.org/" + c["doi"]) if c["doi"] else ("https://arxiv.org/abs/" + c["arxiv"] if c["arxiv"] else ""),
                "abstract": c["abstract"], "sources_found_in": c["source"], "citation_count": c.get("cited_by", ""), "queries": "final", "oa_pdf": "", "prior_file": ""})
    t = F / "txt" / (k + ".txt")
    if t.exists(): shutil.copy(t, S / "txt" / (k + ".txt"))
with open(F / "new_candidates.tsv", "w", newline="") as f:
    w = csv.DictWriter(f, cols, delimiter="\t", quoting=csv.QUOTE_NONE, escapechar="\\"); w.writeheader(); w.writerows(out)
print(len(out), "candidates written;", sum(1 for o in out if not o["authors"]), "without authors")
