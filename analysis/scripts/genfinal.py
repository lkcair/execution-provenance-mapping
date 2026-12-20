"""Macros and tables of the final search (author M19, 04/12/2026): gen/gen-final.tex. Everything is counted from
research/search/final/ (records.tsv, screened_new.tsv, auto_excluded.tsv, screening.json, ft_new.tsv, ft_all.tsv,
selection.tsv, snow_refs.json, string.json), research/search/benchmark.tsv, and enrich/smallquery/final_compare.json.
Run after tools/genresults.py: python3 -I tools/genfinal.py
"""
import csv, json
from collections import Counter
from pathlib import Path

import decimal as _dec
def round(x, n=None):  # half-up rounding, as the paper reports numbers (Python's round rounds 12.5 down to 12)
    v = _dec.Decimal(str(float(x)))
    if n is None:
        return int(v.quantize(_dec.Decimal(1), rounding=_dec.ROUND_HALF_UP))
    return float(v.quantize(_dec.Decimal(1).scaleb(-n), rounding=_dec.ROUND_HALF_UP))
csv.field_size_limit(10**9)
R = Path("."); S = R / "research/search"; F = S / "final"
rec = list(csv.DictReader(open(F / "records_final.tsv"), delimiter="\t", quoting=csv.QUOTE_NONE, escapechar="\\"))   # the records of the final string (tools/final_corpus_v3.py)
# hybrid search strategy (author M21, 10/12/2026; Mourao et al. 2017): tools/hybrid_selection.py gives the seed set and
# the snowballing iterations
rec_all = rec   # Scopus, the database of the strategy, and arXiv for the preprints (author, 10/12/2026: "keep arxiv")
hyb = {r["id"]: r for r in csv.DictReader(open(F / "hybrid.tsv"), delimiter="\t")}; hj = json.load(open(F / "hybrid.json"))
ft = {r["id"]: r for r in csv.DictReader(open(F / "ft_all.tsv"), delimiter="\t", quoting=csv.QUOTE_NONE)}
# a record numbered again by snowballing (S id) keeps the decision of its first number (N id): research/search/snow_alias.tsv
for _s, _n in (l.rstrip("\n").split("\t") for l in list(open(S / "snow_alias.tsv"))[1:] if l.strip()):
    if _s not in ft and _n in ft:
        ft[_s] = ft[_n]
scr = {l.split("\t")[0]: l.rstrip("\n").split("\t") for l in open(F / "screened_new.tsv")}
_scr0 = dict(scr)   # the single reading of 04/12/2026
# title-and-abstract decisions of the records of the revised string and of the trial-search records left unread on
# 04/12 (research/search/ta2/merged_ta.tsv: kept when either the first or the blind second reading kept the record)
scr.update({l.split("\t")[0]: l.rstrip("\n").split("\t") for l in open(S / "ta2" / "merged_ta.tsv") if l.strip()})
_plan = json.load(open(S / "ta2" / "second_plan.json")); _planf = json.load(open(S / "ta2" / "second_plan_f.json"))
_sec = {}
for _p in sorted((S / "ta2").glob("out2_*.tsv")):
    for _l in open(_p):
        _x = _l.rstrip("\n").split("\t")
        if len(_x) > 1 and _x[0] not in ("key", "id"): _sec[_x[0]] = _x[1]
for _k in _planf["f_reading_0412_ex_score_ge_0.1"]:
    if _sec.get(_k) in ("in", "unsure"): scr[_k] = [_k, _sec[_k], "", "kept by the blind second reading of 16/12/2026"]
# the arXiv preprints of the final string that records.tsv lacked (research/search/ta3, 18/12/2026): reader A is the
# first reading; reader B, blind to it, is the second reading of A's exclusions that the classifier scores 0.1 or more
_h1 = {l.split("\t")[0]: l.rstrip("\n").split("\t") for l in open(S / "ta3" / "out_A.tsv") if l.startswith("H")}
_h2 = {l.split("\t")[0]: l.rstrip("\n").split("\t") for l in open(S / "ta3" / "out_B.tsv") if l.startswith("H")}
_hs = {l.split("\t")[0]: float(l.split("\t")[1]) for l in list(open(S / "ta3" / "scores.tsv"))[1:] if l.strip()}
_hread = {r["key"] for r in rec if r["key"] in _h1 and r["status"] in ("new", "not_screened")}   # the others keep trial decisions
_h1 = {k: v for k, v in _h1.items() if k in _hread}
_hband = [k for k, v in _h1.items() if v[1] == "ex" and _hs[k] >= 0.1]
for _k, _v in _h1.items():
    scr[_k] = _v
    if _k in _hband:
        _sec[_k] = _h2[_k][1]
        if _h2[_k][1] in ("in", "unsure"): scr[_k] = [_k, _h2[_k][1], "", "kept by the blind second reading of 18/12/2026"]
