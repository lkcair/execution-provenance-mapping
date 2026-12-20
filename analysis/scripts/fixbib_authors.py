"""Replace author = {Anonymous} in studies.bib with the authors of the study, taken in this order from
research/search/authors_fix.tsv, the candidate metadata, and the OpenAlex record (research/search/enrich/openalex).
The dissertation cites the selected studies through studies.bib, so its bibliography needs the names; the paper's
appendix already prints them through tools/genstudies.py. Edits only the author field of anonymous entries.
Run with the project venv: .venv/bin/python tools/fixbib_authors.py [--apply]"""
import csv, json, re, sys
from pathlib import Path
from unidecode import unidecode

csv.field_size_limit(10**9)
ROOT = Path(__file__).resolve().parent.parent
S = ROOT / "research" / "search"
sys.path.insert(0, str(ROOT / "tools"))
import genresults  # noqa: E402

fix = {r["id"]: r["authors"].strip() for r in csv.DictReader(open(S / "authors_fix.tsv"), delimiter="\t")
       if (r.get("authors") or "").strip() and not r["authors"].startswith("error")}
cand = genresults.load_candidates()


def clean(names):
    out = []
    for n in names:
        n = " ".join(n.split()).strip(" ,;")
        if not n:
            continue
        if not all(ord(ch) < 0x250 for ch in n):
            n = unidecode(n)
        out.append(n.replace("&", "\\&").replace("%", "\\%"))
    return " and ".join(out)


def authors(i):
    if i in fix:
        return clean(re.split(r"\s+and\s+", fix[i])), "authors_fix"
    a = (cand.get(i, {}).get("authors") or "").strip()
    if a and a.lower() not in ("anonymous", "none"):
        return clean(re.split(r";|\s+and\s+|\|", a)), "candidates"
    p = S / "enrich" / "openalex" / f"{i}.json"
    if p.exists():
        r = json.loads(p.read_text())
        names = [x["name"] for x in r.get("authorships", []) if x.get("name")]
        if names:
            return clean(names), "openalex"
    return "", ""


text = (ROOT / "studies.bib").read_text()
src_count, missing = {}, []


def repl(m):
    key = m.group(1)
    a, src = authors(key)
    if not a:
        missing.append(key)
        return m.group(0)
    src_count[src] = src_count.get(src, 0) + 1
    return m.group(0).replace("author = {Anonymous}", "author = {" + a + "}")


new = re.sub(r"@\w+\{([^,]+),\n  author = \{Anonymous\}", repl, text)
print("filled", src_count, "still anonymous", len(missing), missing[:10])
if "--apply" in sys.argv:
    (ROOT / "studies.bib").write_text(new)
    print("studies.bib updated")
