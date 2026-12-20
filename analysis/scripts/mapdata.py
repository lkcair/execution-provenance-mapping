"""Analyses added under rule M12 (26/11/2026): demographics, networks, vocabulary, and statistical tests over the
selected studies, matched to the OSS-ecosystems mapping (Franco-Bedoya et al., IST 2017) and above the floor of Costa
and Murta (ICGSE 2013).

Inputs: research/search/extraction.tsv (selected studies and facets), research/search/txt/<id>.txt (full texts),
candidate metadata (titles, abstracts), research/search/enrich/openalex/<id>.json and baseline_*.json
(scripts/enrich_openalex.py); the gaps of the closest reviews are listed in CHALLENGES below.
Outputs: gen-m12.tex (macros and tables) and research/search/enrich/m12.json (data for tools/mapfigs_m12.py).
Run with the project venv: .venv/bin/python tools/mapdata.py
"""
import csv, json, math, re, sys
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path

import decimal as _dec
def round(x, n=None):  # half-up rounding, as the paper reports numbers (Python's round rounds 12.5 down to 12)
    v = _dec.Decimal(str(float(x)))
    if n is None:
        return int(v.quantize(_dec.Decimal(1), rounding=_dec.ROUND_HALF_UP))
    return float(v.quantize(_dec.Decimal(1).scaleb(-n), rounding=_dec.ROUND_HALF_UP))

csv.field_size_limit(10**9)
ROOT = Path(__file__).resolve().parent.parent
S = ROOT / "research" / "search"
E = S / "enrich"
sys.path.insert(0, str(ROOT / "tools"))

R = list(csv.DictReader(open(S / "extraction.tsv"), delimiter="\t", quoting=csv.QUOTE_NONE))
IDS = [r["id"] for r in R]
BY = {r["id"]: r for r in R}
M, OUT = {}, {}
TABLES = []


def vals(c):
    return [v.strip().lower() for v in (c or "").split("|") if v.strip() and v.strip().lower() not in ("none", "n/a")]


def systems(r):
    return vals(r.get("system_type")) or ["agent"]


def is_agent(r):
    return "agent" in systems(r)


def macro(name, v):
    M[name] = v


def latin(name):
    """OpenAlex sometimes gives an author's name in another script; the paper prints it transliterated."""
    from unidecode import unidecode
    return name if all(ord(ch) < 0x250 for ch in name) else unidecode(name)


def short(i, n=6):
    w = (CAND.get(i, {}).get("title") or "").split()
    return tex(" ".join(w[:n]).rstrip(":,") + (" ..." if len(w) > n else ""))


def tex(s):
    return str(s).replace("&", "\\&").replace("%", "\\%").replace("_", "\\_").replace("#", "\\#")


def stus(ids, k=None):
    ids = sorted(set(ids), key=lambda i: IDS.index(i) if i in IDS else 0)
    if k is not None and len(ids) > k:
        return "\\stus{" + ",".join(ids[:k]) + "} and " + str(len(ids) - k) + " more"
    return "\\stus{" + ",".join(ids) + "}" if ids else "none"


# ---------------------------------------------------------------- metadata (titles, abstracts)
import genresults  # noqa: E402
CAND = genresults.load_candidates()


def text_ta(i):
    c = CAND.get(i, {})
    return ((c.get("title") or "") + " " + (c.get("abstract") or "")).lower()


def fulltext(i):
    p = S / "txt" / f"{i}.txt"
    t = p.read_text(errors="ignore") if p.exists() else ""
    cut = [m.start() for m in re.finditer(r"\n\s*(References|REFERENCES|Bibliography)\s*\n", t)]
    if cut and cut[-1] > len(t) * 0.5:
        t = t[:cut[-1]]
    return t.lower()


FT = {i: fulltext(i) for i in IDS}

# ---------------------------------------------------------------- 1. how studies name the record (OSS Fig. 7)
FAMILIES = [
    ("prov", "Provenance", r"provenan\w*"),
    ("lineage", "Lineage", r"\blineage\b"),
    ("trace", "Traces, telemetry, observability", r"\btrac(?:e|es|ing)\b|\btelemetry\b|\bobservab\w+|\bspans?\b|\btrajector(?:y|ies)\b"),
    ("audit", "Audit trails and logs", r"\baudit (?:trails?|logs?|records?)\b|\blogs?\b|\blogging\b"),
    ("exec", "Execution records", r"\bexecution (?:records?|histor(?:y|ies)|graphs?|data|metadata)\b|\brun records?\b|\bruntime records?\b"),
]
naming = {}
for i in IDS:
    t = FT[i] or text_ta(i)
    n = max(1, len(t.split()))
    cnt = {k: len(re.findall(rx, t)) for k, _, rx in FAMILIES}
    dom = max(cnt, key=lambda k: cnt[k]) if any(cnt.values()) else "none"
    ta = text_ta(i)
    ta_has = [k for k, _, rx in FAMILIES if re.search(rx, ta)]
    naming[i] = {"dominant": dom, "per1000": {k: 1000 * v / n for k, v in cnt.items()}, "ta": ta_has}  # unrounded, so the 1.0 per thousand test is exact
OUT["naming"] = naming
for k, label, _ in FAMILIES:
    for key, grp in (("All", IDS), ("Agent", [i for i in IDS if is_agent(BY[i])]),
                     ("Wf", [i for i in IDS if "workflow" in systems(BY[i])]),
                     ("Ml", [i for i in IDS if "ml_pipeline" in systems(BY[i])])):
        n = sum(1 for i in grp if naming[i]["dominant"] == k)
        macro(f"Name{k.capitalize()}{key}", n)
        macro(f"Name{k.capitalize()}{key}Pct", round(100 * n / max(1, len(grp))))