auto = {r["key"] for r in csv.DictReader(open(F / "auto_excluded.tsv"), delimiter="\t", quoting=csv.QUOTE_NONE, escapechar="\\")}
sj = json.load(open(F / "screening.json")); corpus = json.load(open(F / "corpus.json"))
sel = list(csv.DictReader(open(F / "selection.tsv"), delimiter="\t"))
new = list(csv.DictReader(open(F / "ft_new.tsv"), delimiter="\t"))
# studies that snowballing from the new inclusions found (keys R...; final/snow_new.tsv): counted with snowballing, round 1
snew_rows = [x for x in new if x["key"].startswith("R")]; new = [x for x in new if not x["key"].startswith("R")]
q = lambda r: sum(float(r[f"qa{i}"] or 0) for i in range(1, 6))
n = lambda x: f"{x:,}"
M = {}
src = Counter(r["source"] for r in rec)
# the final string on Scopus (exports scopus_6 and scopus_7, research/search/scopus/) and on arXiv (the returned preprints
# whose title or abstract matches the string, research/search/final/arxiv_final_string.txt, tools/final_corpus_v3.py)
_sc2 = sum(1 for _ in csv.DictReader(open(S / "scopus" / "scopus_7_new_2026-12-16.csv", encoding="utf-8-sig")))
_ax_raw = set()
for _f in ["arxiv_w6_raw.jsonl"] + [f"arxiv_w7_raw_A{i}.jsonl" for i in range(1, 5)]:
    for _l in open(S / "scopus" / _f):
        if _l.strip(): _ax_raw.add(json.loads(_l)["arxiv"])
_ax = sum(1 for _l in open(F / "arxiv_final_string.txt") if _l.strip())
M.update(FinScopus=3089 + _sc2, FinArxivReturned=len(_ax_raw), FinArxiv=_ax, FinRecords=3089 + _sc2 + _ax, FinDistinct=len(rec),
         FinBoth=src["arxiv|scopus"], FinScopusOnly=src["scopus"], FinArxivOnly=src["arxiv"])
# stage of every distinct record
def stage(r):
    k, st = r["key"], r["status"]
    if st in ("selected", "ft_excluded"):
        o = ft.get(r["map_id"])
        if o is None: return ("ft", "EC6")
        d = o["ft_decision"].strip().lower()
        if d == "in": return ("selected", "")
        return ("ft", (o["ft_criterion"] if d == "ex" else o["refine_criterion"]).strip().upper())
    if st == "ta_excluded": return ("ta_ex", "")
    if k in auto: return ("type", "")
    if k not in scr: return ("unread", "")
    d = scr[k][1]
    if d == "ex": return ("ta_ex", "")
    o = next((x for x in new if x["key"] == k), None)
    if o is None: return ("ft", "EC6")          # kept at title and abstract, no full text obtained
    if o["ft_decision"] == "exclude": return ("ft", o["ft_criterion"])
    return ("selected", "") if q(o) >= 3 else ("ft", "EC10")
st = {r["key"]: stage(r) for r in rec}
seen_sel = set()   # two records of one selected study (a preprint and its published version): the second is a duplicate
for r in rec:
    if st[r["key"]][0] == "selected" and r["map_id"]:
        if r["map_id"] in seen_sel: st[r["key"]] = ("ft", "EC7")
        seen_sel.add(r["map_id"])
# a full-text exclusion whose reason is a first public version before 2020 is IC4 (the period), not EC6 (form)
def _reason(r):
    return ((ft.get(r["map_id"]) if r["map_id"] else None) or ft.get(r["key"]) or next((x for x in new if x["key"] == r["key"]), None) or {}).get("ft_reason", "").strip().lower()
