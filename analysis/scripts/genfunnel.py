"""Per-source, per-stage funnel table (gen-funnel.tex). Run after genresults, which writes extraction.tsv."""
import csv, glob, re
from collections import Counter
from pathlib import Path

csv.field_size_limit(10**9)
ROOT = Path(__file__).resolve().parent.parent
S = ROOT / "research" / "search"
SRC = {"search": "Database searches, rounds 1 and 2", "search_v2": "Workflow and ML searches, rounds 2 and 3",
       "search_r4": "Explanation and integration searches, round 4",
       "search_r5": "Execution-record search, round 5",
       "search_r6": "Validated pairs, round 6",
       "snowball": "Snowballing", "kwdb": "Database keyword exclusions, screened in full",
       "kwsnow": "Snowballing keyword exclusions, screened in full",
       "probe": "Recall check", "incid": "Found while reading full texts"}
PREFIX = {"C": "search", "W": "search_v2", "S": "snowball", "N": "snowball", "P": "probe"}
R4 = set((S / "r4_ids.txt").read_text().split()) if (S / "r4_ids.txt").exists() else set()
R5 = set((S / "r5_ids.txt").read_text().split()) if (S / "r5_ids.txt").exists() else set()
R6 = set((S / "r6_ids.txt").read_text().split()) if (S / "r6_ids.txt").exists() else set()


def lines(p):
    return [l.rstrip("\n").split("\t") for l in list(open(p))[1:] if l.strip()]