macro("NameMulti", sum(1 for i in IDS if len([k for k, v in naming[i]["per1000"].items() if v >= 1.0]) >= 2))
macro("NameMultiPct", round(100 * M["NameMulti"] / len(IDS)))
# agreement between the title-and-abstract term and the full-text dominant family
agree = sum(1 for i in IDS if naming[i]["dominant"] in naming[i]["ta"])
macro("NameTaAgree", agree)
macro("NameTaAgreePct", round(100 * agree / len(IDS)))

# ---------------------------------------------------------------- 2. vocabulary keyness, agent vs workflow and ML
STOP = set("""a about above after again against all also am an and any are as at be because been before being below
between both but by can could did do does doing down during each few for from further had has have having he her here
hers him his how i if in into is it its itself just me more most my no nor not now of off on once only or other our
ours out over own same she should so some such than that the their theirs them then there these they this those
through to too under until up very was we were what when where which while who whom why will with you your yours
et al fig figure table section sec eq e g i e use used using based also may however thus one two three four five
first second third new show shows shown paper work approach study studies results result data""".split())
TOK = re.compile(r"[a-z][a-z\-]{2,}")


def docfreq(group):
    df, tf, tot = Counter(), Counter(), 0
    for i in group:
        toks = [t for t in TOK.findall(FT[i]) if t not in STOP]
        tot += len(toks)
        tf.update(toks)
        df.update(set(toks))
    return df, tf, tot


POPWORDS = set("""agent agents agentic multi-agent llm llms language model models workflow workflows pipeline pipelines
scientific training machine learning ml task tasks tool tools system systems arxiv preprint gpt gpt- claude llama qwen
https http doi github zhang wang li liu chen yang huang zhao wu zhou xu sun""".split())
A = [i for i in IDS if is_agent(BY[i])]
W = [i for i in IDS if not is_agent(BY[i])]
dfa, tfa, na = docfreq(A)
dfw, tfw, nw = docfreq(W)


def g2(a, b, na, nb):
    e1 = na * (a + b) / (na + nb)
    e2 = nb * (a + b) / (na + nb)
    s = 0.0
    if a:
        s += a * math.log(a / e1)
    if b:
        s += b * math.log(b / e2)
    return 2 * s


key = []
for t in set(dfa) | set(dfw):
    # a term must appear in at least 10% of the studies of one side to count; words naming the populations are left
    # out, since they separate the groups by definition
    if t in POPWORDS or (dfa[t] < 0.10 * len(A) and dfw[t] < 0.10 * len(W)):
        continue
    a, b = tfa[t], tfw[t]
    side = "agent" if a / na > b / nw else "wfml"
    key.append((g2(a, b, na, nb := nw), t, side, round(100 * dfa[t] / len(A)), round(100 * dfw[t] / len(W))))
key.sort(reverse=True)
top_a = [k for k in key if k[2] == "agent"][:15]
top_w = [k for k in key if k[2] == "wfml"][:15]
OUT["keyness"] = {"agent": top_a, "wfml": top_w, "nA": len(A), "nW": len(W)}
# document frequencies of the record terms in each group (vocabulary divergence the search had to bridge)
for t in ("provenance", "lineage", "trace", "telemetry", "observability", "spans", "audit", "opentelemetry", "prov-o"):
    macro("Df" + re.sub(r"[^A-Za-z]", "", t).capitalize() + "Agent", round(100 * sum(1 for i in A if re.search(r"\b" + re.escape(t) + r"\b", FT[i])) / len(A)))
    macro("Df" + re.sub(r"[^A-Za-z]", "", t).capitalize() + "Wfml", round(100 * sum(1 for i in W if re.search(r"\b" + re.escape(t) + r"\b", FT[i])) / len(W)))

# ---------------------------------------------------------------- 3. Fisher exact tests, agent vs workflow and ML
from scipy.stats import fisher_exact, chi2  # noqa: E402
PEER = ("journal", "conference", "workshop")
FACETS = [
    ("PROV-based model", lambda r: bool(set(vals(r["model"])) & {"prov_o", "prov_export"})),
    ("Own schema", lambda r: "own_schema" in vals(r["model"])),
    ("OpenTelemetry spans only", lambda r: "otel_only" in vals(r["model"])),
    ("Records lineage", lambda r: "lineage" in vals(r["behaviors"])),
    ("Records failures", lambda r: "failure" in vals(r["behaviors"])),
    ("Records accountability", lambda r: "accountability" in vals(r["behaviors"])),
    ("Executed specification kept", lambda r: (r.get("prospective") or "").strip().lower() == "stored"),
    ("Graph database or triple store", lambda r: bool(set(vals(r["storage"])) & {"graph_db", "triple_store"})),
    ("Joint query over sources", lambda r: "joint_query" in vals(r["integration"])),
    ("Several sources, one at a time or jointly", lambda r: bool(set(vals(r["integration"])) & {"several", "joint_query"})),
    ("Integrity mechanism", lambda r: bool(vals(r["integrity"]))),
    ("Explanation from the record", lambda r: bool(vals(r["explanation"]))),
    ("Reproducibility purpose", lambda r: "reproducibility" in vals(r["purpose"])),
    ("Audit purpose", lambda r: "audit" in vals(r["purpose"])),
    ("Read during the execution", lambda r: r["timing"].strip() in ("online", "both")),
    ("Peer reviewed", lambda r: r["venue_type"].strip().lower() in PEER),
    ("Code or data published", lambda r: r["artifact"].strip().lower() == "yes"),
]
rows = []
for name, f in FACETS:
    a1 = sum(1 for i in A if f(BY[i]))
    w1 = sum(1 for i in W if f(BY[i]))
    odds, p = fisher_exact([[w1, len(W) - w1], [a1, len(A) - a1]])
    rows.append([name, a1, w1, odds, p])