for r in rec:
    if st[r["key"]] == ("ft", "EC6") and ("outside 2020" in _reason(r) or "first public version is outside" in _reason(r)):
        st[r["key"]] = ("ft", "IC4")
c = Counter(v[0] for v in st.values()); crit = Counter(v[1] for v in st.values() if v[0] == "ft")
M.update(FinType=c["type"], FinUnread=c["unread"], FinTAScreened=len(rec) - c["type"] - c["unread"], FinTAExcluded=c["ta_ex"],
         FinTAKept=c["ft"] + c["selected"], FinSearchSelected=c["selected"], FinRankRead=sj["read_in_rank_order"], FinRanked=sj["to_screen"],
         FinSample=sj["sample_below"], FinSampleKept=sj["sample_kept"], FinNewScreened=sj["to_screen"] + sj["auto_excluded_by_type"],
         FinNewKept=sj["in"] + sj["unsure"])
sk = {r["key"] for r in rec}
_hnew = {r["key"] for r in rec if r["key"] in _h1 and r["status"] in ("new", "not_screened")}   # ta3 records read in this search
rank = [(int(r["rank"]), r["key"]) for r in csv.DictReader(open(F / "to_screen.tsv"), delimiter="\t", quoting=csv.QUOTE_NONE) if r["key"] in sk]
cut = sj["read_in_rank_order"]
M.update(FinRanked=len(rank), FinRankRead=sum(1 for a, k in rank if a <= cut and k in scr), FinSample=sum(1 for a, k in rank if a > cut and k in scr),
         FinSampleKept=sum(1 for a, k in rank if a > cut and k in scr and scr[k][1] in ("in", "unsure")),
         FinNewScreened=len(rank) + sum(1 for k in sk if k in auto), FinNewKept=sum(1 for a, k in rank if k in scr and scr[k][1] in ("in", "unsure")))
# title-and-abstract reading of 16/12/2026 (research/search/ta2): a first reading of every record, then a blind second
# reading of every exclusion that the classifier scored 0.1 or more, and of a random sample of 100 below 0.1
_first = {l.split("\t")[0] for l in list(open(S / "ta2" / "kept_first.tsv"))[1:] if l.strip()}
_kp = lambda ids: sum(1 for i in ids if _sec.get(i) in ("in", "unsure"))
_band = _plan["high_score"] + _plan["band_0.1_0.2"] + _planf["f_reading_0412_ex_score_ge_0.1"]
_tsf = {r["key"]: float(r["score"]) for r in csv.DictReader(open(F / "to_screen.tsv"), delimiter="\t", quoting=csv.QUOTE_NONE)}
M.update(FinTARead=len(rec) - c["type"] - sum(1 for r in rec if r["status"] in ("selected", "ft_excluded", "ta_excluded")),
         FinTATrial=sum(1 for r in rec if r["status"] in ("selected", "ft_excluded", "ta_excluded")),
         FinTAFirstKept=len(_first) + sum(1 for k, v in _scr0.items() if k in sk and v[1] in ("in", "unsure"))
         + sum(1 for k, v in _h1.items() if k in _hnew and v[1] in ("in", "unsure")),
         FinTASecondRead=len(_band) + len(_plan["random_sample_below"]))
# the second reading counted by score, as the paper states it: every first-reading exclusion scored 0.1 or more was read
# again (the plan read them as its band, and 22 of them through its random sample, which was drawn below 0.2), and the
# sampled exclusions scored below 0.1 are a simple random sample of the exclusions below 0.1
_r2 = [k for k in dict.fromkeys(list(_band) + list(_plan["random_sample_below"]) + [k for k in _hband if k in _hnew]) if k in sk]   # records of the search only
_tsf.update(_hs)
_hi2 = [k for k in _r2 if _tsf.get(k, 1.0) >= 0.1]; _lo2 = [k for k in _r2 if _tsf.get(k, 1.0) < 0.1]
_one = [k for k, v in scr.items() if k in sk and v[1] == "ex" and k not in set(_r2)]
M.update(FinTASecondBand=len(_hi2), FinTASecondBandKept=_kp(_hi2), FinTASecondKept=_kp(_r2),
         FinTASample=len(_lo2), FinTASampleKept=_kp(_lo2), FinTASamplePool=len(_lo2) + len(_one),
         FinTAOneReading=len(_one), FinTAOneReadingHigh=sum(1 for k in _one if _tsf.get(k, 1.0) >= 0.1))
