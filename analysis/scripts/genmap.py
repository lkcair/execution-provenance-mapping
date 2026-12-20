import csv
import json
import sys
from collections import Counter
from pathlib import Path

csv.field_size_limit(10**9)

ROOT = Path(__file__).resolve().parent.parent
SEARCH = ROOT / "research" / "search"


def rows(name):
    path = SEARCH / name
    if not path.exists():
        return []
    with open(path, newline="") as f:
        return list(csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE, escapechar="\\"))


def raw_counts():
    out = {}
    for path in sorted(SEARCH.glob("raw_*.jsonl")):
        out[path.stem.removeprefix("raw_")] = sum(1 for line in open(path) if line.strip())
    return out


def macro(name, value):
    return f"\\newcommand{{\\{name}}}{{{value}}}\n"


def words(n):
    return f"{n:,}"


def main():
    raw = raw_counts()
    candidates = rows("candidates.tsv")
    screened = rows("screened.tsv")
    included = rows("included.tsv")
    secondary = rows("secondary.tsv")
    qgs = rows("qgs_recall.tsv")
    m = {}
    m["NRaw"] = words(sum(raw.values()))
    m["NRawFirst"] = words(sum(v for k, v in raw.items() if not k.endswith(("_wf", "_wf2", "_r4", "_r5", "_r6"))))
    if any(k.endswith("_r6") for k in raw):
        # round 6 (27/11/2026): the six pairs of the query validation; title-and-abstract reading in ranked order
        m["NRawRSix"] = words(sum(v for k, v in raw.items() if k.endswith("_r6")))
        r6ids = (SEARCH / "r6_ids.txt").read_text().split() if (SEARCH / "r6_ids.txt").exists() else []
        m["NRSixNew"] = words(len(r6ids))
        m["KwRSixKeep"] = words(sum(1 for r in rows("screen_v2.tsv") if r.get("auto") == "pending" and r.get("set") == "search_r6"))
        sr6 = rows("screened_r6.tsv")
        samp = set((SEARCH / "r6_sample_ids.txt").read_text().split()) if (SEARCH / "r6_sample_ids.txt").exists() else set()
        m["RSixRead"] = words(len(sr6))
        m["RSixRanked"] = words(len(sr6) - len(samp))
        m["RSixSample"] = words(len(samp))
        m["RSixSampleKept"] = sum(1 for r in sr6 if r["id"] in samp and r["decision"] in ("in", "unsure"))
        m["RSixTAKept"] = words(sum(1 for r in sr6 if r["decision"] in ("in", "unsure")))
        kk = int(m["KwRSixKeep"].replace(",", ""))
        fr = (SEARCH / "r6_sample_frame.tsv").read_text().split() if (SEARCH / "r6_sample_frame.tsv").exists() else ["", ""]
        m["RSixSampleAt"], m["RSixSampleFrame"] = words(int(fr[0])), words(int(fr[1]))  # rank reached and unread when sampled
        m["RSixNeverRead"] = words(kk - len(sr6))
        f6 = rows("ft/out_ft196.tsv")
        m["RSixFTIn"] = words(sum(1 for r in f6 if r.get("ft_decision") == "in"))
        m["RSixNoText"] = words(sum(1 for r in f6 if r.get("ft_criterion") == "EC6"))
    if any(k.endswith("_r5") for k in raw):
        m["NRawRFive"] = words(sum(v for k, v in raw.items() if k.endswith("_r5")))
        r5ids = (SEARCH / "r5_ids.txt").read_text().split() if (SEARCH / "r5_ids.txt").exists() else []
        m["NRFiveNew"] = words(len(r5ids))
        ftl = rows("ft/out_ft194.tsv") + rows("ft/out_ft195.tsv") + rows("ft/out_ft196.tsv")
        m["NLateFT"] = len(ftl)
        m["NLateNoText"] = sum(1 for r in ftl if r.get("ft_criterion") == "EC6")
        m["KwRFiveKeep"] = words(sum(1 for r in rows("screen_v2.tsv") if r.get("auto") == "pending" and r.get("set") == "search_r5"))
    if any(k.endswith("_r4") for k in raw):
        m["NRawRFour"] = words(sum(v for k, v in raw.items() if k.endswith("_r4")))
        r4ids = (SEARCH / "r4_ids.txt").read_text().split() if (SEARCH / "r4_ids.txt").exists() else []
        m["NRFourNew"] = words(len(r4ids))
        ks = rows("kwsample_r4_screened.tsv")
        if ks:
            m["KwRFourSampleN"] = len(ks)
            m["KwRFourSampleKept"] = sum(1 for r in ks if r["decision"] in ("in", "unsure"))
            m["KwRFourEx"] = words(sum(1 for r in rows("screen_v2.tsv") if r.get("auto") == "ex-auto-r4"))
            m["KwRFourKeep"] = words(sum(1 for r in rows("screen_v2.tsv") if r.get("auto") == "pending" and r.get("set") == "search_r4"))
    m["NSources"] = len({k.removesuffix("_wf2").removesuffix("_wf").removesuffix("_r4").removesuffix("_r5").removesuffix("_r6") for k in raw})
    m["NCandidates"] = words(len(candidates))
    m["NIncluded"] = len(included)
    m["NSecondary"] = len(secondary)
    if qgs:
        hit = sum(1 for r in qgs if r.get("retrieved", "").lower() in ("yes", "1", "true"))
        m["QGSHit"], m["QGSTotal"] = hit, len(qgs)
        m["QGSPct"] = round(100 * hit / len(qgs))
    years = Counter(r.get("year", "") for r in included)
    if years:
        m["YearFirst"], m["YearLast"] = min(y for y in years if y), max(y for y in years if y)
    types = Counter(r.get("venue_type", "").strip().lower() or "unknown" for r in included)
    for t, n in types.items():
        m["Type" + "".join(w.capitalize() for w in t.split())] = n
    stage1 = rows("screen_auto.tsv")
    stage2 = rows("screen_stage2.tsv")
    m["NStageOne"] = words(sum(1 for r in stage1 if r.get("auto") == "pending"))
    m["NStageTwo"] = words(sum(1 for r in stage2 if r.get("stage2") == "pending"))
    m["NTAIn"] = sum(1 for r in screened if r.get("decision") == "in")
    m["NTAUnsure"] = sum(1 for r in screened if r.get("decision") == "unsure")
    m["NTAEx"] = words(sum(1 for r in screened if r.get("decision") == "ex"))
    m["NFullText"] = m["NTAIn"] + m["NTAUnsure"]
    ex = Counter(r.get("criterion", "").strip().upper() for r in screened if r.get("decision") == "ex")
    num = ["Zero", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine"]
    for crit, n in ex.items():
        if crit[-1:].isdigit():
            m["NTAEx" + crit.rstrip("0123456789") + num[int(crit[-1])]] = words(n)
    agree = rows("agreement_sample.tsv")
    if agree:
        m["AgreeN"] = len(agree)
        m["AgreeSame"] = sum(1 for r in agree if r.get("second_decision") == r.get("first_decision"))
    snow = [r for r in rows("screen_v2.tsv") if r.get("set") == "snowball"]
    if snow:
        m["NSnowRaw"] = words(len(snow))
        m["NSnowPending"] = sum(1 for r in snow if r.get("auto") == "pending")
        done = [line.split("\t") for line in (SEARCH / "snow_done.txt").read_text().splitlines()]
        m["NSnowSources"] = sum(1 for d in done if len(d) > 1 and d[1] != "notfound")
        m["NSnowMissing"] = sum(1 for d in done if len(d) > 1 and d[1] == "notfound")
    probe = rows("probe_candidates.tsv")
    if probe:
        m["NProbeHits"] = (SEARCH / "probe_hits.txt").read_text().strip()
        m["NProbeMissing"] = len(probe)
        m["NProbePending"] = sum(1 for r in rows("probe_pending.tsv") if r.get("sources_found_in") == "arxiv-probe")
        m["NIncidental"] = sum(1 for r in rows("probe_pending.tsv") if r.get("sources_found_in") == "incidental")
    wfraw = sum(sum(1 for line in open(p) if line.strip()) for p in SEARCH.glob("raw_*_wf.jsonl"))
    if wfraw:
        m["NRawWf"] = words(wfraw)
        wf = rows("candidates_wf.tsv")
        # candidates_wf.tsv also holds the candidates of rounds 4 and 5, so the new candidates of round 2 are the
        # round 2 and 3 screening set less those that S9 (round 3) found
        r23 = sum(1 for r in rows("screen_v2.tsv") if r.get("set") == "search_v2")
        r3 = sum(1 for r in wf if "S9" in (r.get("queries") or ""))
        m["NWfNew"] = words(r23 - r3)
        wf3 = sum(sum(1 for line in open(p) if line.strip()) for p in SEARCH.glob("raw_*_wf2.jsonl"))
        if wf3:
            m["NRawWfTwo"] = words(wf3)
            m["NWfTwoNew"] = words(r3)
        v2 = rows("screen_v2.tsv")
        m["NVTwoPending"] = words(sum(1 for r in v2 if r.get("auto") == "pending"))
        dec = []
        for i in range(6, 25):
            dec += rows(f"screened_b{i}.tsv")
        m["NVTwoScreened"] = words(len(dec))
        m["NVTwoIn"] = sum(1 for r in dec if r.get("decision") == "in")
        m["NVTwoUnsure"] = words(sum(1 for r in dec if r.get("decision") == "unsure"))
        m["NVTwoEx"] = words(sum(1 for r in dec if r.get("decision") == "ex"))
        late = []
        for path in sorted(SEARCH.glob("screened_b*.tsv")):
            if int(path.stem[len("screened_b"):]) >= 25:
                late += rows(path.name)
        if late:
            m["NVThreeScreened"] = words(len(late))
            m["NVThreeIn"] = sum(1 for r in late if r.get("decision") == "in")
            m["NVThreeUnsure"] = words(sum(1 for r in late if r.get("decision") == "unsure"))
            m["NVThreeEx"] = words(sum(1 for r in late if r.get("decision") == "ex"))
    snow_all = snow
    probe_all = rows("probe_candidates.tsv")
    probe_hits = int((SEARCH / "probe_hits.txt").read_text().strip()) if (SEARCH / "probe_hits.txt").exists() else 0
    all_raw = sum(raw.values()) + len(snow_all) + probe_hits
    # the recall check and the studies found while reading full texts skip the keyword stage (gen-funnel.tex)
    incid = sum(1 for r in rows("probe_pending.tsv") if r.get("sources_found_in") == "incidental")
    all_cand = len(candidates) + len(rows("candidates_wf.tsv")) + len(snow_all) + len(probe_all) + incid
    all_kw = sum(1 for r in rows("screen_v2.tsv") if r.get("auto") == "pending") + len(probe_all) + incid
    m["NAllRaw"], m["NAllCand"], m["NAllKeyword"] = words(all_raw), words(all_cand), words(all_kw)
    agree2 = rows("agreement_sample_v2.tsv")
    if agree2:
        m["AgreeTwoN"] = len(agree2)
        m["AgreeTwoSame"] = sum(1 for r in agree2 if (r.get("second_decision") or "").startswith("ex"))
        if "AgreeN" in m:
            m["AgreeAllN"] = m["AgreeN"] + m["AgreeTwoN"]
            m["AgreeAllDisputed"] = m["AgreeAllN"] - m["AgreeSame"] - m["AgreeTwoSame"]
    key = {r["id"]: r["first_decision"] for r in rows("kappa_key.tsv")}
    second = {r["id"]: (r.get("decision") or "").strip().lower() for r in rows("kappa_out.tsv")}
    pairs = [(key[i] != "ex", second[i] != "ex") for i in key if second.get(i) in ("in", "unsure", "ex")]
    if key and len(pairs) == len(key):
        n = len(pairs)
        po = sum(a == b for a, b in pairs) / n
        pa, pb = sum(a for a, _ in pairs) / n, sum(b for _, b in pairs) / n
        pe = pa * pb + (1 - pa) * (1 - pb)
        m["KappaN"], m["KappaSame"] = n, sum(a == b for a, b in pairs)
        m["KappaValue"] = f"{(po - pe) / (1 - pe):.2f}"
        m["KappaKeptSecondEx"] = sum(a and not b for a, b in pairs)
        m["KappaExSecondKept"] = sum(b and not a for a, b in pairs)
    for src, n in raw.items():
        m["Raw" + "".join(w.capitalize() for w in src.replace("_", " ").split()).replace("2", "Two").replace("4", "Four").replace("5", "Five").replace("6", "Six")] = words(n)
    sources = [("Semantic Scholar", "semanticscholar", "3,000", "60,000"), ("OpenAlex", "openalex", "1,000", "20,000"),
               ("arXiv", "arxiv", "2,000", "40,000"), ("Crossref", "crossref", "200", "200"), ("DBLP", "dblp", "none", "none"),
               ("SOL", "sol", "none", ""), ("Venue proceedings", "venues", "none", ""),
               ("Venue proceedings (Crossref)", "venues_crossref", "none", ""), ("Prior collection", "prior", "", "")]
    with open(ROOT / "gen" / "gen-sources.tex", "w") as f:
        three = any(k.endswith("_wf2") for k in raw)
        four = any(k.endswith("_r4") for k in raw)
        five = any(k.endswith("_r5") for k in raw)
        six = any(k.endswith("_r6") for k in raw)
        nrec = 2 + three + four + five + six
        # narrow columns, so that the table fits the text width of the dissertation as well
        f.write("\\setlength{\\tabcolsep}{2.5pt}\n\\begin{tabular}{@{}lrr" + "r" * nrec + "@{}}\n\\toprule\n")
        f.write("& \\multicolumn{2}{c}{Limit per query} & \\multicolumn{" + str(nrec) + "}{c}{Records} \\\\\n")
        f.write("Source & Round 1 & " + ("Rounds 2 to 6" if six else "Rounds 2 to 5" if five else "Rounds 2 to 4" if four else "Rounds 2 and 3" if three else "Round 2") + " & Round 1 & Round 2" + (" & Round 3" if three else "") + (" & Round 4" if four else "") + (" & Round 5" if five else "") + (" & Round 6" if six else "")
                + " \\\\\n\\midrule\n")
        for label, key, lim1, lim2 in sources:
            r1, r2, r3, r4 = raw.get(key), raw.get(key + "_wf"), raw.get(key + "_wf2"), raw.get(key + "_r4")
            r5, r6 = raw.get(key + "_r5"), raw.get(key + "_r6")
            cells = [label, (lim1 or "n/a") if r1 else "n/a", (lim2 or "n/a") if (r2 or r4 or r5 or r6) else "n/a", words(r1) if r1 else "n/a", words(r2) if r2 else "n/a"]
            if three:
                cells.append(words(r3) if r3 else "n/a")
            if four:
                cells.append(words(r4) if r4 else "n/a")
            if five:
                cells.append(words(r5) if r5 else "n/a")
            if six:
                cells.append(words(r6) if r6 else "n/a")
            f.write(" & ".join(cells) + " \\\\\n")
        total = ["Total", "", "", m["NRawFirst"], m.get("NRawWf", "")] + ([m.get("NRawWfTwo", "")] if three else []) + ([m.get("NRawRFour", "")] if four else []) + ([m.get("NRawRFive", "")] if five else []) + ([m.get("NRawRSix", "")] if six else [])
        f.write("\\midrule\n" + " & ".join(total) + " \\\\\n\\bottomrule\n\\end{tabular}\n")
    qw = rows("qgs_wf/recall.tsv")
    if qw:
        m["QGSWfTotal"] = len(qw)
        m["QGSWfHit"] = sum(1 for r in qw if r["retrieved"] == "yes")
        m["QGSWfShare"] = round(100 * m["QGSWfHit"] / len(qw))
        m["QGSWfHitTwo"] = sum(1 for r in qw if r.get("retrieved_rounds_1_2") == "yes")
        m["QGSWfShareTwo"] = round(100 * m["QGSWfHitTwo"] / len(qw))
    av = SEARCH / "and_variant" / "recall.json"
    if av.exists():  # rule M13: the outcome group joined by AND to every string, as a recall test
        v = json.loads(av.read_text())
        m.update({"AndQgsAgent": v["qgs_agent_and"], "AndQgsAgentTotal": v["qgs_agent_total"], "AndQgsAgentCur": v["qgs_agent_current"],
                  "AndQgsWf": v["qgs_wf_and"], "AndQgsWfTotal": v["qgs_wf_total"], "AndQgsWfCur": v["qgs_wf_current"],
                  "AndSelAnd": v["selected_db_and"], "AndSelCur": v["selected_db_current"]})
    with open(ROOT / "gen" / "gen-map.tex", "w") as f:
        for k, v in m.items():
            f.write(macro(k, v))
    json.dump({"raw": raw, "years": years, "types": types}, sys.stdout, indent=1, default=dict)
    print()


if __name__ == "__main__":
    main()