# Holm adjustment over the family of tests
order = sorted(range(len(rows)), key=lambda k: rows[k][4])
m = len(rows)
adj, run = [0] * m, 0.0
for rank, k in enumerate(order):
    run = max(run, min(1.0, (m - rank) * rows[k][4]))
    adj[k] = run
for k in range(m):
    rows[k].append(adj[k])
OUT["fisher"] = {"rows": rows, "nA": len(A), "nW": len(W)}
macro("FisherN", m)
macro("FisherSig", sum(1 for r in rows if r[5] < 0.05))


def pfmt(p):
    return "$<$0.001" if p < 0.001 else f"{p:.3f}"


def pexpr(p):
    """A p-value for running text, with its relation sign."""
    return "$p<0.001$" if p < 0.001 else f"$p={p:.3f}$"


def orfmt(o):
    return "$\\infty$" if o == float("inf") else ("0" if o == 0 else f"{o:.2f}")


t = ["\\begin{tabular}{@{}lrrrr@{}}", "\\toprule",
     "Facet & Workflows and ML (\\%) & Agents (\\%) & Odds ratio & $p$ (Holm) \\\\", "\\midrule"]
for name, a1, w1, odds, p, pa in rows:
    sig = "\\textbf{" + pfmt(pa) + "}" if pa < 0.05 else pfmt(pa)
    t.append(f"{name} & {round(100 * w1 / len(W))} & {round(100 * a1 / len(A))} & {orfmt(odds)} & {sig} \\\\")
t += ["\\bottomrule", "\\end{tabular}"]
TABLES.append(("FisherTable", "\n".join(t)))
for name, a1, w1, odds, p, pa in rows:
    k = re.sub(r"[^A-Za-z]", "", name.title())
    macro("Fi" + k + "A", round(100 * a1 / len(A)))
    macro("Fi" + k + "W", round(100 * w1 / len(W)))
    macro("Fi" + k + "P", pexpr(pa))

# ---------------------------------------------------------------- 4. trends over the years (Cochran-Armitage)
YEARS = list(range(2020, 2027))


def cochran_armitage(succ, tot):
    xs = [k for k, n in enumerate(tot) if n]
    N, X = sum(tot), sum(succ)
    if N == 0 or X in (0, N):
        return 0.0, 1.0
    p = X / N
    tbar = sum(k * tot[k] for k in xs) / N
    T = sum(k * (succ[k] - tot[k] * p) for k in xs)
    V = p * (1 - p) * sum(tot[k] * (k - tbar) ** 2 for k in xs)
    z = T / math.sqrt(V) if V else 0.0
    return z, float(chi2.sf(z * z, 1))


TR = {}
for name, grp, f in (("AgentShare", IDS, lambda r: is_agent(r)),
                     ("PreprintShare", IDS, lambda r: r["venue_type"].strip().lower() not in PEER),
                     ("ProvAgent", A, lambda r: bool(set(vals(r["model"])) & {"prov_o", "prov_export"})),
                     ("IntegrityAll", IDS, lambda r: bool(vals(r["integrity"]))),
                     ("ExplanationAll", IDS, lambda r: bool(vals(r["explanation"])))):
    tot = [sum(1 for i in grp if BY[i]["year"] == str(y)) for y in YEARS]
    suc = [sum(1 for i in grp if BY[i]["year"] == str(y) and f(BY[i])) for y in YEARS]
    z, p = cochran_armitage(suc, tot)
    TR[name] = {"tot": tot, "suc": suc, "z": z, "p": p}
    macro("Tr" + name + "Z", f"{round(z, 2):.2f}")
    macro("Tr" + name + "P", pexpr(p))
OUT["trends"] = TR
# W3C PROV among agent studies, pooled before 2025 and from 2025 (the yearly test rests on single-study early years)
early = [i for i in A if int(BY[i]["year"]) <= 2024]
late = [i for i in A if int(BY[i]["year"]) >= 2025]
pe = sum(1 for i in early if set(vals(BY[i]["model"])) & {"prov_o", "prov_export"})
pl = sum(1 for i in late if set(vals(BY[i]["model"])) & {"prov_o", "prov_export"})
macro("ProvAgentEarly", pe)
macro("ProvAgentEarlyN", len(early))
macro("ProvAgentLate", pl)
macro("ProvAgentLateN", len(late))
macro("ProvAgentPoolP", pexpr(fisher_exact([[pe, len(early) - pe], [pl, len(late) - pl]])[1]))

# ---------------------------------------------------------------- 5. instances: frameworks, protocols, and tools
ALIAS = {"ag2": "AutoGen", "autogen": "AutoGen", "langgraph": "LangGraph", "langchain": "LangChain", "crewai": "CrewAI",
         "openai agents sdk": "OpenAI Agents SDK", "google adk": "Google ADK", "adk": "Google ADK",
         "claude agent sdk": "Claude Agent SDK", "smolagents": "smolagents", "llamaindex": "LlamaIndex", "metagpt": "MetaGPT",
         "chatdev": "ChatDev", "magentic-one": "Magentic-One", "magentic": "Magentic-One", "captainagent": "CaptainAgent",
         "captain-agent": "CaptainAgent", "openhands": "OpenHands", "swe-agent": "SWE-agent", "mini-swe-agent": "SWE-agent",
         "claude code": "Claude Code", "codex": "Codex", "cursor": "Cursor", "gemini cli": "Gemini CLI", "opencode": "OpenCode",
         "openclaw": "OpenClaw", "mcp": "MCP", "model context protocol": "MCP", "a2a": "A2A", "agent2agent": "A2A",
         "opentelemetry": "OpenTelemetry", "opentelemetry genai": "OpenTelemetry", "otel": "OpenTelemetry",
         "openinference": "OpenInference", "langsmith": "LangSmith", "langfuse": "Langfuse",
         "mlflow": "MLflow", "weights & biases": "Weights \\& Biases", "dvc": "DVC", "yprov4ml": "yProv4ML",
         "openlineage": "OpenLineage", "ro-crate": "RO-Crate", "prov": "W3C PROV", "prov-o": "W3C PROV",
         "prov-json": "W3C PROV", "w3c prov": "W3C PROV", "provtoolbox": "ProvToolbox", "dfanalyzer": "DfAnalyzer", "provlake": "ProvLake",
         "flowcept": "Flowcept", "noworkflow": "noWorkflow", "galaxy": "Galaxy", "nextflow": "Nextflow", "cwl": "CWL",
         "pegasus": "Pegasus", "parsl": "Parsl", "argo workflows": "Argo Workflows", "aiida": "AiiDA", "jupyter": "Jupyter",
         "airflow": "Airflow", "apache airflow": "Airflow", "kubeflow": "Kubeflow", "snakemake": "Snakemake",
         "neo4j": "Neo4j", "postgresql": "PostgreSQL", "mongodb": "MongoDB", "sigstore": "Sigstore",
         "sigstore rekor": "Sigstore", "scitt": "SCITT", "who&when": "Who\\&When", "tau-bench": "$\\tau$-bench",
         "tau2-bench": "$\\tau$-bench", "swe-bench": "SWE-bench", "appworld": "AppWorld", "trail": "TRAIL",
         "agentdojo": "AgentDojo", "webarena": "WebArena"}