def _wilson(k, n, z=1.96):
    p = k / n; d = 1 + z * z / n; c = p + z * z / (2 * n); h = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5)
    return (c - h) / d, (c + h) / d
_lo, _hi = _wilson(M["FinTASampleKept"], M["FinTASample"])
M.update(FinTASampleRate=str(round(100 * M['FinTASampleKept'] / M['FinTASample'])), FinTASampleLo=f"{round(100 * _lo, 1):.1f}", FinTASampleHi=f"{round(100 * _hi, 1):.1f}")
for k in ("EC1", "EC2", "EC3", "EC4", "EC5", "EC6", "EC7", "EC8", "EC9", "EC10", "EC11", "EC12"):
    M["FinEx" + {"1": "One", "2": "Two", "3": "Three", "4": "Four", "5": "Five", "6": "Six", "7": "Seven", "8": "Eight", "9": "Nine", "10": "Ten", "11": "Eleven", "12": "Twelve"}[k[2:]]] = crit[k]
# EC6 split: no full text obtainable legally, or a full text that fails a criterion of form (one-page abstract, poster,
# tutorial proposal, language, a chapter first published before the period)
_ec6 = [r for r in rec if st[r["key"]] == ("ft", "EC6")]
_why = lambda r: ((ft.get(r["map_id"]) if r["map_id"] else None) or ft.get(r["key"]) or {}).get("ft_reason", "no full text").strip().lower()
# no legal full text: the reasons of the readers and of the fetches say so ("no full text", "fetch failed", "no reachable
# legal copy"), or the stored text is not the paper; software or data records have no paper (EC6 counts them as no full text)
_NOTEXT = ("no full text", "fetch failed", "no reachable legal copy", "final search, full-text screening")
_kind6 = lambda r: "software" if _why(r).startswith("software record") else "notext" if _why(r).startswith(_NOTEXT) else "form"
M["FinExSixNoText"] = sum(1 for r in _ec6 if _kind6(r) == "notext")
M["FinExSixSoftware"] = sum(1 for r in _ec6 if _kind6(r) == "software")
M["FinExSixForm"] = sum(1 for r in _ec6 if _kind6(r) == "form")
M["FinExSixSpringer"] = sum(1 for r in _ec6 if _kind6(r) == "notext" and r["doi"].lower().startswith("10.1007/"))
M["FinExIcOne"] = crit["IC1"]   # single agents with no language model, found at full text
M["FinExIcFour"] = crit["IC4"]   # first public version before 2020 (online first included), found at full text
M["FinFTExcluded"] = sum(crit[k] for k in ("IC1", "IC4", "EC1", "EC2", "EC3", "EC4", "EC5", "EC6", "EC7"))
M["FinFSExcluded"] = sum(crit[k] for k in ("EC8", "EC9", "EC10", "EC11", "EC12"))
M["FinFTIncluded"] = M["FinTAKept"] - M["FinFTExcluded"]
assert M["FinFTIncluded"] - M["FinFSExcluded"] == c["selected"], (M, c, crit)
# snowballing and selection (hybrid strategy): the seed set is the studies selected from the Scopus records
o = Counter(r["origin"] for r in sel)
its = hj["iterations"]
M.update(FinSnow=hj["snowballing"], FinSnowRounds=len(its), FinPilotSelected=len(sel), FinNotReached=o["not reached"],
         FinSnowBS=hj["by_bs"], FinSnowFS=hj["by_fs"], FinSnowBoth=hj["by_both"],
         FinRefsRead=sum(i["references"] for i in its) + hj["closing_iteration"]["references"], FinCitingRead=sum(i["citing"] for i in its) + hj["closing_iteration"]["citing"],
         FinNoText=sum(1 for k, v in scr.items() if k in sk and v[1] in ("in", "unsure") and not any(x["key"] == k for x in new)))
for i, it in enumerate(its): M["FinSnow" + ["One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight"][i]] = it["added"]
assert c["selected"] == hj["seed"], (c["selected"], hj["seed"])
M["FinSelected"] = M["FinSearchSelected"] + M["FinSnow"]
ex = {r["id"]: r for r in csv.DictReader(open(S / "extraction.tsv"), delimiter="\t", quoting=csv.QUOTE_NONE)}
assert M["FinSelected"] == len(ex) == hj["selected"], (M["FinSelected"], len(ex), hj["selected"])
isag = lambda k: "agent" in (k or "agent")
M.update(FinNotReachedAgent=sum(1 for r in sel if r["origin"] == "not reached" and isag(r["system_type"])),
         FinNotReachedWfml=sum(1 for r in sel if r["origin"] == "not reached" and not isag(r["system_type"])))
