"""Full-text decisions of the records that the revised search string (16/12/2026) and the OpenCitations snowballing
brought, into the map's data. Reads the full-text screening and extraction of research/search/ft2/out_ft*.tsv (G and F
keys) and research/search/ft3/out_ft*.tsv (R keys of the OpenCitations records), the coordinator's final-stage decisions
of research/search/pass3/adjudication.tsv (which override the reader's final-stage suggestion), and writes:
  research/search/final/ft_new.tsv   rows of these keys replaced (others kept), with their ft_reason
  research/search/arity/out_a24.tsv  arity of the agent studies among them
A study included at full text whose final stage is not "keep" enters as excluded with that criterion (EC1 to EC12), so
genfinal counts it at the stage that applied it. EC10 stays computed by genresults from the quality score.
Run: python3 -I tools/ft2_merge.py
"""
import csv, glob, re
from pathlib import Path
csv.field_size_limit(10**9)
S = Path("research/search"); F = S / "final"
ftn = list(csv.DictReader(open(F / "ft_new.tsv"), delimiter="\t"))
cols = [c for c in ftn[0].keys() if c] if ftn else []
if "ft_reason" not in cols: cols.append("ft_reason")
rows = []
for d in ("ft2", "ft3"):
    for p in sorted(glob.glob(str(S / d / "out_ft*.tsv")), key=lambda x: int(re.search(r"(\d+)\.tsv$", x).group(1))):
        rows += list(csv.DictReader(open(p), delimiter="\t", quoting=csv.QUOTE_NONE))
adj = {}
for _d in ("pass3", "pass4", "pass6"):   # pass6: the arXiv records of the final string read on 18/12/2026   # pass4: the records of the second title-and-abstract reading and of OpenCitations
    if (S / _d / "adjudication.tsv").exists():
        adj.update({r["id"]: r for r in csv.DictReader(open(S / _d / "adjudication.tsv"), delimiter="\t")})
# a later reading of a record replaces an earlier "no full text" (EC6) reading, as in tools/genresults.py (a full text
# obtained later, for example through the CAPES portal, is read in a later batch)
_last = {}
for r in rows:
    o = _last.get(r["id"])
    if o is None or (o["ft_criterion"].strip().upper() == "EC6" and r["ft_criterion"].strip().upper() != "EC6"):
        _last[r["id"]] = r
rows = list(_last.values())
# an H record (arXiv preprint of the final string, research/search/ta3) that the trial searches had screened keeps the
# trial decision (tools/final_corpus_v3.py gives it that status); only the H records read in this search enter here
_hst = {r["key"]: r["status"] for r in csv.DictReader(open(F / "records_final.tsv"), delimiter="\t", quoting=csv.QUOTE_NONE, escapechar="\\")
        if r["key"].startswith("H")}
rows = [r for r in rows if not r["id"].startswith("H") or _hst.get(r["id"]) in ("new", "not_screened")]
mine = {r["id"] for r in rows}
keep_old = [r for r in ftn if r["key"] not in mine]
out = []
for r in rows:
    o = {c: (r.get(c) or "") for c in cols}
    o["key"] = r["id"]
    if r["ft_decision"].strip().lower() == "ex":
        o["ft_decision"], o["ft_criterion"] = "exclude", r["ft_criterion"].strip().upper()
        why = r.get("ft_reason") or ""
        o["ft_reason"] = ("no full text" if o["ft_criterion"] == "EC6" and not (S / "txt" / (r["id"] + ".txt")).exists() else "final search, full-text screening: " + why).strip()
    else:
        a = adj.get(r["id"])
        fs = (a["decision"] if a else r.get("final_stage") or "keep").strip()
        crit = (a["criterion"] if a else fs).strip().upper()
        if fs.lower() == "keep":
            o["ft_decision"], o["ft_criterion"], o["ft_reason"] = "include", "", "final search, full-text screening and final stage"
        else:
            o["ft_decision"], o["ft_criterion"] = "exclude", crit
            o["ft_reason"] = "final stage: " + ((a or {}).get("reason") or r.get("final_reason") or "")
    out.append(o)
# checks of rare and mid-frequency values against the full texts (research/search/rarecheck_out_*.tsv, the same rule
# as research/search/scripts/apply_checks.py, which covers the earlier studies): a value that the full text does not
# confirm (WRONG or BORDERLINE) is removed, or replaced by its broader class
REPLACE = {("evaluation", "industrial"): "case_study", ("model", "prov_o"): "own_schema",
           ("model", "ontology_other"): "own_schema", ("integration", "joint_query"): "several"}
byk = {o["key"]: o for o in out}
nchk = 0
for p in sorted(S.glob("rarecheck_out_*.tsv")):
    for c in csv.DictReader(open(p), delimiter="\t", quoting=csv.QUOTE_NONE):
        o = byk.get(c["id"])
        if o is None or c["verdict"].strip().upper() in ("CORRECT", "NOTEXT") or c["facet"] not in o:
            continue
        facet, value = c["facet"], c["value"]
        if facet == "explanation_as_provenance":
            o[facet] = "no"
        else:
            vs = [v for v in o[facet].split("|") if v.strip() and v.strip() != value]
            if (facet, value) in REPLACE and REPLACE[(facet, value)] not in vs:
                vs.append(REPLACE[(facet, value)])
            o[facet] = "|".join(vs) or "none"
        nchk += 1
print(nchk, "checked values changed")
with open(F / "ft_new.tsv", "w", newline="") as f:
    w = csv.DictWriter(f, cols, delimiter="\t", extrasaction="ignore", lineterminator="\n"); w.writeheader()
    for r in keep_old: w.writerow({c: r.get(c) or "" for c in cols})
    w.writerows(out)
with open(S / "arity" / "out_a24.tsv", "w") as f:
    f.write("id\tarity\tevidence\n")
    for r in rows:
        a = (adj.get(r["id"]) or {}).get("arity") or r.get("arity") or ""
        if "agent" in (r.get("system_type") or "") and a.strip():
            f.write(f"{r['id']}\t{a.strip()}\tfull-text screening 16/12/2026\n")
from collections import Counter
print(len(keep_old), "earlier rows kept;", len(out), "rows written:", Counter((o["ft_decision"], o["ft_criterion"]) for o in out).most_common())