CAT = {
    "Agent frameworks and SDKs": ["LangGraph", "AutoGen", "LangChain", "CrewAI", "OpenAI Agents SDK", "Google ADK",
                                  "Claude Agent SDK", "smolagents", "LlamaIndex", "MetaGPT", "ChatDev", "Magentic-One",
                                  "CaptainAgent"],
    "Coding agents": ["Claude Code", "Codex", "OpenHands", "SWE-agent", "Cursor", "Gemini CLI", "OpenCode", "OpenClaw"],
    "Protocols": ["MCP", "A2A"],
    "Tracing standards and platforms": ["OpenTelemetry", "OpenInference", "LangSmith", "Langfuse"],
    "Provenance models and tools": ["W3C PROV", "RO-Crate", "ProvToolbox", "OpenLineage", "DfAnalyzer", "ProvLake",
                                    "Flowcept", "noWorkflow", "yProv4ML"],
    "Workflow systems": ["Galaxy", "Nextflow", "CWL", "Pegasus", "Parsl", "Argo Workflows", "AiiDA", "Airflow",
                         "Kubeflow", "Snakemake", "Jupyter"],
    "Machine learning tracking": ["MLflow", "Weights \\& Biases", "DVC"],
    "Stores and ledgers": ["Neo4j", "PostgreSQL", "MongoDB", "Sigstore", "SCITT"],
    "Benchmarks and trace datasets": ["Who\\&When", "$\\tau$-bench", "SWE-bench", "AppWorld", "TRAIL", "AgentDojo", "WebArena"],
}
inst = defaultdict(set)
for i in IDS:
    for v in re.split(r"[|;,]", BY[i]["frameworks"] or ""):
        v = genresults.canon_fw(v, ALIAS)   # same normalizer as the framework shares of tools/genresults.py
        if v in ALIAS:
            inst[ALIAS[v]].add(i)
OUT["instances"] = {k: sorted(v) for k, v in inst.items()}
t = ["\\begin{longtable}{@{}>{\\raggedright\\arraybackslash}p{2.6cm}>{\\raggedright\\arraybackslash}p{2.5cm}r>{\\raggedright\\arraybackslash}p{8.2cm}@{}}",
     "\\caption{Frameworks, protocols, standards, and tools that the selected studies record or read, with the selected studies of every kind that name them. "
     "Names were normalized (for example, AG2 counts as AutoGen); a study naming several counts under each.}\\label{tab:instances}\\\\",
     "\\toprule", "Category & Instance & $n$ & Studies \\\\", "\\midrule", "\\endfirsthead",
     "\\toprule", "Category & Instance & $n$ & Studies \\\\", "\\midrule", "\\endhead"]
for cat, names in CAT.items():
    present = sorted([n for n in names if inst.get(n)], key=lambda n: -len(inst[n]))
    for k, n in enumerate(present):
        t.append(f"{cat if k == 0 else ''} & {n} & {len(inst[n])} & {stus(inst[n], 12)} \\\\")
    if present:
        t.append("\\addlinespace")
t += ["\\bottomrule", "\\end{longtable}"]
TABLES.append(("InstancesTable", "\n".join(t)))
macro("InstFrameworkStudies", len(set().union(*[inst[n] for n in CAT["Agent frameworks and SDKs"] if n in inst])))
macro("InstWorkflowStudies", len(set().union(*[inst[n] for n in CAT["Workflow systems"] if n in inst])))
macro("InstNames", sum(1 for n in inst))

# ---------------------------------------------------------------- 6. gaps named by the closest reviews (OSS Table 15)
# Each gap is quoted or paraphrased from the review's full text (research/related_secondary.md gives the verbatim quotes and
# pages); the rule says which facet values count as addressing it.
def beh(r):
    return set(vals(r["behaviors"]))


def online(r):
    return r["timing"].strip() in ("online", "both")


def prov(r):
    return bool(set(vals(r["model"])) & {"prov_o", "prov_export"})


