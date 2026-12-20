import csv, math
import re
from collections import Counter
from pathlib import Path

import decimal as _dec
def round(x, n=None):  # half-up rounding, as the paper reports numbers (Python's round rounds 12.5 down to 12)
    v = _dec.Decimal(str(float(x)))
    if n is None:
        return int(v.quantize(_dec.Decimal(1), rounding=_dec.ROUND_HALF_UP))
    return float(v.quantize(_dec.Decimal(1).scaleb(-n), rounding=_dec.ROUND_HALF_UP))

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

csv.field_size_limit(10**9)
ROOT = Path(__file__).resolve().parent.parent
SEARCH = ROOT / "research" / "search"
FACETS = ["contribution", "research_type", "behaviors", "config_identity", "capture", "model", "integration", "storage",
          "reasoning", "integrity", "integrity_scope", "purpose", "timing", "explanation", "explanation_as_provenance",
          "evaluation", "artifact", "community", "venue_type"]
BLUE = "#2a78d6"
LABELS = {"prov_o": "PROV-O", "prov_export": "PROV export", "otel_only": "OpenTelemetry only",
          "own_schema": "own schema", "ontology_other": "other ontology", "logs_post_hoc": "logs after the execution",
          "native_events": "native events", "audit_attribution": "audit or attribution", "store_query": "store and query"}
INK, MUTED = "#0b0b0b", "#52514e"


# one normalizer for the names in the frameworks column (instances table of tools/mapdata.py and the framework shares):
# a mention marked as only cited or compared does not count; notes in parentheses are dropped; variant spellings map to
# one name; a value that starts with a known name followed by a space (SWE-bench Lite, AppWorld traces) takes that name
FWVARIANT = {"ag2 autogen": "autogen", "autogen studio": "autogen", "openai codex cli": "codex", "codex cli": "codex",
             "codex-cli": "codex", "openai codex": "codex", "mini swe agent": "mini-swe-agent", "miniswe-agent": "mini-swe-agent",
             "a2a protocol": "a2a", "w3c prov": "prov", "w3c prov bundles": "prov", "prov package": "prov",
             "weights and biases": "weights & biases", "wandb": "weights & biases", "jupyterlab": "jupyter",
             "jupyter notebook": "jupyter", "workflow run ro-crate": "ro-crate"}


def canon_fw(raw, keys):
    v = (raw or "").strip().lower()
    if not v or v.startswith(("none", "n/a")) or re.search(r"\((cited|compared)", v) or "compared only" in v:
        return None
    v = re.sub(r"\([^)]*\)", " ", v)
    v = re.sub(r"\(.*$", " ", v)
    v = re.sub(r"\s+", " ", v).strip(" .")
    v = FWVARIANT.get(v, v)
    if v in keys:
        return v
    for k in sorted(keys, key=len, reverse=True):
        if v.startswith(k + " "):
            return k
    return v


ALLOWED = {}
NUM = ["Zero", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine"]


def allowed():
    form = (ROOT / "research" / "extraction_form.md").read_text()
    for line in form.splitlines():
        cells = [c.strip() for c in line.split("|")]
        if len(cells) > 3 and cells[1] in FACETS:
            ALLOWED[cells[1]] = [v.strip() for v in cells[2].split(",") if v.strip() and " " not in v.strip()]


def read_out():
    rows = []
    # batches in numeric order (out_ft21 before out_ft202), so a later reading is read later
    for path in sorted((p for p in (SEARCH / "ft").glob("out_ft*.tsv") if re.fullmatch(r"out_ft\d+\.tsv", p.name)),
                       key=lambda p: int(re.search(r"\d+", p.name).group())):
        with open(path, newline="") as f:
            rows += list(csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE))
    first = {}
    for r in rows:
        old = first.get(r["id"])
        redo = (old or {}).get("ft_criterion", "").strip().upper()
        notext = lambda x: (x.get("ft_reason") or "").strip().lower().startswith("no full text")
        if old is None or (redo == "EC6" and r["ft_criterion"].strip().upper() != "EC6") or \
                (redo in ("EC1", "EC2") and r.get("ft_reason", "") != old.get("ft_reason", "")) or \
                (redo == "EC6" and notext(old) and not notext(r)):   # a reading of the full text (form) replaces "no full text"
            first[r["id"]] = r
    # snowball records that the full screening of keyword exclusions numbered again (S ids) although an earlier
    # round had numbered them (N ids): the N id stays the record's id; an S reading counts only when N has none
    alias = {}
    if (SEARCH / "snow_alias.tsv").exists():
        alias = dict(line.rstrip("\n").split("\t") for line in list(open(SEARCH / "snow_alias.tsv"))[1:] if line.strip())
    for s_id, n_id in alias.items():
        r = first.pop(s_id, None)
        # the S reading also replaces an N reading without a full text (EC6), as a later reading does for one id
        if r is not None and (n_id not in first or (first[n_id]["ft_criterion"].strip().upper() == "EC6"
                                                    and r["ft_criterion"].strip().upper() != "EC6")):
            r["id"], r["_from"] = n_id, s_id
            first[n_id] = r
    out = list(first.values())
    by_id = {r["id"]: r for r in out}
    for fix in (SEARCH / "overrides.tsv", SEARCH / "manual_overrides.tsv"):
        if fix.exists():
            with open(fix, newline="") as f:
                for o in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE):
                    oid = alias.get(o["id"], o["id"])
                    if oid in by_id and (o["id"] == oid or o["id"] not in alias or by_id[oid].get("_from") == o["id"]):
                        by_id[oid][o["column"]] = o["value"]
    for r in out:
        if (r.get("ft_decision") or "").strip().lower() == "in":
            art = (r.get("artifact") or "").strip().lower() == "yes"
            q = (r.get("qa5") or "").strip()
            r["qa5"] = "1" if art else ("0.5" if q == "0.5" else "0")
    return out


def values(cell):
    return [v.strip().lower() for v in (cell or "").split("|") if v.strip() and v.strip().lower() not in ("none", "n/a")]


def camel(text):
    return "".join(w.capitalize() for w in re.split(r"[^a-zA-Z]+", text) if w)


def write_tsv(path, rows, cols):
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, delimiter="\t", extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def bar_years(included):
    years = Counter(r["year"] for r in included if r["year"].isdigit())
    xs = [str(y) for y in range(2020, 2027)]
    fig, ax = plt.subplots(figsize=(4.2, 2.2))
    ax.bar(xs, [years[x] for x in xs], color=BLUE, width=0.6)
    for x in xs:
        ax.text(x, years[x], str(years[x]), ha="center", va="bottom", fontsize=8, color=INK)
    ax.set_ylim(0, max(years.values()) * 1.15)
    ax.set_ylabel("Selected studies", fontsize=8, color=MUTED)
    ax.tick_params(labelsize=8, colors=MUTED)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    fig.tight_layout()
    fig.savefig(ROOT / "gen" / "fig-years.pdf")
    plt.close(fig)


def bars(included, facet, labels, name):
    c = Counter(v for r in included for v in values(r[facet]) if v in labels)
    keys = sorted(labels, key=lambda k: c[k])
    fig, ax = plt.subplots(figsize=(5.2, 0.28 * len(keys) + 0.5))
    ax.barh([labels[k] for k in keys], [c[k] for k in keys], color=BLUE, height=0.6)
    for i, k in enumerate(keys):
        ax.text(c[k] + 2, i, str(c[k]), va="center", fontsize=8, color=INK)
    ax.set_xlim(0, max(c.values()) * 1.12)
    ax.set_xlabel("Selected studies", fontsize=8, color=MUTED)
    ax.tick_params(labelsize=8, colors=MUTED)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    fig.tight_layout()
    fig.savefig(ROOT / "gen" / f"fig-{name}.pdf")
    plt.close(fig)