searched = [i for i, r in hyb.items() if r["origin"] == "search"]; snowed = [i for i, r in hyb.items() if r["origin"].startswith("snowball")]
allnew = [x["key"] for x in new + snew_rows if x["ft_decision"] == "include" and q(x) >= 3]
M.update(FinNew=sum(1 for k in allnew if hyb[k]["origin"] == "search"), FinNewSnow=sum(1 for k in allnew if hyb[k]["origin"].startswith("snowball")),
         FinNewNotReached=sum(1 for k in allnew if hyb[k]["origin"] == "not reached"), FinSnowNew=len(snew_rows))
M.update(FinSearchAgent=sum(1 for i in searched if isag(ex[i]["system_type"])), FinSearchWfml=sum(1 for i in searched if not isag(ex[i]["system_type"])),
         FinSnowAgent=sum(1 for i in snowed if isag(ex[i]["system_type"])), FinSnowWfml=sum(1 for i in snowed if not isag(ex[i]["system_type"])))
ags = [r for r in ex.values() if isag(r["system_type"])]
M["FinAgentDebugPct"] = round(100 * sum(1 for r in ags if "debugging" in r["purpose"].split("|")) / len(ags))
# preprints among the studies that snowballing added, and effort measures of the strategy (Mourao et al. 2017)
M["FinSnowPreprint"] = sum(1 for i in snowed if ex[i]["venue_type"] == "preprint"); M["FinSearchPreprint"] = sum(1 for i in searched if ex[i]["venue_type"] == "preprint")
M["FinAnalysed"] = M["FinDistinct"] + M["FinRefsRead"] + M["FinCitingRead"]
M["FinPrecisionPct"] = f"{100 * M['FinSelected'] / M['FinAnalysed']:.1f}"; M["FinSearchPrecisionPct"] = f"{100 * M['FinSearchSelected'] / M['FinDistinct']:.1f}"
snow = ["\\begin{tabular}{@{}rrrrrrrr@{}}", "\\toprule", "Iteration & Studies & References & Citing works & BS only & FS only & Both & Added \\\\", "\\midrule"]
for i, it in enumerate(its + [hj["closing_iteration"]], 1):
    snow.append(f"{i} & {n(it['from'])} & {n(it['references'])} & {n(it['citing'])} & {it['bs'] - it['both']} & {it['fs'] - it['both']} & {it['both']} & {it['added']} \\\\")
snow += ["\\midrule", f"Total & & {n(M['FinRefsRead'])} & {n(M['FinCitingRead'])} & {hj['by_bs']} & {hj['by_fs']} & {hj['by_both']} & {hj['snowballing']} \\\\", "\\bottomrule", "\\end{tabular}"]
(R / "gen" / "gen-final-snow.tex").write_text("\n".join(snow) + "\n")
sr = json.load(open(F / "snow_refs.json")); M.update(FinRefEntries=sr["reference_entries"], FinRefScreened=sr["to_screen"], FinRefKept=sr["kept"])
ss = json.load(open(F / "snow_refs_scopus.json")); M.update(FinRefScopusSeeds=ss["seeds"], FinRefScopusEntries=ss["reference_entries"], FinRefScopusScreened=ss["to_screen"], FinRefScopusAdded=ss["added"])
sf = json.load(open(F / "snow_fwd.json")); M.update(FinFwdCiting=sf["citing_works"], FinFwdScreened=sf["new_to_map"], FinFwdKept=sf["kept_title_abstract"], FinFwdAdded=sf["added"])
# benchmark
B = list(csv.DictReader(open(S / "benchmark.tsv"), delimiter="\t"))
origin = {i: r["origin"] for i, r in hyb.items()}
M.update(FinBench=len(B), FinControl=sum(1 for b in B if b["role"] == "control"), FinBenchSearch=sum(1 for b in B if origin.get(b["id"]) == "search"),
         FinControlSearch=sum(1 for b in B if b["role"] == "control" and origin.get(b["id"]) == "search"), FinBenchAll=sum(1 for b in B if origin.get(b["id"], "not reached") != "not reached"))