CHALLENGES = [
    ("Links", "agentops2024", "Trace links and interactions between steps are missed (p.~11)",
     "agent studies recording handoffs, routing, or parallel branches", lambda r: is_agent(r) and bool(beh(r) & {"handoff", "routing", "parallel"})),
    ("Tamper", "tracesurvey", "Little reporting of tamper-evident or attested traces (p.~1)",
     "agent studies with an integrity mechanism", lambda r: is_agent(r) and bool(vals(r["integrity"]))),
    ("Bench", "tracesurvey", "No benchmark in their catalog evaluates the complete provenance chain (p.~1)",
     "agent studies contributing a benchmark", lambda r: is_agent(r) and "benchmark" in vals(r["contribution"])),
    ("Propagate", "tracesurvey", "Track how claims and errors propagate across agents (p.~30)",
     "agent studies recording both lineage and handoffs", lambda r: is_agent(r) and {"lineage", "handoff"} <= beh(r)),
    ("Standards", "trajsurvey2026", "Open observability standards (p.~3423)",
     "agent studies modeling the record in W3C PROV or OpenTelemetry", lambda r: is_agent(r) and bool(set(vals(r["model"])) & {"prov_o", "prov_export", "otel_only"})),
    ("Online", "trajsurvey2026", "Attribution methods that work online (p.~3423)",
     "agent studies with failure attribution read during the execution", lambda r: is_agent(r) and "failure_attribution" in vals(r["purpose"]) and online(r)),
    ("Real", "trajsurvey2026", "Benchmarks that reflect real-world conditions (p.~3423)",
     "studies with an industrial evaluation", lambda r: "industrial" in vals(r["evaluation"])),
    ("Semantic", "agentsysops2026", "Logs and traces miss semantic failures in reasoning, decisions, and agent interactions (p.~15)",
     "agent studies recording routing or computing explanations", lambda r: is_agent(r) and ("routing" in beh(r) or bool(vals(r["explanation"])))),
    ("Runtime", "govscoping2026", "Accountability is not yet a runtime-deployable mechanism (p.~5)",
     "agent studies with the accountability purpose read during the execution", lambda r: is_agent(r) and "accountability" in vals(r["purpose"]) and online(r)),
    ("Actions", "laaf2026", "Provenance must attach to actions, not only to outputs (p.~25)",
     "agent studies recording external effects and accountability", lambda r: is_agent(r) and {"effect", "accountability"} <= beh(r)),
    ("Retrofit", "perez2018", "Adding PROV capabilities to existing provenance systems (p.~536)",
     "PROV records built from spans, native events, gateways, or logs", lambda r: prov(r) and bool(set(vals(r["capture"])) & {"spans", "native_events", "gateway", "logs_post_hoc"})),
    ("Retrieval", "perez2018", "Provenance retrieval has not reached a general solution (p.~535)",
     "store-and-query contributions answering reachability", lambda r: "store_query" in vals(r["contribution"]) and bool(vals(r["reasoning"]))),
]
t = ["\\begin{tabular}{@{}>{\\raggedright\\arraybackslash}p{4.3cm}>{\\raggedright\\arraybackslash}p{4.0cm}r>{\\raggedright\\arraybackslash}p{5.6cm}@{}}",
     "\\toprule", "Gap named by a closest review & Facets taken as addressing it & $n$ & Selected studies \\\\", "\\midrule"]
chrows = []
for key, review, gap, facets, rule in sorted(CHALLENGES, key=lambda c: c[1] != "perez2018"):
    hit = [i for i in IDS if rule(BY[i])]
    chrows.append({"key": key, "review": review, "gap": gap, "n": len(hit), "ids": hit})
    t.append(f"{gap}~\\cite{{{review}}} & {facets} & {len(hit)} & {stus(hit, 5)} \\\\")
    macro("Ch" + key, len(hit))
t += ["\\bottomrule", "\\end{tabular}"]
TABLES.append(("challenges", "\n".join(t)))
OUT["challenges"] = chrows

# ---------------------------------------------------------------- 7. OpenAlex: venues, authors, countries, affiliations, citations
OA = {}
for i in IDS:
    p = E / "openalex" / f"{i}.json"
    if p.exists():
        r = json.loads(p.read_text())
        if r.get("openalex"):
            OA[i] = r
macro("OaMatched", len(OA))
macro("OaMatchedPct", round(100 * len(OA) / len(IDS)))
CONT = {}
for line in (ROOT / "tools" / "continents.tsv").read_text().splitlines():
    if line.strip() and not line.startswith("#"):
        cc, cont = line.split("\t")
        CONT[cc] = cont
CONTS = ["Asia", "Europe", "North America", "South America", "Oceania", "Africa"]

