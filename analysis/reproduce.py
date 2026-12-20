"""Recomputes the counts of the search, the selection, and the snowballing from the tables of this package and compares
each one with the value printed in the paper (expected/gen-final.tex, written by the scripts as run).
Run from the package root: python3 analysis/reproduce.py   (Python 3.8 or later, standard library only)
"""
import csv, json, re, subprocess, sys
from collections import Counter
from pathlib import Path

P = Path(__file__).resolve().parent.parent
csv.field_size_limit(10**9)
read = lambda p: list(csv.DictReader(open(P / p), delimiter="\t", quoting=csv.QUOTE_NONE))
expected = {k: v.replace(",", "") for k, v in re.findall(r"\\newcommand\{\\(\w+)\}\{([^}]*)\}", open(P / "analysis/expected/gen-final.tex").read())}
got = {}

# search: records by source and the string applied again to the arXiv preprints
rec = read("selection/records.tsv")
src = Counter(r["source"] for r in rec)
got.update(FinDistinct=len(rec), FinScopusOnly=src["scopus"], FinArxivOnly=src["arxiv"], FinBoth=src["arxiv|scopus"])
got["FinArxivReturned"] = sum(1 for _ in open(P / "search/arxiv_returned.tsv")) - 1
r = subprocess.run([sys.executable, str(P / "search/apply_string.py")], capture_output=True, text=True)
got["FinArxiv"] = sum(1 for l in open(P / "search/arxiv_matched_again.txt") if l.strip())

# selection: the stage each record reached and the criterion that excluded it
stage = Counter(r["stage"] for r in rec)
crit = Counter(r["criterion"] for r in rec if r["criterion"])
got.update(FinType=stage["excluded by document type"], FinTAExcluded=stage["excluded at title and abstract"],
           FinTAKept=stage["excluded at full text or final stage"] + stage["selected"], FinSearchSelected=stage["selected"])
names = {"1": "One", "2": "Two", "3": "Three", "4": "Four", "5": "Five", "6": "Six", "7": "Seven", "8": "Eight", "9": "Nine", "10": "Ten", "11": "Eleven", "12": "Twelve"}
for k, v in names.items():
    got["FinEx" + v] = crit["EC" + k]
got.update(FinExIcOne=crit["IC1"], FinExIcFour=crit["IC4"])

# snowballing: backward and forward snowballing from the seed set over the citation links, in iterations until an
# iteration adds no study (Wohlin 2014; hybrid strategy of Mourao et al. 2017)
pool = {x["id"]: x for x in read("snowballing/studies.tsv")}
seed = {i for i, x in pool.items() if x["origin"] == "search"}
cites, citedby = {}, {}
for x in read("snowballing/links.tsv"):
    if x["citing"] in pool and x["cited"] in pool:
        cites.setdefault(x["citing"], set()).add(x["cited"]); citedby.setdefault(x["cited"], set()).add(x["citing"])
got_ids, front, added, how = set(seed), set(seed), [], {}
while front:
    bs = set().union(*[cites.get(i, set()) for i in front]) - got_ids
    fs = set().union(*[citedby.get(i, set()) for i in front]) - got_ids
    for i in bs | fs:
        how[i] = "both" if i in bs and i in fs else ("bs" if i in bs else "fs")
    if bs | fs: added.append(len(bs | fs))
    got_ids |= bs | fs; front = bs | fs
h = Counter(how.values())
got.update(FinSnow=len(got_ids) - len(seed), FinSnowRounds=len(added), FinSnowBS=h["bs"], FinSnowFS=h["fs"], FinSnowBoth=h["both"])
for i, n in enumerate(added):
    got["FinSnow" + ["One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight"][i]] = n
origin = {i: ("search" if i in seed else "snowballing") for i in got_ids}

# selected studies: kinds of system and preprints, from the extraction data
ex = {x["id"]: x for x in read("extraction/extraction.tsv")}
isag = lambda k: "agent" in (k or "agent")
got.update(FinSelected=len(ex), FinSearchAgent=sum(1 for i in ex if origin.get(i) == "search" and isag(ex[i]["system_type"])),
           FinSearchWfml=sum(1 for i in ex if origin.get(i) == "search" and not isag(ex[i]["system_type"])),
           FinSnowAgent=sum(1 for i in ex if origin.get(i) == "snowballing" and isag(ex[i]["system_type"])),
           FinSnowWfml=sum(1 for i in ex if origin.get(i) == "snowballing" and not isag(ex[i]["system_type"])),
           FinSearchPreprint=sum(1 for i in ex if origin.get(i) == "search" and ex[i]["venue_type"] == "preprint"),
           FinSnowPreprint=sum(1 for i in ex if origin.get(i) == "snowballing" and ex[i]["venue_type"] == "preprint"))
assert set(ex) == got_ids, "the extraction data and the snowballing disagree on the selected studies"

bad = 0
for k, v in got.items():
    ok = str(v) == expected.get(k)
    bad += not ok
    print(f"{'ok  ' if ok else 'DIFF'} {k:22} recomputed {v:>6}   paper {expected.get(k)}")
print(f"\n{len(got) - bad} of {len(got)} counts match the paper")
sys.exit(1 if bad else 0)