# the references and citing works of the studies that the trial searches included, screened then (research/search/
# screen_v2.tsv, set snowball): set aside by year, set aside by the keyword stage (no term of the record together with a
# term of the kinds of system in title and abstract), and read at title and abstract
_sv = Counter(l.rstrip("\n").split("\t")[2] for l in list(open(S / "screen_v2.tsv"))[1:] if l.split("\t")[1:2] == ["snowball"])
M.update(SnowTrialYear=_sv["ex-auto-year"], SnowTrialKw=_sv["ex-auto-v2"], SnowTrialRead=_sv["pending"])
M["FinBenchChosen"] = M["FinBench"] + (sum(1 for l in open(S / "benchmark_removed.tsv") if l.strip()) - 1 if (S / "benchmark_removed.tsv").exists() else 0)   # chosen, before the selection
M["FinBenchLost"] = M["FinBench"] - M["FinBenchAll"]; M["FinRecallSearchPct"] = round(100 * M["FinBenchSearch"] / M["FinBench"]); M["FinRecallPct"] = round(100 * M["FinBenchAll"] / M["FinBench"])
string = json.load(open(F / "string.json"))
M.update(FinTermsI=len(string["intervention"]), FinTermsP=len(string["population"]))
lines = ["% generated by tools/genfinal.py; do not edit"] + [f"\\newcommand{{\\{k}}}{{{n(v) if isinstance(v, int) else v}}}" for k, v in M.items()]
# by source
def row(label, keys):
    ks = [r["key"] for r in rec if r["source"] in keys]
    cc = Counter(st[k][0] for k in ks)
    return f"{label} & {n(len(ks))} & {n(len(ks) - cc['type'] - cc['unread'])} & {n(cc['ft'] + cc['selected'])} & {n(cc['selected'])} \\\\"
tab = ["\\begin{tabular}{@{}lrrrr@{}}", "\\toprule", "Source or activity & Records & Screened & Kept for full text & Selected \\\\", "\\midrule",
       row("Scopus only", ("scopus",)), row("arXiv only", ("arxiv",)), row("Scopus and arXiv", ("arxiv|scopus",)), "\\midrule",
       row("Search (seed set)", ("scopus", "arxiv", "arxiv|scopus")), f"Backward snowballing (BS) only & & & & {n(M['FinSnowBS'])} \\\\", f"Forward snowballing (FS) only & & & & {n(M['FinSnowFS'])} \\\\",
       f"Both BS and FS & & & & {n(M['FinSnowBoth'])} \\\\", "\\midrule", f"Selected studies & & & & {n(M['FinSelected'])} \\\\", "\\bottomrule", "\\end{tabular}"]
(R / "gen" / "gen-final-sources.tex").write_text("\n".join(tab) + "\n")
fmt = lambda ts: ", ".join(("``" + t.rstrip("*") + "''" if " " in t or "-" in t else t.rstrip("*")) for t in ts)
show = lambda ts: " \\textbf{OR} ".join(("``" + t.rstrip("*") + "''" if " " in t or "-" in t else t.rstrip("*")) for t in ts)
up = lambda t: t.replace("model registr*", "model registry").replace("llm", "LLM").replace("w3c prov", "W3C PROV").replace("prov-o", "PROV-O").replace("ai ", "AI ").replace(" ai", " AI").replace("ml ", "ML ").replace("mlops", "MLOps").replace("jupyter", "Jupyter")
# the plural forms are included (caption of the PICOC table), so traces and logs are shown once as trace and log;
# audit* keeps its wildcard, which also matches auditing, auditable, and auditability; the proximity term of the
# population (an agent within five words of a language-model term) is shown in the syntax of Scopus
_iv = [t for t in string["intervention"] if t not in ("traces", "logs")]
_ivs = " \\textbf{OR} ".join("audit*" if t == "audit*" else show([up(t)]) for t in _iv)
_prox = "agent* \\textbf{W/5} (LLM \\textbf{OR} ``large language model'' \\textbf{OR} ``language model'' \\textbf{OR} ``generative AI'' \\textbf{OR} GPT \\textbf{OR} ``foundation model'')"
(R / "gen" / "gen-final-string.tex").write_text("% generated by tools/genfinal.py\n\\newcommand{\\FinIntervention}{" + _ivs + "}\n\\newcommand{\\FinPopulation}{" + show([up(t) for t in string["population"]]) + (" \\textbf{OR} " + _prox if string.get("population_proximity") else "") + "}\n")
(R / "gen" / "gen-final.tex").write_text("\n".join(lines) + "\n")
print(json.dumps(M)[:1500]); print(dict(c), dict(crit))
# control articles, with the source that returned each
byid = {}
for r in rec:
    if r["map_id"]: byid.setdefault(r["map_id"], set()).update(r["source"].split("|"))