if OA:
    # countries: every affiliation country of a study counts once for that study (fractional by study)
    with_aff = [i for i in OA if any(inst_["country"] for a in OA[i]["authorships"] for inst_ in a["institutions"])]
    macro("OaAff", len(with_aff))
    macro("OaAffPct", round(100 * len(with_aff) / len(IDS)))
    # each country counts once per study, as OpenAlex counts a work once per country in the baseline
    cont_study = Counter()
    country_study = Counter()
    for i in with_aff:
        ccs = {inst_["country"] for a in OA[i]["authorships"] for inst_ in a["institutions"] if inst_["country"]}
        for cc in ccs:
            country_study[cc] += 1
            cont_study[CONT.get(cc, "Other")] += 1
    npairs = sum(cont_study.values())
    OUT["countries"] = dict(country_study)
    OUT["continents"] = dict(cont_study)
    NAMES = {"US": "the United States", "CN": "China", "DE": "Germany", "GB": "the United Kingdom", "BR": "Brazil",
             "FR": "France", "IN": "India", "CA": "Canada", "IT": "Italy", "ES": "Spain", "NL": "the Netherlands",
             "KR": "South Korea", "JP": "Japan", "AU": "Australia", "SG": "Singapore", "CH": "Switzerland", "HK": "Hong Kong"}
    top = country_study.most_common(10)
    for k, (cc, n) in enumerate(top[:5], 1):
        macro(f"CtyTop{'ABCDE'[k - 1]}", NAMES.get(cc, cc))
        macro(f"CtyTop{'ABCDE'[k - 1]}N", round(n))
    macro("CtyDistinct", len(country_study))
    for c in CONTS:
        macro("Cont" + c.replace(" ", "") + "Pct", round(100 * cont_study[c] / max(1, npairs)))
    # baseline: computer-science works by country, aggregated to continents
    bp = E / "baseline_country.json"
    if bp.exists():
        groups = json.loads(bp.read_text())["groups"]
        bc = Counter()
        for g in groups:
            cc = (g.get("key") or "").rsplit("/", 1)[-1].upper()
            bc[CONT.get(cc, "Other")] += g.get("count", 0)
        tot = sum(bc[c] for c in CONTS + ["Other"])
        OUT["baseline_continents"] = {c: bc[c] / tot for c in CONTS + ["Other"]}
        for c in CONTS:
            macro("BaseCont" + c.replace(" ", "") + "Pct", round(100 * bc[c] / tot))
    # academy and industry: a study is from industry if at least one author is affiliated with a company
    def kind(i):
        types = {inst_["type"] for a in OA[i]["authorships"] for inst_ in a["institutions"] if inst_["type"]}
        if not types:
            return None
        if "company" in types and types <= {"company"}:
            return "industry_only"
        return "with_industry" if "company" in types else "academy"
    kinds = {i: kind(i) for i in OA}
    known = [i for i in kinds if kinds[i]]
    macro("AffKnown", len(known))
    macro("AffIndustryAny", sum(1 for i in known if kinds[i] in ("industry_only", "with_industry")))
    macro("AffIndustryAnyPct", round(100 * M["AffIndustryAny"] / max(1, len(known))))
    macro("AffIndustryOnly", sum(1 for i in known if kinds[i] == "industry_only"))
    for key, grp in (("Agent", A), ("Wfml", W)):
        g = [i for i in grp if i in known]
        macro("AffIndustry" + key + "Pct", round(100 * sum(1 for i in g if kinds[i] != "academy") / max(1, len(g))))
    OUT["affiliation"] = {i: kinds[i] for i in known}
    bp = E / "baseline_insttype.json"
    if bp.exists():
        groups = json.loads(bp.read_text())["groups"]
        bt = Counter({(g.get("key") or "").rsplit("/", 1)[-1]: g.get("count", 0) for g in groups})
        # share of the works with at least one institution that have a company author (baseline_total.json)
        tot = json.loads((E / "baseline_total.json").read_text())["cs_works_with_institution"]
        OUT["baseline_insttype"] = {k: v / tot for k, v in bt.items()}
        macro("BaseCompanyPct", round(100 * bt.get("company", 0) / max(1, tot)))
    # venues with counts and h-index (Murta Table II, IST Table 3)
    src = json.loads((E / "sources.json").read_text()) if (E / "sources.json").exists() else {}
    ven = defaultdict(list)
    for i in OA:
        s = OA[i].get("source") or {}
        if s.get("id") and (s.get("type") or "") != "repository":
            ven[s["id"].rsplit("/", 1)[-1]].append(i)
    rows_v = sorted(ven.items(), key=lambda kv: (-len(kv[1]), (src.get(kv[0]) or {}).get("name", "")))
    OUT["venues"] = {k: v for k, v in rows_v}
    t = ["\\begin{tabular}{@{}>{\\raggedright\\arraybackslash}p{7.4cm}lrr>{\\raggedright\\arraybackslash}p{3.4cm}@{}}",
         "\\toprule", "Venue & Type & $h$-index & $n$ & Studies \\\\", "\\midrule"]
    cut = len(rows_v[14][1]) if len(rows_v) > 14 else 0   # the 15 venues with most studies, ties at the cut included
    for sid, ids in [kv for kv in rows_v if len(kv[1]) >= cut]:
        s = src.get(sid) or {}
        t.append(f"{tex(s.get('name') or sid)} & {tex(s.get('type') or '')} & {s.get('h_index') or '--'} & {len(ids)} & {stus(ids, 4)} \\\\")
    t += ["\\bottomrule", "\\end{tabular}"]
    TABLES.append(("VenueTable", "\n".join(t)))
    macro("VenueDistinct", len(ven))
    macro("VenueOnce", sum(1 for v in ven.values() if len(v) == 1))
    # co-authorship network (OSS Table 7, Table 8, Fig. 5)
    import networkx as nx
    G = nx.Graph()
    names, papers = {}, defaultdict(set)
    for i in OA:
        au = [a["author"] for a in OA[i]["authorships"] if a.get("author")]
        for a in OA[i]["authorships"]:
            if a.get("author"):
                names[a["author"]] = latin(a["name"])
                papers[a["author"]].add(i)
                G.add_node(a["author"])
        for x, y in combinations(sorted(set(au)), 2):
            w = G[x][y]["weight"] + 1 if G.has_edge(x, y) else 1
            G.add_edge(x, y, weight=w)
    comps = sorted(nx.connected_components(G), key=len, reverse=True)
    # research groups: the co-authorship graph of the authors with at least two selected studies
    Gr = G.subgraph([a for a in G if len(papers[a]) >= 2]).copy()
    gcomps = sorted(nx.connected_components(Gr), key=lambda c: (-len({i for a in c for i in papers[a]}), -len(c), min(c)))
    macro("SnaRepeat", Gr.number_of_nodes())
    macro("SnaGroups", sum(1 for c in gcomps if len(c) >= 2))
    macro("SnaAuthors", G.number_of_nodes())
    macro("SnaEdges", G.number_of_edges())
    macro("SnaComponents", len(comps))
    macro("SnaLargest", len(comps[0]) if comps else 0)
    macro("SnaDensity", f"{nx.density(G):.4f}")
    macro("SnaMultiAuthors", sum(1 for a in papers if len(papers[a]) >= 2))
    bc = nx.betweenness_centrality(G, normalized=True)
    try:
        ev = nx.eigenvector_centrality_numpy(G.subgraph(comps[0]))
    except Exception:
        ev = {}
    pr = nx.pagerank(G)
    _rank = sorted(papers, key=lambda a: (-len(papers[a]), -bc.get(a, 0)))
    # the twelve authors with most studies, and every author tied with the twelfth
    topp = [a for a in _rank if len(papers[a]) >= len(papers[_rank[min(11, len(_rank) - 1)]])]
    t = ["\\begin{tabular}{@{}lrrrr>{\\raggedright\\arraybackslash}p{4.6cm}@{}}", "\\toprule",
         "Author & Studies & Betweenness & PageRank & Kinds & Studies \\\\", "\\midrule"]
    for a in topp:
        ks = Counter(s for i in papers[a] for s in systems(BY[i]))
        kk = ", ".join(c for k, c in (("workflow", "W"), ("ml_pipeline", "M"), ("agent", "A")) if k in ks)
        t.append(f"{tex(names[a])} & {len(papers[a])} & {bc.get(a, 0):.4f} & {1000 * pr.get(a, 0):.2f} & {kk} & {stus(papers[a], 5)} \\\\")
    t += ["\\bottomrule", "\\end{tabular}"]
    TABLES.append(("AuthorTable", "\n".join(t)))
    # communities of authors: greedy modularity on the largest components, kept for the figure
    cl = []
    for comp in gcomps[:3]:
        H = Gr.subgraph(comp)
        cl.append({"nodes": [[a, names[a], len(papers[a]), bc.get(a, 0)] for a in H.nodes],
                   "edges": [[x, y, d["weight"]] for x, y, d in H.edges(data=True)],
                   "studies": sorted({i for a in H.nodes for i in papers[a]}),
                   "kinds": dict(Counter(s for i in {i for a in H.nodes for i in papers[a]} for s in systems(BY[i])))})
    OUT["clusters"] = cl
    # mixing between kinds of system in co-authorship: authors who published on more than one kind
    # among the recurring authors (two or more selected studies), those whose studies cover more than one kind
    multi_kind = [a for a in papers if len(papers[a]) >= 2 and len({s for i in papers[a] for s in systems(BY[i])}) >= 2]
    macro("SnaCrossKindAuthors", len(multi_kind))
    # citations among the selected studies (Murta Fig. 3) and flows between kinds of system
    oa2id = {OA[i]["openalex"]: i for i in OA}
    C = nx.DiGraph()
    C.add_nodes_from(OA)
    for i in OA:
        for ref in OA[i]["referenced_works"]:
            j = oa2id.get(ref)
            if j and j != i:
                C.add_edge(i, j)
    macro("CiteRefsKnown", sum(1 for i in OA if OA[i]["referenced_works"]))
    macro("CiteEdges", C.number_of_edges())
    macro("CiteCited", sum(1 for i in C if C.in_degree(i) > 0))
    macro("CiteIsolated", sum(1 for i in C if C.degree(i) == 0))
    flows = Counter()
    for x, y in C.edges:
        kx = "A" if is_agent(BY[x]) else "W"
        ky = "A" if is_agent(BY[y]) else "W"
        flows[kx + ky] += 1
    for k in ("AA", "AW", "WA", "WW"):
        macro("Flow" + k, flows[k])
    OUT["citeflows"] = dict(flows)
    indeg = sorted(C.nodes, key=lambda i: -C.in_degree(i))[:10]
    t = ["\\begin{tabular}{@{}lrrrl>{\\raggedright\\arraybackslash}p{5.6cm}@{}}", "\\toprule",
         "Study & Year & Cited by selected & Cited overall & Kind & Title \\\\", "\\midrule"]
    for i in indeg:
        ks = ", ".join({"agent": "agent", "workflow": "workflow", "ml_pipeline": "ML pipeline"}[k] for k in systems(BY[i]))
        t.append(f"\\stu{{{i}}} & {BY[i]['year']} & {C.in_degree(i)} & {OA[i].get('cited_by_count') or 0} & {ks} & {short(i)} \\\\")
    t += ["\\bottomrule", "\\end{tabular}"]
    TABLES.append(("CitedTable", "\n".join(t)))
    OUT["citegraph"] = {"edges": list(C.edges), "indeg": {i: C.in_degree(i) for i in C}}