def bubble(included, fx, fy, name):
    pairs = Counter((x, y) for r in included for x in values(r[fx]) for y in values(r[fy]))
    top = max(pairs.values()) if pairs else 1
    xs = sorted({x for x, _ in pairs})
    order = ["evaluation", "validation", "solution", "philosophical", "opinion", "experience"]
    ys = sorted({y for _, y in pairs}, key=lambda y: order.index(y) if y in order else len(order) + ord(y[0]))
    fig, ax = plt.subplots(figsize=(6.2, 0.45 * len(ys) + 1.3))
    for (x, y), n in pairs.items():
        ax.scatter(xs.index(x), ys.index(y), s=30 + 900 * n / top, color=BLUE, alpha=0.75, edgecolors="white", linewidths=1)
        if n >= top / 6:
            ax.text(xs.index(x), ys.index(y), str(n), ha="center", va="center", fontsize=7, color="white")
        else:
            ax.text(xs.index(x) + 0.14, ys.index(y), str(n), ha="left", va="center", fontsize=7, color=INK)
    ax.set_xticks(range(len(xs)), [LABELS.get(x, x.replace("_", " ")) for x in xs], rotation=30, ha="right", fontsize=8)
    ax.set_yticks(range(len(ys)), [LABELS.get(y, y.replace("_", " ")) for y in ys], fontsize=8)
    ax.set_xlim(-0.6, len(xs) - 0.4)
    ax.set_ylim(-0.6, len(ys) - 0.4)
    ax.grid(color="#e4e3df", linewidth=0.6)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    fig.tight_layout()
    fig.savefig(ROOT / "gen" / f"fig-{name}.pdf")
    plt.close(fig)


def tex(text):
    text = "".join(ch for ch in (text or "") if ord(ch) < 0x250 or ch in "\u2013\u2014\u2019")
    text = text.replace("Zenodo (CERN European Organization for Nuclear Research)", "Zenodo")
    for a, b in (("\\", " "), ("&", "\\&"), ("%", "\\%"), ("_", "\\_"), ("#", "\\#"), ("$", "\\$"), ("{", ""), ("}", "")):
        text = text.replace(a, b)
    return text.strip().rstrip(".")


def load_candidates():
    cand = {}
    for p in sorted(q for q in (SEARCH / "ft").glob("ft*.tsv") if re.fullmatch(r"ft\d+\.tsv", q.name)):
        with open(p, newline="") as f:
            for r in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE):
                r.setdefault("authors", "")
                r.setdefault("sources_found_in", r.get("screen", ""))
                cand.setdefault(r["id"], r)
    with open(SEARCH / "candidates.tsv", newline="") as f:
        cand.update({r["id"]: r for r in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE, escapechar="\\")})
    if (SEARCH / "candidates_wf.tsv").exists():
        with open(SEARCH / "candidates_wf.tsv", newline="") as f:
            for r in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE, escapechar="\\"):
                cand.setdefault(r["id"], r)
    for extra in ("snow_pending.tsv", "probe_pending.tsv", "v2_pending.tsv"):
        if (SEARCH / extra).exists():
            with open(SEARCH / extra, newline="") as f:
                cand.update({r["id"]: r for r in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE)})
    # records of the final search (author M19, 04/12/2026) decided at full text (tools/final_merge.py)
    if (SEARCH / "final" / "new_candidates.tsv").exists():
        with open(SEARCH / "final" / "new_candidates.tsv", newline="") as f:
            cand.update({r["id"]: r for r in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE, escapechar="\\")})
    # an N id that only its later S reading brought to full text takes the metadata of that S row (snow_alias.tsv)
    if (SEARCH / "snow_alias.tsv").exists():
        for line in list(open(SEARCH / "snow_alias.tsv"))[1:]:
            if line.strip():
                s_id, n_id = line.rstrip("\n").split("\t")
                if n_id not in cand and s_id in cand:
                    cand[n_id] = dict(cand[s_id], id=n_id)
    return cand


def studies_bib(included):
    cand = load_candidates()
    extra = {}
    fix = SEARCH / "studies_fix.tsv"
    if fix.exists():
        with open(fix, newline="") as f:
            extra = {r["id"]: r for r in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE)}
    out = []
    for r in included:
        c = dict(cand[r["id"]])
        c.update({k: v for k, v in extra.get(r["id"], {}).items() if v})
        authors = " and ".join(tex(a) for a in c["authors"].split(";") if a.strip()) or "Anonymous"
        fields = [f"  author = {{{authors}}}", f"  title = {{{{{tex(c['title'])}}}}}", f"  year = {{{c['year']}}}"]
        if c["arxiv"] and c["venue_type"] == "preprint":
            kind = "misc"
            fields.append(f"  howpublished = {{arXiv:{c['arxiv']}}}")
        elif c["venue_type"] == "journal":
            kind = "article"
            fields.append(f"  journal = {{{tex(c['venue'])}}}")
        elif c["venue_type"] in ("conference", "workshop"):
            kind = "inproceedings"
            fields.append(f"  booktitle = {{{tex(c['venue'])}}}")
        else:
            kind = "misc"
            fields.append(f"  howpublished = {{{tex(c['venue'] or c['url'])}}}")
        if c["doi"]:
            fields.append(f"  doi = {{{c['doi']}}}")
        out.append(f"@{kind}{{{r['id']},\n" + ",\n".join(fields) + "\n}\n")
    (ROOT / "studies.bib").write_text("\n".join(out))