name = {"scopus": "Scopus", "arxiv": "arXiv"}
ctl = ["\\begin{tabular}{@{}l>{\\raggedright\\arraybackslash}p{9.2cm}l@{}}", "\\toprule", " & Control article & Returned by \\\\", "\\midrule"]
for i, b in enumerate([b for b in B if b["role"] == "control"], 1):
    ctl.append(f"C{i} & \\stu{{{b['id']}}} {b['why'].split(':')[0]} & {', '.join(name[s] for s in sorted(byid.get(b['id'], [])))} \\\\")
ctl += ["\\bottomrule", "\\end{tabular}"]
(R / "gen" / "gen-final-control.tex").write_text("\n".join(ctl) + "\n")

# decision of every distinct record of the final string, for the replication package (final/decisions.tsv): first and
# blind second title-and-abstract readings, the stage the record reached, the criterion that excluded it, and the
# origin of the selected study in the hybrid strategy
_stage = {"type": "excluded by document type", "unread": "not read", "ta_ex": "excluded at title and abstract", "ft": "excluded at full text or final stage", "selected": "selected"}
_why2 = {}   # reasons of the final-stage decisions, later files win: refined_out.tsv, refine_v3*.tsv, pass6/adjudication.tsv
for _p, _c in [(S / "refined_out.tsv", "refine_reason")] + [(S / f"refine_v3{x}.tsv", "reason") for x in ("", "1", "2", "3", "4", "5", "6")] + [(S / "pass6" / "adjudication.tsv", "reason")]:
    if _p.exists():
        for _x in csv.DictReader(open(_p), delimiter="\t", quoting=csv.QUOTE_NONE):
            if (_x.get(_c) or "").strip(): _why2[_x["id"]] = _x[_c].strip()
_al = dict(l.rstrip("\n").split("\t") for l in list(open(S / "snow_alias.tsv"))[1:] if l.strip()); _al.update({v: k for k, v in list(_al.items())})
def _reason2(r, cr):
    w = _reason(r) or next((_why2[i] for i in (r["map_id"], r["key"], _al.get(r["map_id"], "")) if i in _why2), "")
    if w: return w
    return {"EC10": "quality score below 3 of 5", "IC4": "first public version before 2020", "EC7": "second record of a selected study", "EC6": "no full text obtained"}.get(cr, "")
def _origin(r):
    return next((hyb[i]["origin"] for i in (r["map_id"], r["key"], _al.get(r["map_id"], "")) if i in hyb), "")
with open(F / "decisions.tsv", "w", newline="") as _f:
    _w = csv.writer(_f, delimiter="\t")
    _w.writerow(["key", "source", "doi", "arxiv", "year", "title", "venue", "ta_first", "ta_second", "read_in", "stage", "criterion", "reason", "study_id", "origin"])
    for r in rec:
        k = r["key"]; s0, cr = st[k]
        first = (_scr0.get(k) or _h1.get(k) or scr.get(k) or ["", ""])[1] if s0 not in ("type", "unread") else ""
        if k in _first: first = "in"
        _w.writerow([k, r["source"], r["doi"], r["arxiv"], r["year"], r["title"], r["venue"], first if r["status"] not in ("selected", "ft_excluded", "ta_excluded") else ("ex" if r["status"] == "ta_excluded" else "in"),
                     _sec.get(k, ""), "trial search" if r["status"] in ("selected", "ft_excluded", "ta_excluded") else ("" if s0 == "type" else "final search"),
                     _stage[s0], cr, _reason2(r, cr) if s0 == "ft" else "", (r["map_id"] or k) if s0 == "selected" else "", _origin(r) if s0 == "selected" else ""])