# ---------------------------------------------------------------- 8. genealogy of record models and standards (OSS Fig. 19)
# Each node is a model, standard, or tool of the record; its count is the number of selected studies whose full text
# (references excluded) names it, split into agent studies (A) and workflow or ML studies (W). Edges mean "extends" or
# "builds on", from the published descriptions of each node.
GEN = [  # key, label, year, y, regex
    ("opm", "OPM", 2008, 6.6, r"\bopen provenance model\b|\bopm\b"),
    ("prov", "W3C PROV", 2013, 6.6, r"\bw3c prov\b|\bprov-dm\b|\bprov-o\b|\bprov-n\b|\bprov-json\b|\bprov ontology\b|\bprov data model\b"),
    ("noworkflow", "noWorkflow", 2014, 7.5, r"\bnoworkflow\b"),
    ("provone", "ProvONE", 2015, 5.7, r"\bprovone\b"),
    ("rocrate", "RO-Crate", 2019, 6.6, r"\bro-crate\b"),
    ("wrroc", "Workflow Run\\\\RO-Crate", 2023, 6.6, r"workflow run ro-crate|\bwrroc\b"),
    ("mlflow", "MLflow", 2018, 4.6, r"\bmlflow\b"),
    ("provml", "PROV-ML", 2019, 5.4, r"\bprov-ml\b|\bprovml\b"),
    ("openlineage", "OpenLineage", 2021, 4.6, r"\bopenlineage\b"),
    ("yprov4ml", "yProv4ML", 2024, 4.6, r"yprov4ml"),
    ("otel", "OpenTelemetry", 2019, 2.9, r"\bopentelemetry\b|\botel\b"),
    ("openinference", "OpenInference", 2023, 3.65, r"\bopeninference\b"),
    ("langsmith", "LangSmith", 2023, 2.9, r"\blangsmith\b"),
    ("langfuse", "Langfuse", 2023, 2.15, r"\blangfuse\b"),
    ("genai", "GenAI semantic\\\\conventions", 2024.3, 3.0, r"gen_?ai semantic conventions?|semantic conventions? for (?:generative ai|genai|gen ai)|\bgen_ai\.\w"),
    ("flowcept", "Flowcept", 2023, 0.6, r"\bflowcept\b"),
    ("mcp", "MCP", 2024, 1.2, r"model context protocol|\bmcp\b"),
    ("a2a", "A2A", 2025, 1.5, r"\ba2a\b|agent2agent|agent-to-agent protocol"),
    ("provagent", "PROV-AGENT", 2025, 0.4, r"\bprov-agent\b"),
]
EDGES = [("opm", "prov"), ("prov", "provone"), ("prov", "provml"), ("prov", "yprov4ml"), ("prov", "provagent"),
         ("rocrate", "wrroc"), ("otel", "genai"), ("otel", "openinference"), ("flowcept", "provagent"),
         ("mcp", "provagent"), ("mlflow", "yprov4ml")]