def main():
    rows = read_out()
    repo = re.compile(r"^arxiv$|zenodo|ssrn|researchgate|preprints\.org|techrxiv|osf", re.I)
    for r in rows:
        if repo.search((r.get("venue") or "").strip()) and (r.get("venue_type") or "").strip().lower() in ("conference", "journal", "workshop"):
            r["venue_type"] = "preprint"
    # third selection stage (criteria version 3, refine_v3.tsv): studies that full-text screening included but whose
    # contribution is not the execution record itself (EC8, EC9), whose quality score is below 3 (EC10), or that were
    # neither peer reviewed nor posted on a moderated preprint server (EC11); they leave the map as "refined"
    first_in = [r for r in rows if r["ft_decision"].strip().lower() == "in"]
    refine = {}
    if (SEARCH / "refine_v3.tsv").exists():
        with open(SEARCH / "refine_v3.tsv", newline="") as f:
            refine = {o["id"]: o for o in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE)}
    # version 3.1 (author, 24/11: scope matching the main research question) re-admits the studies that observe, audit,
    # or explain runs from their records, and integration studies misjudged as features; later rows override earlier
    if (SEARCH / "refine_v31.tsv").exists():
        with open(SEARCH / "refine_v31.tsv", newline="") as f:
            refine.update({o["id"]: o for o in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE)})
    # version 3.2 (author, 24/11, "Keep only reusable parts"): EC12 removes workflow and ML studies tied to one domain,
    # one tool, or notebook use that offer nothing an agent-records integration could reuse
    if (SEARCH / "refine_v32.tsv").exists():
        with open(SEARCH / "refine_v32.tsv", newline="") as f:
            refine.update({o["id"]: o for o in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE)})
    # final stage of the records whose full texts came through CAPES on 15/12 (IC2, EC8, EC9, EC12, same criteria)
    if (SEARCH / "refine_v33.tsv").exists():
        with open(SEARCH / "refine_v33.tsv", newline="") as f:
            refine.update({o["id"]: o for o in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE)})
    # blind full-text reading of every selected study (16/12/2026, research/search/pass2), adjudicated final-stage exclusions
    if (SEARCH / "refine_v34.tsv").exists():
        with open(SEARCH / "refine_v34.tsv", newline="") as f:
            refine.update({o["id"]: o for o in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE)})
    # blind full reading of the selected studies that the trial searches had included and the revised string reached
    # again after the reading of 16/12 (research/search/pass5), adjudicated
    if (SEARCH / "refine_v35.tsv").exists():
        with open(SEARCH / "refine_v35.tsv", newline="") as f:
            refine.update({o["id"]: o for o in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE)})
    # final stage of the trial-search records whose full texts the CAPES portal gave on 18/12/2026 (ft/out_ft213.tsv,
    # research/search/pass6), adjudicated
    if (SEARCH / "refine_v36.tsv").exists():
        with open(SEARCH / "refine_v36.tsv", newline="") as f:
            refine.update({o["id"]: o for o in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE)})
    moderated = re.compile(r"arxiv|corr|biorxiv|medrxiv|research square|ssrn|osf|techrxiv|preprints\.org|chemrxiv", re.I)

    def qa_score(r):
        return sum(float(r.get(f"qa{i}") or 0) for i in range(1, 6))

    rc = Counter()
    for r in first_in:
        o = refine.get(r["id"])
        crit = ""
        if o is not None and o["decision"].strip() == "ex":
            crit = o["criterion"].strip()
        elif qa_score(r) < 3:
            crit = "EC10"
        elif (r.get("venue_type") or "").strip().lower() == "grey" or (
                (r.get("venue_type") or "").strip().lower() == "preprint" and not moderated.search(r.get("venue") or "")):
            crit = "EC11"
        if crit:
            r["ft_decision"], r["refine_criterion"] = "refined", crit
            r["refine_reason"] = (o or {}).get("reason", "")
            rc[crit] += 1
    m_refine = {"NFirstIn": len(first_in), "NRefEight": rc["EC8"], "NRefNine": rc["EC9"], "NRefFocus": rc["EC8"] + rc["EC9"],
                "NRefTen": rc["EC10"], "NRefEleven": rc["EC11"], "NRefTwelve": rc["EC12"], "NRefOut": sum(rc.values()),
                "NRefFocusIn": len(first_in) - rc["EC8"] - rc["EC9"] - rc["EC12"],
                "NRefQualIn": len(first_in) - rc["EC8"] - rc["EC9"] - rc["EC12"] - rc["EC10"]}
    write_tsv(SEARCH / "refined_out.tsv", [r for r in first_in if r.get("refine_criterion")],
              ["id", "year", "venue", "venue_type", "refine_criterion", "refine_reason"])
    # final search (author M19, 04/12/2026): one string on Scopus and arXiv plus snowballing. A study selected before
    # stays when the string returns it or snowballing reaches it (final/selection.tsv, tools/final_selection.py); the
    # others leave the map as "refined" with criterion FS. The records of the final search read in full text
    # (final/ft_new.tsv) enter with their decisions, EC10 applied to their quality scores.
    FINAL = SEARCH / "final"
    m_final = {}
    if (FINAL / "selection.tsv").exists():
        with open(FINAL / "selection.tsv", newline="") as f:
            origin = {o["id"]: o["origin"] for o in csv.DictReader(f, delimiter="\t")}
        if (FINAL / "hybrid.tsv").exists():   # every study of the hybrid strategy, the CAPES seeds included
            with open(FINAL / "hybrid.tsv", newline="") as f:
                origin.update({o["id"]: o["origin"] for o in csv.DictReader(f, delimiter="\t")})
        for r in rows:
            if r["ft_decision"].strip().lower() == "in" and origin.get(r["id"], "not reached") == "not reached":
                r["ft_decision"], r["refine_criterion"] = "refined", "FS"
                r["refine_reason"] = "not returned by the final search string and not reached by snowballing"
        keys = list(dict.fromkeys(k for r in rows for k in r.keys() if k))
        hyb = {}   # hybrid search strategy (author M21, 10/12/2026): origin of every study, tools/hybrid_selection.py
        if (FINAL / "hybrid.tsv").exists():
            with open(FINAL / "hybrid.tsv", newline="") as f:
                hyb = {o["id"]: o["origin"] for o in csv.DictReader(f, delimiter="\t")}
        with open(FINAL / "ft_new.tsv", newline="") as f:
            new = list(csv.DictReader(f, delimiter="\t"))
        for o in new:
            r = {k: "" for k in keys}
            r.update({k: (v or "") for k, v in o.items() if k not in ("key", "ft_decision", "ft_criterion") and k is not None})
            r["id"] = o["key"]
            if o["ft_decision"] == "exclude":
                r["ft_decision"], r["ft_criterion"], r["ft_reason"] = "ex", o["ft_criterion"], (o.get("ft_reason") or "final search, full-text screening")
            elif sum(float(o[f"qa{i}"] or 0) for i in range(1, 6)) < 3:
                r["ft_decision"], r["refine_criterion"], r["refine_reason"] = "refined", "EC10", "quality score below 3 of 5"
            elif hyb and hyb.get(o["key"], "not reached") == "not reached":
                r["ft_decision"], r["refine_criterion"] = "refined", "FS"
                r["refine_reason"] = "not returned by Scopus and not reached by snowballing"
            else:
                r["ft_decision"] = "in"
            r["_from"] = "final"
            rows.append(r)
        m_final = {"NFinalKept": sum(1 for v in origin.values() if v != "not reached"), "NFinalDropped": sum(1 for v in origin.values() if v == "not reached"),
                   "NFinalNew": sum(1 for r in rows if r.get("_from") == "final" and r["ft_decision"] == "in")}
    if FINAL.exists():   # every full-text decision, for the counts of the final search (tools/genfinal.py)
        write_tsv(FINAL / "ft_all.tsv", rows, ["id", "ft_decision", "ft_criterion", "refine_criterion", "ft_reason"])
    included = [r for r in rows if r["ft_decision"].strip().lower() == "in"]
    excluded = [r for r in rows if r["ft_decision"].strip().lower() == "ex"]
    # prospective provenance (Freire et al. 2008), read from the full text of every selected study in the blind reading
    # of 16/12/2026 (research/search/pass2/out_*.tsv): stored, identified, or none; its elements; linked to the run
    pro = {}
    # the records of the revised string (16/12/2026) were read the same way, in research/search/pass3/out_*.tsv
    for p in sorted((SEARCH / "pass2").glob("out_*.tsv")) + sorted((SEARCH / "pass3").glob("out_*.tsv")) + sorted((SEARCH / "pass4").glob("out_*.tsv")) + sorted((SEARCH / "pass5").glob("out_*.tsv")) + sorted((SEARCH / "pass6").glob("out_*.tsv")):
        with open(p, newline="") as f:
            for o in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE):
                if o.get("id") and o["id"] != "id":
                    pro[o["id"]] = o
    # check of every "stored" value against the full text (research/search/prospcheck/out_*.tsv, 16/12/2026): the
    # checked value replaces the first reading
    for p in sorted((SEARCH / "prospcheck").glob("out_*.tsv")):
        with open(p, newline="") as f:
            for o in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE):
                if o.get("id") and o["id"] in pro and (o.get("value") or "").strip() in ("stored", "identified", "none"):
                    pro[o["id"]] = {**pro[o["id"]], "prospective": o["value"].strip(), "prospective_elements": (o.get("elements") or "").strip(),
                                    "linked": pro[o["id"]].get("linked", "no") if o["value"].strip() != "none" else "no"}
    for r in included:
        o = pro.get(r["id"], {})
        r["prospective"] = (o.get("prospective") or "").strip().lower()
        r["prospective_elements"] = (o.get("prospective_elements") or "").strip()
        r["prospective_linked"] = (o.get("linked") or "").strip().lower()
    cols = list(dict.fromkeys(k for r in rows for k in r.keys() if k))
    write_tsv(SEARCH / "extraction.tsv", included, cols)
    write_tsv(SEARCH / "included.tsv", included, ["id", "year", "venue", "venue_type"])
    m = {"NFTRead": len(rows), "NFTIn": len(included), "NFTEx": len(excluded), **m_refine, **m_final}
    fw = Counter()
    # same name aliases as the instances table of tools/mapdata.py (AG2 counts as AutoGen)
    FWALIAS = {"ag2": "autogen", "adk": "google adk", "model context protocol": "mcp", "agent2agent": "a2a",
               "magentic": "magentic-one", "captain-agent": "captainagent", "mini-swe-agent": "swe-agent"}
    FWKEYS = {"autogen", "ag2", "langgraph", "langchain", "crewai", "openai agents sdk", "google adk", "adk", "claude agent sdk",
              "smolagents", "llamaindex", "metagpt", "chatdev", "magentic-one", "magentic", "captainagent", "captain-agent",
              "openhands", "swe-agent", "mini-swe-agent", "claude code", "codex", "cursor", "gemini cli", "opencode",
              "openclaw", "mcp", "model context protocol", "a2a", "agent2agent"}
    for r in included:
        names = {FWALIAS.get(c, c) for c in (canon_fw(v, FWKEYS) for v in re.split(r"[|;,]", r.get("frameworks", ""))) if c}
        fw.update(names)
        if not names:
            fw["(none)"] += 1
    for key, name in (("(none)", "None"), ("mcp", "Mcp"), ("autogen", "Autogen"), ("langgraph", "Langgraph"),
                      ("langchain", "Langchain"), ("crewai", "Crewai"), ("openai agents sdk", "OpenaiAgentsSdk"),
                      ("google adk", "GoogleAdk"), ("a2a", "Atwoa")):
        m["Fw" + name] = fw.get(key, 0)
    m["NSnowIn"] = sum(1 for r in included if r["id"].startswith("S"))
    m["NProbeIn"] = sum(1 for r in included if r["id"].startswith("P"))
    m["NSearchIn"] = len(included) - m["NSnowIn"] - m["NProbeIn"]
    for crit, n in Counter(r["ft_criterion"].strip() for r in excluded).items():
        m["FTEx" + crit.upper().rstrip("0123456789") + NUM[int(crit[-1])]] = n
    retry = [r for r in excluded if r["ft_criterion"].strip().upper() == "EC6"]
    nt = re.compile(r"software record|data record|dataset|no paper|abstract|poster|slides|talk|proposal|language|outside 2020", re.I)
    for g, test in (("Wf", lambda i: i.startswith("W")), ("Other", lambda i: not i.startswith("W"))):
        grp = [r for r in rows if test(r["id"])]
        miss = [r for r in grp if r["ft_criterion"].strip().upper() == "EC6" and not nt.search(r.get("ft_reason") or "")]
        m["NoText" + g + "Pct"] = round(100 * len(miss) / max(1, len(grp)))
    soft = re.compile(r"software|zenodo record|code|replication package|readme|dataset|no paper|not a paper|data record|repository", re.I)
    form = re.compile(r"language|turkish|thesis|proposal|white ?paper|abstract-only|editorial|vision|slides|draft|spec", re.I)
    m["FTExSoftware"] = sum(1 for r in retry if soft.search(r["ft_reason"]))
    m["FTExNoText"] = sum(1 for r in retry if not soft.search(r["ft_reason"]) and not form.search(r["ft_reason"]))
    m["NFTWithText"] = len(rows) - m["FTExSoftware"] - m["FTExNoText"]
    ta = {}
    for path in [SEARCH / "screened.tsv", *sorted(SEARCH.glob("screened_b*.tsv"), key=lambda x: int(x.stem[10:]))]:
        if path.name == "screened.tsv" or int(path.stem[10:]) >= 6:
            with open(path, newline="") as f:
                for r in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE):
                    ta[r["id"]] = r["decision"].strip().lower()
    kept = {i for i, d in ta.items() if d in ("in", "unsure", "in?")}
    m["NTAScreened"] = len(ta)
    m["NTAKept"] = len(kept)
    kws = SEARCH / "screened_kwsample.tsv"
    if kws.exists():
        # random sample of the keyword-stage exclusions of the database searches, screened and read like any candidate
        # the first sample of 200 and its enlargement to 1,000 (batches/kwsample2_*), all screened and read alike
        dec = []
        for path in [kws, *sorted(SEARCH.glob("screened_kwsample2_*.tsv"))]:
            dec += list(csv.DictReader(open(path), delimiter="\t", quoting=csv.QUOTE_NONE))
        kept_s = {r["id"] for r in dec if (r.get("decision") or "").strip() in ("in", "unsure")}
        inc_s = {r["id"] for r in rows if r["id"] in kept_s and r["ft_decision"].strip().lower() == "in"}
        pool = sum(1 for line in open(SEARCH / "screen_v2.tsv") if line.split("\t")[1:2] and line.split("\t")[1].startswith("search") and line.rstrip("\n").endswith("ex-auto-v2"))
        m["KwSampleN"], m["KwSampleKept"], m["KwSampleIn"] = f"{len(dec):,}", len(kept_s), len(inc_s)
        m["KwPool"] = f"{pool:,}"

        def cp_upper(k, n, alpha=0.05):
            # one-sided Clopper-Pearson upper bound: the p at which P(X <= k | n, p) = alpha
            from math import comb
            lo, hi = 0.0, 1.0
            for _ in range(60):
                mid = (lo + hi) / 2
                if sum(comb(n, i) * mid ** i * (1 - mid) ** (n - i) for i in range(k + 1)) > alpha:
                    lo = mid
                else:
                    hi = mid
            return hi
        up = cp_upper(len(inc_s), len(dec))
        m["KwUpperPct"] = f"{100 * up:.1f}"
        m["KwUpperN"] = f"{round(up * pool, -1):,.0f}"
        m["KwPointPct"] = f"{100 * len(inc_s) / len(dec):.1f}"
        m["KwPointN"] = f"{round(len(inc_s) / len(dec) * pool, -1):,.0f}"
    kss = SEARCH / "screened_kwsample_snow.tsv"
    if kss.exists():
        # the same measurement on the snowballing records that the keyword stage removed
        dec = list(csv.DictReader(open(kss), delimiter="\t", quoting=csv.QUOTE_NONE))
        ids = dict(line.rstrip("\n").split("\t") for line in open(SEARCH / "kwsample_snow_ids.tsv") if line.strip())
        kept_s = {r["id"] for r in dec if r["decision"].strip() in ("in", "unsure")}
        inc_s = {k for k in kept_s if any(r["id"] == ids.get(k) and r["ft_decision"].strip().lower() == "in" for r in rows)}
        pool = sum(1 for line in open(SEARCH / "snow_screen.tsv") if len(line.split("\t")) > 3
                   and line.split("\t")[3].startswith("ex-auto") and line.split("\t")[3] != "ex-auto-year")
        m["KwSnowN"], m["KwSnowKept"], m["KwSnowIn"], m["KwSnowPool"] = len(dec), len(kept_s), len(inc_s), f"{pool:,}"
        # Wilson upper bound at 95% for the share of relevant studies among these exclusions
        k, n, z = len(inc_s), len(dec), 1.96
        c = (k + z * z / 2) / (n + z * z)
        h = z * ((k * (n - k) / n + z * z / 4) ** 0.5) / (n + z * z)
        m["KwSnowUpperPct"] = f"{100 * (c + h):.1f}"
        m["KwSnowUpperN"] = f"{round((c + h) * pool, -1):,.0f}"
    # every snowballing record that the keyword stage removed went to the readers, in two frames: the first
    # iterations (snow_screen.tsv, sampled then screened in full) and the later iterations (batches/snowall2_*)
    f1 = sum(1 for line in open(SEARCH / "snow_screen.tsv") if len(line.split("\t")) > 3
             and line.split("\t")[3].startswith(("ex-auto", "pending")) and line.split("\t")[3] != "ex-auto-year")
    f2 = sum(1 for p in SEARCH.glob("batches/snowall2_[0-9]*.tsv") for _ in list(open(p))[1:])
    k2 = 0
    for p in SEARCH.glob("screened_snowall2_[0-9]*.tsv"):
        k2 += sum(1 for line in list(open(p))[1:] if line.split("\t")[1].strip() in ("in", "unsure"))
    numbered = set()
    if (SEARCH / "snowall2_numbered.tsv").exists():
        numbered = {line.rstrip("\n").split("\t")[1] for line in list(open(SEARCH / "snowall2_numbered.tsv"))[1:]}
    k1 = sum(1 for line in list(open(SEARCH / "snow_pending.tsv"))[1:] if 94 <= int(line[1:5]) <= 441)
    found = [r for r in rows if r["ft_decision"].strip().lower() == "in" and (
        (r["id"].startswith("S") and 94 <= int(r["id"][1:5]) <= 441) or r.get("_from") or r["id"] in numbered)]
    # KwSnowAllN and KwSnowAllKept come from tools/genfunnel.py (gen-funnelm.tex), so text and Table 6 agree
    m["KwSnowAllIn"] = len(found)
    # blind second reading of the inclusions of the last full-text rounds, third reading on disagreement
    def outs(pattern):
        d = {}
        for p in sorted(SEARCH.glob(pattern)):
            for line in list(open(p))[1:]:
                f = line.rstrip("\n").split("\t")
                if len(f) > 1:
                    d[f[0]] = f[1].strip()
        return d
    second, third = outs("incheck_out_[0-9]*.tsv"), outs("incheck_out_t[0-9]*.tsv")
    m["InCheckN"] = len(second)
    m["InCheckDisagree"] = sum(1 for v in second.values() if v == "ex")
    m["InCheckOut"] = sum(1 for v in third.values() if v == "ex")
    flip = SEARCH / "recall_flip_20261109.tsv"
    if flip.exists():
        fids = {line.split("\t")[0] for line in open(flip) if line.strip()}
        inc_ids = {r["id"] for r in included}
        m["NRuleFixFlip"] = f"{len(fids):,}"
        m["NRuleFixKept"] = len(fids & kept)
        m["NRuleFixIncluded"] = len(fids & inc_ids)
    m["NFTOther"] = len({r["id"] for r in rows} - kept)
    cand = load_candidates()
    with open(SEARCH / "ec6_retry.tsv", "w") as f:
        f.write("id\ttitle\tyear\tvenue\tdoi\turl\treason\n")
        for r in retry:
            c = cand[r["id"]]
            f.write("\t".join([r["id"], c["title"], c["year"], c["venue"], c["doi"], c["url"], r["ft_reason"]]) + "\n")
    allowed()
    for facet in FACETS:
        c = Counter(v for r in included for v in values(r.get(facet, "")))
        for v in ALLOWED.get(facet, []):
            m["F" + camel(facet) + camel(v)] = c.get(v.lower(), 0)
        for v, n in c.items():
            m["F" + camel(facet) + camel(v)] = n
    years = Counter(r["year"] for r in included if r["year"].isdigit())
    for y in range(2020, 2027):
        m["Year" + "ABCDEFG"[y - 2020]] = years.get(str(y), 0)
    peer = Counter(r["venue"].strip().lower() for r in included
                   if r["venue_type"].strip().lower() in ("conference", "journal", "workshop"))
    m["NPeer"] = sum(peer.values())
    m["NPeerVenues"] = len(peer)
    m["NTopVenue"] = max(peer.values()) if peer else 0
    # community by venue (peer reviewed) or by a reader's judgment of topic (preprints and grey literature)
    m["NCommVenue"] = sum(peer.values())
    m["NCommTopic"] = len(included) - m["NCommVenue"]
    for c in ("ai", "sec", "db", "sw"):
        m["NCommVenue" + camel(c)] = sum(1 for r in included if r["community"].strip().lower() == c
                                         and r["venue_type"].strip().lower() in ("conference", "journal", "workshop"))
    # industrial evaluations by publication type: a self-reported industrial case in an unreviewed deposit is weaker
    ind = [r for r in included if "industrial" in values(r["evaluation"])]
    m["NIndPeer"] = sum(1 for r in ind if r["venue_type"].strip().lower() in ("conference", "journal", "workshop"))
    m["NIndOther"] = len(ind) - m["NIndPeer"]
    m["NRecentShare"] = round(100 * (years.get("2025", 0) + years.get("2026", 0)) / max(1, len(included)))
    # peer-reviewed studies per year (referee v3 #8): how much of the recent growth comes from preprints and grey literature
    pr = lambda r: r["venue_type"].strip().lower() in ("conference", "journal", "workshop")
    for y in range(2020, 2027):
        m["PeerYear" + "ABCDEFG"[y - 2020]] = sum(1 for r in included if r["year"] == str(y) and pr(r))
    m["PeerShareSix"] = round(100 * m["PeerYearG"] / max(1, years.get("2026", 0)))
    m["PeerShareEarly"] = round(100 * sum(m["PeerYear" + c] for c in "ABCDEF") / max(1, sum(years.get(str(y), 0) for y in range(2020, 2026))))
    prov = sum(1 for r in included if set(values(r["model"])) & {"prov_o", "prov_export"})
    m["NProvBased"] = prov
    m["NIntegrityAny"] = sum(1 for r in included if set(values(r["integrity"])) - {"none"})
    integ = [r for r in included if values(r["integrity"])]
    ag = [r for r in integ if "agent" in (values(r.get("system_type")) or ["agent"])]
    m["NIntegrityAgent"] = len(ag)
    # agent studies that protect the trace itself: chains, signatures, or Merkle structures over events, calls, or runs
    m["NIntegrityTraceAgent"] = sum(1 for r in ag if set(values(r["integrity"])) & {"hash_chain", "signature", "merkle"}
                                      and set(values(r.get("integrity_scope"))) & {"event", "call", "run", "chain_of_runs"})
    m["NIntegrityAgentPreprint"] = sum(1 for r in ag if r["venue_type"].strip().lower() == "preprint")
    m["NIntegrityAgentSec"] = sum(1 for r in ag if r["community"].strip().lower() == "sec")
    m["NIntegrityPreprint"] = sum(1 for r in integ if r["venue_type"].strip().lower() == "preprint")
    m["NIntegritySec"] = sum(1 for r in integ if r["community"].strip().lower() == "sec")
    spans = [r for r in included if "spans" in values(r["capture"])]
    m["NSpansOtel"] = sum(1 for r in spans if "otel_only" in values(r["model"]))
    m["NSpansOwn"] = sum(1 for r in spans if "own_schema" in values(r["model"]))
    m["NArtifact"] = sum(1 for r in included if "yes" in values(r["artifact"]))
    m["NNoEval"] = sum(1 for r in included if set(values(r["evaluation"])) <= {"example"} or not values(r["evaluation"]))
    multi = sum(1 for r in included if "several" in values(r["integration"]) or "joint_query" in values(r["integration"]))
    m["NMultiFramework"] = multi
    m["NJointQuery"] = sum(1 for r in included if "joint_query" in values(r["integration"]))
    for i, q in enumerate(["qa1", "qa2", "qa3", "qa4", "qa5"]):
        scores = [float(r[q]) for r in included if r.get(q, "").strip()]
        m["QA" + "ABCDE"[i] + "Mean"] = f"{sum(scores) / max(1, len(scores)):.2f}"
        m["QA" + "ABCDE"[i] + "Full"] = sum(1 for v in scores if v == 1)
    m["NArtifactShare"] = round(100 * m["NArtifact"] / max(1, len(included)))
    sets = {
        "JointQuery": lambda r: "joint_query" in values(r["integration"]),
        "ProvBased": lambda r: bool(set(values(r["model"])) & {"prov_o", "prov_export"}),
        "ExplProv": lambda r: "yes" in values(r["explanation_as_provenance"]),
        "Industrial": lambda r: "industrial" in values(r["evaluation"]),
        "Parallel": lambda r: "parallel" in values(r["behaviors"]),
        "Closure": lambda r: "materialized_closure" in values(r["reasoning"]),
        "LabelingIndex": lambda r: "labeling_index" in values(r["reasoning"]),
    }
    for name, test in sets.items():
        ids = [r["id"] for r in included if test(r)]
        m["Cite" + name] = "\\stus{" + ",".join(ids) + "}" if ids else ""
    agree = SEARCH / "second_agreement.tsv"
    if agree.exists():
        with open(agree, newline="") as f:
            ag = list(csv.DictReader(f, delimiter="\t"))
        m["SecondN"] = ag[0]["n"]
        m["SecondJaccard"] = f"{sum(float(x['jaccard']) for x in ag) / len(ag):.2f}"
        m["SecondExact"] = round(100 * sum(int(x["exact"]) for x in ag) / sum(int(x["n"]) for x in ag))
        low = min(ag, key=lambda x: float(x["jaccard"]))
        m["SecondLowFacet"], m["SecondLowJaccard"] = low["facet"].replace("config_identity", "configuration identity").replace("_", " "), low["jaccard"]
        with open(SEARCH / "second_extraction.tsv", newline="") as f:
            m["SecondSameDecision"] = sum(1 for r in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE)
                                          if r["ft_decision"].strip().lower() == "in")
    # the second-reader checks, grouped by the class of the checked value (not by the round that checked it): the six
    # mid-frequency behaviors are mid; every other checked value (citecheck rows included) belongs to a rare class
    MIDC = {("behaviors", v) for v in ("accountability", "check_approval", "effect", "handoff", "memory", "loop_retry")}
    rare, mid = [], []
    rare_paths = [SEARCH / "citecheck.tsv", *sorted(x for x in SEARCH.glob("rarecheck_out_*.tsv") if not re.match(r"rarecheck_out_v\d+_", x.name))]
    mid_paths = [SEARCH / "precision_out.tsv", *sorted(x for x in SEARCH.glob("rarecheck_out_v*_*.tsv") if re.match(r"rarecheck_out_v\d+_", x.name))]
    for path in rare_paths + mid_paths:
        if path.exists():
            with open(path, newline="") as f:
                for r in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE):
                    v = r["verdict"].strip().upper()
                    if v == "NOTEXT":
                        continue
                    key = ((r.get("facet") or "").strip(), (r.get("value") or "").strip())
                    (mid if path.name != "citecheck.tsv" and key in MIDC else rare).append(v)
    m["NRareChecked"] = len(rare)
    m["NRareConfirmed"] = rare.count("CORRECT")
    m["NRareConfirmedShare"] = round(100 * rare.count("CORRECT") / max(1, len(rare)))
    m["NMidChecked"] = len(mid)
    m["NMidConfirmed"] = mid.count("CORRECT")
    m["NMidConfirmedShare"] = round(100 * mid.count("CORRECT") / max(1, len(mid)))
    pc = []
    for provc in sorted(SEARCH.glob("provcheck_out*.tsv")):
        with open(provc, newline="") as f:
            pc += list(csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE))
    if pc:   # the check counts the selected studies only (a check row of a study outside the map does not count)
        in_ids = {r["id"] for r in included}
        pc = [r for r in pc if r["id"] in in_ids]
        m["NProvCheckN"] = len({r["id"] for r in pc})
        m["NProvCheckAdded"] = len({r["id"] for r in pc if r["verdict"].strip().upper() in ("PROV_O", "PROV_EXPORT")})
    freq = []
    for path in sorted(SEARCH.glob("freqcheck_out_*.tsv")):
        with open(path, newline="") as f:
            freq += [r for r in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE)
                     if r["verdict"].strip().upper() != "NOTEXT"]
    if freq:
        ok = [r for r in freq if r["verdict"].strip().upper() == "CORRECT"]
        m["NFreqN"], m["NFreqConfirmed"] = len(freq), len(ok)
        m["NFreqShare"] = round(100 * len(ok) / len(freq))
        m["NFreqWrongShare"] = round(100 * sum(1 for r in freq if r["verdict"].strip().upper() == "WRONG") / len(freq))
        share = {}
        for key in {(r["facet"], r["value"]) for r in freq}:
            n = sum(1 for r in freq if (r["facet"], r["value"]) == key)
            share[key] = sum(1 for r in ok if (r["facet"], r["value"]) == key) / n
        least = min(share.values())
        # per-class confirmation rate with a 95% Wilson interval for the classes behind the headline contrasts
        for (fc, vl), name in ((("behaviors", "calls"), "Calls"), (("behaviors", "lineage"), "Lineage"),
                               (("behaviors", "failure"), "Failure"), (("model", "own_schema"), "Own"),
                               (("purpose", "audit"), "Audit"), (("purpose", "reproducibility"), "Reprod"),
                               (("storage", "files"), "Files")):
            sub = [r for r in freq if (r["facet"], r["value"]) == (fc, vl)]
            if sub:
                kk, nn, z = sum(1 for r in sub if r["verdict"].strip().upper() == "CORRECT"), len(sub), 1.96
                c = (kk + z * z / 2) / (nn + z * z)
                h = z * ((kk * (nn - kk) / nn + z * z / 4) ** 0.5) / (nn + z * z)
                m["FreqN" + name], m["FreqRate" + name] = nn, round(100 * kk / nn)
                m["FreqLo" + name], m["FreqHi" + name] = round(100 * (c - h)), round(100 * (c + h))
                m["FreqLoFrac" + name] = c - h
        role = {"purpose": " as a purpose", "storage": " as a store", "capture": " as a capture path"}
        names = [LABELS.get(v, v.replace("_", " ")) + role.get(f, "") for f, v in sorted(share) if share[(f, v)] == least]
        m["NFreqLowName"] = names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]
        m["NFreqLowShare"] = round(100 * least)
        m["NFreqClasses"] = len(share)
    # second sample of 30 values for each of seven further classes, checked against the full texts on 16/12/2026
    # (research/search/freq2/out_*.tsv); the stored value of prospective provenance was then checked in full
    f2 = []
    for p in sorted((SEARCH / "freq2").glob("out_*.tsv")):
        with open(p, newline="") as f:
            f2 += list(csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE))
    for (fc, vl), name in ((("quality", "qa1"), "Aim"), (("explanation", "attribution"), "Expl"), (("quality", "artifact"), "Artifact"),
                           (("timing", "post_hoc"), "PostHoc"), (("purpose", "debugging"), "Debug"), (("integration", "several"), "Several"),
                           (("capture", "logs_post_hoc"), "LogsPostHoc"), (("prospective", "stored"), "Stored")):
        sub = [r for r in f2 if (r["facet"], r["value"]) == (fc, vl)]
        if sub:
            kk, nn, z = sum(1 for r in sub if r["verdict"].strip().upper() == "CORRECT"), len(sub), 1.96
            c = (kk + z * z / 2) / (nn + z * z)
            h = z * ((kk * (nn - kk) / nn + z * z / 4) ** 0.5) / (nn + z * z)
            m["FreqTwoN" + name], m["FreqTwoRate" + name] = nn, round(100 * kk / nn)
            m["FreqTwoLo" + name], m["FreqTwoHi" + name] = round(100 * (c - h)), round(100 * (c + h))
    m["FreqTwoN"] = len(f2)
    pc = []
    for p in sorted((SEARCH / "prospcheck").glob("out_*.tsv")):
        with open(p, newline="") as f:
            pc += list(csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE))
    if pc:   # the selected studies whose "stored" value was checked (one verdict per study, the later file wins)
        in_ids = {r["id"] for r in included}
        last = {r["id"]: (r.get("value") or "").strip() for r in pc if r["id"] in in_ids}
        for r in f2:
            if r["facet"] == "prospective" and r["verdict"].strip().upper() == "CORRECT" and r["id"] in in_ids:
                last.setdefault(r["id"], "stored")
        m["ProspCheckN"] = len(last)
        m["ProspCheckKept"] = sum(1 for v in last.values() if v == "stored")
    ag2 = SEARCH / "second_agreement_v2.tsv"
    if ag2.exists():
        with open(ag2, newline="") as f:
            a2 = list(csv.DictReader(f, delimiter="\t"))
        m["SecondTwoN"] = a2[0]["n"]
        m["SecondTwoJaccard"] = f"{sum(float(x['jaccard']) for x in a2) / len(a2):.2f}"
        m["SecondTwoExact"] = round(100 * sum(int(x["exact"]) for x in a2) / sum(int(x["n"]) for x in a2))
        low2 = min(a2, key=lambda x: float(x["jaccard"]))
        m["SecondTwoLowFacet"], m["SecondTwoLowJaccard"] = low2["facet"].replace("config_identity", "configuration identity").replace("_", " "), low2["jaccard"]
        sys_row = [x for x in a2 if x["facet"] == "system_type"]
        m["SecondTwoSystemJaccard"] = sys_row[0]["jaccard"] if sys_row else ""
        with open(SEARCH / "second_extraction_v2.tsv", newline="") as f:
            m["SecondTwoSameDecision"] = sum(1 for r in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE)
                                             if r["ft_decision"].strip().lower() == "in")
    prec = SEARCH / "precision_out.tsv"
    if prec.exists():
        with open(prec, newline="") as f:
            pr = list(csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE))
        ok = [r for r in pr if r["verdict"].strip().upper() == "CORRECT"]
        m["NPrecN"], m["NPrecConfirmed"] = len(pr), len(ok)
        m["NPrecShare"] = round(100 * len(ok) / max(1, len(pr)))
        m["NPrecPer"] = max(Counter(r["value"] for r in pr).values())
        est = {}
        for val in sorted({r["value"] for r in pr}):
            share = sum(1 for r in ok if r["value"] == val) / sum(1 for r in pr if r["value"] == val)
            est[val] = round(share * sum(1 for r in included if val in values(r["behaviors"])))
        low = min(est, key=est.get)
        m["NPrecLowEst"] = est[low]
        m["NPrecLowName"] = {"handoff": "handoffs", "memory": "memory", "loop_retry": "loops and retries",
                             "check_approval": "checks or approvals"}[low]
    groups = {"Agent": [], "Workflow": [], "Ml": []}
    names = {"agent": "Agent", "workflow": "Workflow", "ml_pipeline": "Ml"}
    for r in included:
        for t in values(r.get("system_type")) or ["agent"]:
            if t in names:
                groups[names[t]].append(r)
    tests = {
        "Prov": lambda r: bool(set(values(r["model"])) & {"prov_o", "prov_export"}),
        "Own": lambda r: "own_schema" in values(r["model"]),
        "Lineage": lambda r: "lineage" in values(r["behaviors"]),
        "Parallel": lambda r: "parallel" in values(r["behaviors"]),
        "Several": lambda r: "several" in values(r["integration"]) or "joint_query" in values(r["integration"]),
        "Joint": lambda r: "joint_query" in values(r["integration"]),
        "Graph": lambda r: bool(set(values(r.get("storage"))) & {"graph_db", "triple_store"}),
        "Integrity": lambda r: bool(values(r["integrity"])),
        "Reprod": lambda r: "reproducibility" in values(r["purpose"]),
        "Audit": lambda r: "audit" in values(r["purpose"]),
        "Artifact": lambda r: "yes" in values(r["artifact"]),
        "Preprint": lambda r: r.get("venue_type", "").strip().lower() == "preprint",
        "Recent": lambda r: str(r.get("year", "")).strip() in ("2025", "2026"),
        "Spec": lambda r: r.get("prospective") == "stored",
    }
    m["NProspStored"] = sum(1 for r in included if r.get("prospective") == "stored")
    m["NProspIdentified"] = sum(1 for r in included if r.get("prospective") == "identified")
    m["NProspNone"] = sum(1 for r in included if r.get("prospective") == "none")
    m["NProspMissing"] = sum(1 for r in included if r.get("prospective") not in ("stored", "identified", "none"))
    m["NProspLinked"] = sum(1 for r in included if r.get("prospective") == "stored" and r.get("prospective_linked") == "yes")
    m["NProspStoredPct"] = round(100 * m["NProspStored"] / max(1, len(included)))
    for el, name in (("workflow_definition", "Workflow"), ("pipeline_definition", "Pipeline"), ("code", "Code"),
                     ("agent_plan", "Plan"), ("agent_definition", "AgentDef"), ("prompt", "Prompt"),
                     ("tool_schema", "ToolSchema"), ("model_config", "ModelConfig"), ("environment", "Environment")):
        m["NProspEl" + name] = sum(1 for r in included if r.get("prospective") == "stored"
                                   and el in [v.strip() for v in r.get("prospective_elements", "").split("|")])
    for g, rs in groups.items():
        peer = [r for r in rs if r.get("venue_type", "").strip().lower() not in ("preprint", "grey")]
        m["Sys" + g + "PeerN"] = len(peer)
        for k in ("Prov", "Lineage", "Graph"):
            m[k + g + "PeerPct"] = round(100 * sum(1 for r in peer if tests[k](r)) / max(1, len(peer)))
    # agent studies that pass the keyword rule of the workflow and ML studies (title or abstract names provenance or
    # lineage), to show how much of the MQ7 difference the search vocabulary explains
    cand = load_candidates()
    vocab = re.compile(r"provenance|lineage", re.I)
    def words(r):
        c = cand.get(r["id"], {})
        return (c.get("title") or "") + " " + (c.get("abstract") or "")
    matched = [r for r in groups["Agent"] if vocab.search(words(r))]
    m["SysAgentVocabN"] = len(matched)
    for k in ("Prov", "Lineage", "Graph", "Reprod", "Audit"):
        m[k + "AgentVocabPct"] = round(100 * sum(1 for r in matched if tests[k](r)) / max(1, len(matched)))
    # behaviors of the multi-agent structure counted over the agent studies only, where they can occur
    for val, name in (("calls", "Calls"), ("routing", "Routing"), ("parallel", "Parallel"), ("handoff", "Handoff"),
                      ("memory", "Memory"), ("loop_retry", "Loop")):
        m["BehAgent" + name] = sum(1 for r in groups["Agent"] if val in values(r["behaviors"]))
    # single-agent or multi-agent (research/search/arity): behaviors of the multi-agent structure over the
    # studies whose reported runs involve interacting agents, where that structure can occur
    arity = {}
    for p in sorted((SEARCH / "arity").glob("out_*.tsv")):
        for line in list(open(p))[1:]:
            f = line.rstrip("\n").split("\t")
            if len(f) > 1 and f[1].strip() in ("multi", "single", "generic"):
                arity[f[0]] = f[1].strip()
    ag = groups["Agent"]
    for v, name in (("multi", "Multi"), ("single", "Single"), ("generic", "Generic")):
        m["NArity" + name] = sum(1 for r in ag if arity.get(r["id"]) == v)
    m["NArityMissing"] = sum(1 for r in ag if r["id"] not in arity)
    # blind second reading of a random sample of the arity values
    if (SEARCH / "arity_agree" / "out.tsv").exists():
        sec = {}
        for line in list(open(SEARCH / "arity_agree" / "out.tsv"))[1:]:
            f = line.rstrip("\n").split("\t")
            if len(f) > 1:
                sec[f[0]] = f[1].strip()
        n = len(sec)
        same = sum(1 for k in sec if arity.get(k) == sec[k])
        pe = sum((sum(1 for k in sec if arity.get(k) == c) / n) * (sum(1 for k in sec if sec[k] == c) / n)
                 for c in ("multi", "single", "generic"))
        m["ArityAgreeN"], m["ArityAgreeSame"] = n, same
        m["ArityKappa"] = f"{(same / n - pe) / (1 - pe):.2f}"
        m["ArityAgreeMulti"] = sum(1 for k in sec if (arity.get(k) == "multi") == (sec[k] == "multi"))
    multi = [r for r in ag if arity.get(r["id"]) == "multi"]
    for val, name in (("calls", "Calls"), ("routing", "Routing"), ("parallel", "Parallel"), ("handoff", "Handoff"),
                      ("memory", "Memory"), ("loop_retry", "Loop")):
        m["BehMulti" + name] = sum(1 for r in multi if val in values(r["behaviors"]))
    # calls among multi-agent studies scaled by the lower bound of the confirmation rate of calls
    m["CallsMultiLow"] = round(m["BehMultiCalls"] * m.get("FreqLoFracCalls", 1))
    for k in [k for k in m if k.startswith("FreqLoFrac")]:
        del m[k]
    # denominator of the MQ6 framework counts: agent studies that name at least one framework or protocol
    def fwnames(r):
        return {FWALIAS.get(c, c) for c in (canon_fw(v, FWKEYS) for v in re.split(r"[|;,]", r.get("frameworks", ""))) if c}
    # an agent framework, coding agent, or protocol of the instances table (tools/mapdata.py), so that benchmarks,
    # models, and libraries named in the facet do not count
    AGENTFW = {"autogen", "langgraph", "langchain", "crewai", "openai agents sdk", "google adk", "claude agent sdk",
               "smolagents", "llamaindex", "metagpt", "chatdev", "magentic-one", "magentic", "captainagent", "captain-agent",
               "openhands", "swe-agent", "mini-swe-agent", "claude code", "codex", "cursor", "gemini cli", "opencode",
               "openclaw", "mcp", "a2a"}
    named = [r for r in groups["Agent"] if fwnames(r) & AGENTFW]
    m["FwAgentAny"] = len(named)
    m["FwAgentAnyPct"] = round(100 * len(named) / max(1, len(groups["Agent"])))
    for key, name in (("mcp", "Mcp"), ("langgraph", "Langgraph"), ("autogen", "Autogen"), ("langchain", "Langchain"),
                      ("crewai", "Crewai"), ("openai agents sdk", "OpenaiAgentsSdk"), ("google adk", "GoogleAdk")):
        n = sum(1 for r in named if key in fwnames(r))
        m["FwAgent" + name] = n
        m["FwAgent" + name + "Pct"] = round(100 * n / max(1, len(named)))
    # sensitivity to quality: the MQ7 shares among studies with a quality score of at least 3 of 5
    def qa(r):
        total = 0.0
        for k in ("qa1", "qa2", "qa3", "qa4", "qa5"):
            try:
                total += float((r.get(k) or "0").strip() or 0)
            except ValueError:
                pass
        return total
    for g, rs in groups.items():
        strong = [r for r in rs if qa(r) >= 3]
        m["Sys" + g + "QaN"] = len(strong)
        for k in ("Prov", "Lineage", "Graph"):
            m[k + g + "QaPct"] = round(100 * sum(1 for r in strong if tests[k](r)) / max(1, len(strong)))
    # full-text exclusions by criterion; EC6 counts the candidates without a full text separately
    crit = Counter((r.get("ft_criterion") or "").strip().upper() for r in excluded)
    for c, word in (("EC1", "NoSystem"), ("EC2", "Static"), ("EC3", "NoRecord"), ("EC4", "OtherSense"),
                    ("EC5", "Secondary"), ("EC7", "Duplicate")):
        m["FTEx" + word] = crit.get(c, 0)
    m["FTExFormOther"] = crit.get("EC6", 0) - m.get("FTExNoText", 0) - m.get("FTExSoftware", 0)
    m["NPrior"] = sum(1 for r in included if (cand.get(r["id"], {}).get("prior_file") or "").strip())
    m["NPriorOnly"] = sum(1 for r in included if (cand.get(r["id"], {}).get("prior_file") or "").strip()
                          and not (cand.get(r["id"], {}).get("sources_found_in") or "").replace("prior", "").strip(" ;|,"))
    # recall of search plus snowballing on the prior collection, with a 95% Wilson interval
    if m.get("NPrior"):
        k, n_, z = m["NPrior"] - m["NPriorOnly"], m["NPrior"], 1.96
        c = (k + z * z / 2) / (n_ + z * z)
        h = z * ((k * (n_ - k) / n_ + z * z / 4) ** 0.5) / (n_ + z * z)
        m["PriorRecall"], m["PriorRecallLo"], m["PriorRecallHi"] = round(100 * k / n_), round(100 * (c - h)), round(100 * (c + h))
    # full-text fate of the screening-exclusion sample disagreements (referee v3 #12)
    disp = []
    for name in ("agreement_sample.tsv", "agreement_sample_v2.tsv"):
        if (SEARCH / name).exists():
            for r in csv.DictReader(open(SEARCH / name), delimiter="\t", quoting=csv.QUOTE_NONE):
                if r["first_decision"].strip().startswith("ex") and not (r.get("second_decision") or "").strip().startswith("ex"):
                    disp.append(r["id"])
    fate = {r["id"]: r["ft_decision"].strip().lower() for r in rows}
    m["DispN"] = len(disp)
    m["DispRead"] = sum(1 for i in disp if i in fate)
    m["DispIn"] = sum(1 for i in disp if fate.get(i) == "in")
    # test-retest: 200 random title-and-abstract decisions of the second pass, screened again blind (referee v3 #11)
    if (SEARCH / "screened_retest.tsv").exists():
        a = {l.split("\t")[0]: l.rstrip("\n").split("\t")[1] for l in list(open(SEARCH / "retest_first.tsv"))[1:]}
        b = {l.split("\t")[0]: l.split("\t")[1].strip() for l in list(open(SEARCH / "screened_retest.tsv"))[1:]}
        kk = lambda d: d in ("in", "unsure")
        nn = len(a)
        same = sum(1 for i in a if kk(a[i]) == kk(b.get(i, "")))
        pa = sum(1 for i in a if kk(a[i])) / nn
        pb = sum(1 for i in a if kk(b.get(i, ""))) / nn
        pe = pa * pb + (1 - pa) * (1 - pb)
        m["RetestN"], m["RetestSame"], m["RetestKappa"] = nn, same, f"{(same / nn - pe) / (1 - pe):.2f}"
    m["NEvalNone"] = sum(1 for r in included if not set(values(r.get("evaluation"))) - {"none"})
    m["NConfigNone"] = sum(1 for r in included if not set(values(r.get("config_identity"))) - {"none"})
    m["NIntegrityShare"] = round(100 * m["NIntegrityAny"] / max(1, len(included)))
    for g, rs in groups.items():
        m["Sys" + g + "N"] = len(rs)
        for k, test in tests.items():
            hits = sum(1 for r in rs if test(r))
            pct = round(100 * hits / max(1, len(rs)))
            # a share that rounds to 0 but is not 0 prints as "under 1", so the table never reads as none
            m[k + g + "Pct"] = "under 1" if hits and pct == 0 else pct
        # widest 95% Wilson half-width of the column, so differences inside it are not read as findings
        def half(h, n, z=1.96):
            return 100 * z * ((h * (n - h) / n + z * z / 4) ** 0.5) / (n + z * z) if n else 0
        m["Sys" + g + "Half"] = math.ceil(max(half(sum(1 for r in rs if t(r)), len(rs)) for t in tests.values()))
    # sensitivity to the candidates without a legal full text (referee v3 #5): add those that their title and
    # abstract show as likely in, with the facets their abstract states, and recompute the MQ7 shares
    nt = []
    for p in sorted(SEARCH.glob("notext_out_*.tsv")):
        nt += [r for r in csv.DictReader(open(p), delimiter="\t", quoting=csv.QUOTE_NONE)
               if (r.get("likely") or "").strip() == "in"]
    if nt:
        sysmap = {"agent": "Agent", "workflow": "Workflow", "ml_pipeline": "Ml"}
        m["NoTextLikelyIn"] = len(nt)
        for g in ("Agent", "Workflow", "Ml"):
            extra = [r for r in nt if sysmap.get((r.get("system") or "").strip()) == g]
            m["NoTextIn" + g] = len(extra)
            base = groups[g]
            for k, col in (("Prov", "prov"), ("Lineage", "lineage"), ("Graph", "graph"), ("Integrity", "integrity"),
                           ("Reprod", "reproducibility"), ("Audit", "audit")):
                hits = sum(1 for r in base if tests[k](r)) + sum(1 for r in extra if (r.get(col) or "").strip() == "yes")
                m[k + g + "PctNT"] = round(100 * hits / max(1, len(base) + len(extra)))
    # the same names and order as the facets of the Fisher table (tools/mapdata.py, FACETS)
    labels = [("Prov", "PROV-based model"), ("Own", "Own schema"), ("Lineage", "Records lineage"),
              ("Parallel", "Records parallel branches"), ("Spec", "Executed specification kept"),
              ("Graph", "Graph database or triple store"), ("Joint", "Joint query over sources"),
              ("Several", "Several sources, one at a time or jointly"), ("Integrity", "Integrity mechanism"),
              ("Reprod", "Reproducibility purpose"), ("Audit", "Audit purpose"),
              ("Artifact", "Code or data published"), ("Preprint", "Preprint"),
              ("Recent", "Appeared in 2025 or 2026")]
    with open(ROOT / "gen" / "gen-compare.tex", "w") as f:
        f.write("\\begin{tabular}{@{}lrrr@{}}\n\\toprule\n")
        f.write(f"Share of studies (\\%) & Workflows ({m['SysWorkflowN']}) & ML pipelines ({m['SysMlN']}) & Agents ({m['SysAgentN']}) \\\\\n\\midrule\n")
        for k, text in labels:
            f.write(f"{text} & {m[k + 'WorkflowPct']} & {m[k + 'MlPct']} & {m[k + 'AgentPct']} \\\\\n")
        f.write("\\bottomrule\n\\end{tabular}\n")
    studies_bib(included)
    with open(ROOT / "gen" / "gen-results-map.tex", "w") as f:
        for k, v in sorted(m.items()):
            f.write(f"\\newcommand{{\\{k}}}{{{f'{v:,}' if isinstance(v, int) else v}}}\n")
    if included:
        bar_years(included)
        bars(included, "behaviors", {"calls": "model and tool calls", "failure": "failures", "handoff": "handoffs",
                                     "lineage": "lineage", "accountability": "accountability",
                                     "effect": "external effects", "check_approval": "checks or approvals",
                                     "memory": "memory", "loop_retry": "loops and retries",
                                     "parallel": "parallel branches", "routing": "routing decisions"}, "behaviors")
        bubble(included, "contribution", "research_type", "bubble-contrib")
        bubble(included, "capture", "model", "bubble-capture")
    print(len(rows), "read;", len(included), "in;", len(excluded), "ex")


if __name__ == "__main__":
    main()