def main():
    cand, year, kw, kept = Counter(), Counter(), Counter(), Counter()
    kwdb = set()  # database keyword exclusions, all screened by readers at title and abstract
    for key, st, auto in (r[:3] for r in lines(S / "screen_v2.tsv")):
        if auto.startswith("ex-auto") and not auto.startswith("ex-auto-year") and st in ("search", "search_v2"):
            kwdb.add(key)
        cand[st] += 1
        if auto.startswith("ex-auto-year"):
            year[st] += 1
        elif auto.startswith("ex-auto"):
            kw[st] += 1
        else:
            kept[st] += 1
    # the recall check skipped the keyword stage; studies found while reading full texts skipped screening too
    probe = len(lines(S / "probe_candidates.tsv"))
    pp = list(csv.DictReader(open(S / "probe_pending.tsv"), delimiter="\t", quoting=csv.QUOTE_NONE))
    incid = {r["id"] for r in pp if r.get("sources_found_in") == "incidental"}
    cand["probe"], kept["probe"], kw["probe"] = probe, probe, None
    cand["incid"], kept["incid"], kw["incid"], year["incid"], year["probe"] = len(incid), len(incid), None, 0, 0
    # keyword exclusions that readers screened anyway: snowballing in full, database searches by a sample
    kwread = Counter()
    kwread["snowball"] = sum(len(lines(p)) for p in S.glob("batches/snowall_[0-9]*.tsv")) + \
        sum(len(lines(p)) for p in S.glob("batches/snowall2_[0-9]*.tsv")) + len(lines(S / "batches" / "kwsample_snow.tsv"))
    # title and abstract: last decision per id, by source of the id
    ta = {}
    files = [S / "screened.tsv"] + sorted(S.glob("screened_b*.tsv"), key=lambda x: int(re.sub(r"\D", "", x.stem) or 0))
    files += [S / "screened_probe_ta.tsv"] if (S / "screened_probe_ta.tsv").exists() else []
    files += sorted(S.glob("screened_kwsample*.tsv")) + sorted(S.glob("screened_snowall*.tsv")) + sorted(S.glob("screened_snowrs*.tsv"))
    # the rerun screened_dbkw_blank2r.tsv supersedes screened_dbkw_blank2.tsv
    files += [p for p in sorted(S.glob("screened_dbkw_*.tsv")) if p.name != "screened_dbkw_blank2.tsv"]
    files += [p for p in (S / "screened_r4.tsv", S / "screened_r5.tsv", S / "screened_r6.tsv") if p.exists()]
    for p in files:
        for r in lines(p):
            if len(r) > 1 and r[1].strip() in ("in", "unsure", "ex"):
                ta[r[0]] = r[1].strip()
    # records that the full screening of snowballing keyword exclusions brought to full text
    alias_s = dict(tuple(l) for l in lines(S / "snow_alias.tsv")) if (S / "snow_alias.tsv").exists() else {}
    own = {r["id"] for p in S.glob("ft/out_ft*.tsv") for r in csv.DictReader(open(p), delimiter="\t", quoting=csv.QUOTE_NONE)}
    kwfull = {i for i in own if i.startswith("S") and int(i[1:5]) >= 94}
    kwfull |= {n for s_, n in alias_s.items() if s_ in own and n not in own}
    kwfull -= set(alias_s)

    def src(i):
        if i in incid:
            return "incid"
        if i in kwdb:
            return "kwdb"
        # an N id that a regular screening pass kept stays in the snowballing row even when its reading came from S
        if i.startswith(("SA", "SB", "SK")) or (i in kwfull and not (i[:1] == "N" and ta.get(i) in ("in", "unsure"))):
            return "kwsnow"
        if i in R4:
            return "search_r4"
        if i in R5:
            return "search_r5"
        if i in R6:
            return "search_r6"
        return "probe" if i.startswith("PR") else PREFIX.get(i[:1])
    # a record kept from the keyword exclusions counts once, under its screening id (SA, SB, SK), not again under the
    # S or N id it took for full-text reading
    takept = Counter(src(i) for i, d in ta.items() if d in ("in", "unsure") and src(i)
                     and not (src(i) == "kwsnow" and not i.startswith(("SA", "SB", "SK")))
                     and i not in alias_s)
    takept["incid"] = None
    f1 = sum(1 for p in S.glob("batches/snowall_[0-9]*.tsv") for _ in lines(p)) + len(lines(S / "batches" / "kwsample_snow.tsv"))
    f2 = sum(1 for p in S.glob("batches/snowall2_[0-9]*.tsv") for _ in lines(p))
    cand["kwsnow"], year["kwsnow"], kw["kwsnow"], kept["kwsnow"] = f1 + f2, None, None, None
    cand["kwdb"], year["kwdb"], kw["kwdb"], kept["kwdb"] = len(kwdb), None, None, None
    ex = {r["id"]: r for r in csv.DictReader(open(S / "extraction.tsv"), delimiter="\t", quoting=csv.QUOTE_NONE)}
    ftrows = {}
    for p in sorted(S.glob("ft/out_ft*.tsv")):
        for r in csv.DictReader(open(p), delimiter="\t", quoting=csv.QUOTE_NONE):
            ftrows.setdefault(r["id"], r)
    alias = dict(tuple(l) for l in lines(S / "snow_alias.tsv")) if (S / "snow_alias.tsv").exists() else {}
    read = Counter(src(i) for i in {alias.get(i, i) for i in ftrows} if src(i))
    inc = Counter(src(i) for i in ex if src(i))
    # studies that full-text screening included and the third selection stage (criteria version 3) removed
    refined = {r["id"] for r in csv.DictReader(open(S / "refined_out.tsv"), delimiter="\t", quoting=csv.QUOTE_NONE)} \
        if (S / "refined_out.tsv").exists() else set()
    inc1 = Counter(src(i) for i in set(ex) | refined if src(i))
    order = ["search", "search_v2", "search_r4", "search_r5", "search_r6", "snowball", "kwdb", "kwsnow", "probe", "incid"]
    with open(ROOT / "gen" / "gen-funnel.tex", "w") as f:
        f.write("\\begin{tabular}{@{}lrrrrrrrr@{}}\n\\toprule\n")
        f.write("Source & Candidates & \\shortstack{Out of\\\\period} & \\shortstack{Keyword\\\\exclusions} & "
                "\\shortstack{Kept by\\\\keywords} & \\shortstack{Kept at title\\\\and abstract} & "
                "\\shortstack{Full-text\\\\candidates} & \\shortstack{Included at\\\\full text} & Selected \\\\\n\\midrule\n")
        tot = Counter()
        for k in order:
            if not cand[k]:
                continue  # a search round not yet harvested
            row = [cand[k], year[k], kw[k], kept[k], takept[k], read[k], inc1[k], inc[k]]
            for j, v in enumerate(row):
                tot[j] += 0 if (k in ("kwsnow", "kwdb") and j == 0) else (v or 0)
            f.write(SRC[k] + " & " + " & ".join("n/a" if v is None else f"{v:,}" for v in row) + " \\\\\n")
        f.write("\\midrule\nTotal & " + " & ".join(f"{tot[j]:,}" for j in range(8)) + " \\\\\n\\bottomrule\n\\end{tabular}\n")
    with open(ROOT / "gen" / "gen-funnelm.tex", "w") as f:
        f.write("\\newcommand{\\NFunnelKept}{%s}\n" % f"{tot[4]:,}")
        f.write("\\newcommand{\\KwSnowAllN}{%s}\n" % f"{cand['kwsnow']:,}")
        f.write("\\newcommand{\\KwSnowAllKept}{%s}\n" % f"{takept['kwsnow']:,}")
        f.write("\\newcommand{\\KwDbAllN}{%s}\n" % f"{cand['kwdb']:,}")
        f.write("\\newcommand{\\KwDbAllKept}{%s}\n" % f"{takept['kwdb']:,}")
        f.write("\\newcommand{\\KwDbAllRead}{%s}\n" % f"{read['kwdb']:,}")
        f.write("\\newcommand{\\KwDbAllIn}{%s}\n" % f"{inc['kwdb']:,}")
    print({k: [cand[k], year[k], kw[k], kept[k], takept[k], read[k], inc[k]] for k in order}, "kwread", dict(kwread))


if __name__ == "__main__":
    main()