DASHED = [("prov", "noworkflow"), ("prov", "wrroc"), ("otel", "langfuse"), ("otel", "langsmith")]


def xyear(y):
    return (y - 2008) * 0.42 if y < 2018 else 4.2 + (y - 2018) * 1.5


gcount = {}
for key, label, year, ly, rx in GEN:
    a_ = sum(1 for i in A if re.search(rx, FT[i]))
    w_ = sum(1 for i in W if re.search(rx, FT[i]))
    gcount[key] = (a_, w_)
    macro("Gen" + re.sub(r"[^A-Za-z]", "", key.title()) + "A", a_)
    macro("Gen" + re.sub(r"[^A-Za-z]", "", key.title()) + "W", w_)
OUT["genealogy"] = gcount
t = ["\\begin{tikzpicture}[x=1cm,y=1cm,font=\\scriptsize,",
     "  g/.style={draw=black!55, rounded corners=1.5pt, fill=#1, align=center, inner sep=2pt, minimum width=1.35cm},",
     "  e/.style={-{Stealth[length=1.6mm]}, black!60}, d/.style={-{Stealth[length=1.6mm]}, black!45, densely dashed}]"]
for lab, x, y in (("Workflow\\\\provenance", -0.75, 7.55), ("Machine learning\\\\provenance", -0.75, 4.6),
                 ("Tracing and\\\\telemetry", -0.75, 2.9), ("Agent protocols\\\\and provenance", -0.75, 0.9)):
    t.append(f"\\node[anchor=west, align=left, fill=white, inner sep=1pt, text=black!60, font=\\scriptsize\\itshape] at ({x},{y}) {{{lab}}};")
for y in (5.2, 4.0, 1.85):
    t.append(f"\\draw[black!20, densely dashed] (-0.8,{y}) -- (16.0,{y});")
for yr in (2008, 2013, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025, 2026):
    t.append(f"\\draw[black!12] ({xyear(yr):.2f},-0.2) -- ({xyear(yr):.2f},8.0); \\node[text=black!50] at ({xyear(yr):.2f},-0.45) {{{yr}}};")
def fill(y):
    return "blue!8" if y >= 5.2 else "orange!10" if y >= 4.0 else "green!8" if y >= 1.85 else "teal!10"


for key, label, year, ly, rx in GEN:
    a_, w_ = gcount[key]
    bold = "\\\\".join("\\textbf{" + part + "}" for part in label.split("\\\\"))
    t.append(f"\\node[g={fill(ly)}] ({key}) at ({xyear(year):.2f},{ly}) {{{bold}\\\\W {w_} $\\cdot$ A {a_}}};")
for x, y in EDGES:
    t.append(f"\\draw[e] ({x}) -- ({y});")
for x, y in DASHED:
    t.append(f"\\draw[d] ({x}) -- ({y});")
t.append("\\end{tikzpicture}")
TABLES.append(("genealogy", "\n".join(t)))

# ---------------------------------------------------------------- 9. one example study per capture path (OSS Fig. 10)
def qa(r):
    return sum(float(r.get(f"qa{k}") or 0) for k in range(1, 6))


CAPEX = {}
for cap in ("spans", "native_events", "gateway", "capture_library", "declared", "logs_post_hoc", "protocol_messages"):
    pool = [i for i in IDS if vals(BY[i]["capture"]) == [cap]]
    pool.sort(key=lambda i: (BY[i]["venue_type"].strip().lower() not in PEER, not is_agent(BY[i]) if cap != "declared" else False,
                             -qa(BY[i]), -int(BY[i]["year"])))
    CAPEX[cap] = pool[0] if pool else ""
    macro("CapEx" + "".join(w.title() for w in cap.split("_")), CAPEX[cap])
OUT["capture_examples"] = CAPEX

# ---------------------------------------------------------------- write
E.mkdir(exist_ok=True)
(E / "m12.json").write_text(json.dumps(OUT, default=list))
with open(ROOT / "gen" / "gen-m12.tex", "w") as f:
    f.write("% generated by tools/mapdata.py (rule M12); do not edit\n")
    for k, v in M.items():
        # counts of the network and citation flows are printed with thousands separators, as the other counts
        if isinstance(v, int) and v >= 1000 and (k.startswith("Sna") or k.startswith("Flow") or k.startswith("Cite")):
            v = f"{v:,}"
        f.write(f"\\newcommand{{\\{k}}}{{{v}}}\n")

for name, body in TABLES:
    slug = re.sub(r"Table$", "", name).lower()
    (ROOT / "gen" / f"gen-m12-{slug}.tex").write_text("% generated by tools/mapdata.py; do not edit\n" + body + "\n")
print(json.dumps(M, indent=0))
