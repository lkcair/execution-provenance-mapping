"""Applies the search string to the preprints that the arXiv search interface returned (arxiv_returned.tsv) the way
Scopus applies it to title and abstract: whole words and phrases, a plural s, any ending for a term with *, and agent*
within five words of a language-model term. Keeps the preprints first posted from 2020 to 2026, writes their
identifiers to arxiv_matched_again.txt, and compares them with arxiv_matched.txt.
Run from this folder: python3 apply_string.py
"""
import csv, json, re, sys
from pathlib import Path

D = Path(__file__).resolve().parent
csv.field_size_limit(10**9)
st = json.load(open(D.parent / "protocol" / "search_string.json"))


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


rows = list(csv.DictReader(open(D / "arxiv_returned.tsv"), delimiter="\t", quoting=csv.QUOTE_NONE))
T = lambda r: (r["title"] + " . " + r["abstract"]).lower()
fin = sorted(r["arxiv"] for r in rows if 2020 <= int(r["published"][:4]) <= 2026 and RI.search(T(r)) and (RP.search(T(r)) or prox(T(r))))
(D / "arxiv_matched_again.txt").write_text("\n".join(fin) + "\n")
ref = [l.strip() for l in open(D / "arxiv_matched.txt") if l.strip()]
print(f"returned {len(rows)}, matched {len(fin)}, as in the paper: {fin == ref}")
sys.exit(0 if fin == ref else 1)
