"""Figures added under rule M12 (26/11/2026), matched to the OSS-ecosystems mapping (Franco-Bedoya et al., IST
2017): how studies name the record (their Fig. 7), co-authorship clusters (Fig. 5), continents and affiliations against
a baseline (Figs. 15, 16, 18), citations among the selected studies and between kinds of system (Costa and Murta,
Fig. 3), trends with tests (Fig. 14), and the vocabulary of agent and workflow studies (Table 12).
Reads research/search/enrich/m12.json from tools/mapdata.py. Run with the project venv after mapdata.py."""
import csv, json, math
from collections import Counter
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import networkx as nx

import decimal as _dec
def round(x, n=None):  # half-up rounding, as the paper reports numbers (Python's round rounds 12.5 down to 12)
    v = _dec.Decimal(str(float(x)))
    if n is None:
        return int(v.quantize(_dec.Decimal(1), rounding=_dec.ROUND_HALF_UP))
    return float(v.quantize(_dec.Decimal(1).scaleb(-n), rounding=_dec.ROUND_HALF_UP))

ROOT = Path(__file__).resolve().parent.parent
E = ROOT / "research" / "search" / "enrich"
D = json.loads((E / "m12.json").read_text())
R = {r["id"]: r for r in csv.DictReader(open(ROOT / "research/search/extraction.tsv"), delimiter="\t", quoting=csv.QUOTE_NONE)}
INK, MUTED, GRID = "#0b0b0b", "#52514e", "#e4e3df"
SYS = [("workflow", "Workflows", "#2a78d6"), ("ml_pipeline", "ML pipelines", "#eb6834"), ("agent", "Agents", "#1baf7a")]
COL = {k: c for k, _, c in SYS}
plt.rcParams.update({"font.size": 8, "axes.edgecolor": MUTED, "xtick.color": MUTED, "ytick.color": MUTED,
                     "axes.labelcolor": INK, "pdf.fonttype": 42})


def systems(r):
    v = [x.strip() for x in (r.get("system_type") or "").split("|") if x.strip()]
    return v or ["agent"]


def clean(ax):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)


def save(fig, name):
    fig.savefig(ROOT / "gen" / name, bbox_inches="tight")
    plt.close(fig)


# 1. how studies name the record: donut per kind of system (OSS Fig. 7)
FAM = [("prov", "Provenance", "#2a78d6"), ("lineage", "Lineage", "#7fb0ea"), ("trace", "Traces, telemetry,\nobservability", "#1baf7a"),
       ("audit", "Audit trails and logs", "#eb6834"), ("exec", "Execution records", "#8a6fd1"), ("none", "None", "#cfcdc7")]
fig, axes = plt.subplots(1, 3, figsize=(6.4, 2.35))
for ax, (key, label, _) in zip(axes, SYS):
    ids = [i for i in R if key in systems(R[i])]
    c = Counter(D["naming"][i]["dominant"] for i in ids)
    vals = [c[f] for f, _, _ in FAM]
    ax.pie(vals, colors=[col for _, _, col in FAM], startangle=90, counterclock=False,
           wedgeprops={"width": 0.36, "edgecolor": "white", "linewidth": 1})
    top = max(FAM, key=lambda f: c[f[0]])
    ax.text(0, 0.08, f"{round(100 * c[top[0]] / len(ids))}%", ha="center", va="center", fontsize=10, color=INK, weight="bold")
    ax.text(0, -0.22, top[1].split(",")[0].replace("\n", " "), ha="center", va="center", fontsize=6.5, color=MUTED)
    ax.set_title(f"{label} ($n$={len(ids)})", fontsize=8, color=INK)
handles = [plt.Rectangle((0, 0), 1, 1, color=col) for f, _, col in FAM if f != "none"]
fig.legend(handles, [l.replace("\n", " ") for f, l, _ in FAM if f != "none"], loc="lower center", ncol=5, frameon=False,
           fontsize=6.8, bbox_to_anchor=(0.5, -0.06))
save(fig, "fig-naming.pdf")

# 2. co-authorship: the three largest components (OSS Fig. 5)
cl = D.get("clusters", [])
if cl:
    fig, axes = plt.subplots(1, len(cl), figsize=(6.6, 2.5), gridspec_kw={"width_ratios": [max(3, len(c["nodes"]) ** 0.5) for c in cl]})
    for ax, c in zip(axes if len(cl) > 1 else [axes], cl):
        G = nx.Graph()
        for a, name, n, bc in c["nodes"]:
            G.add_node(a, name=name, n=n, bc=bc)
        for x, y, w in c["edges"]:
            G.add_edge(x, y, weight=w)
        pos = nx.spring_layout(G, seed=7, k=2.2 / math.sqrt(max(1, G.number_of_nodes())), iterations=300, weight="weight")
        kinds = c["kinds"]
        dom = max(kinds, key=kinds.get)
        nx.draw_networkx_edges(G, pos, ax=ax, width=[0.3 + 0.5 * d["weight"] for _, _, d in G.edges(data=True)], edge_color="#b9b7b1")
        nx.draw_networkx_nodes(G, pos, ax=ax, node_size=[6 + 22 * G.nodes[v]["n"] for v in G], node_color=COL[dom], linewidths=0)
        lead = sorted(G.nodes, key=lambda v: (-G.nodes[v]["n"], -G.nodes[v]["bc"]))[:4]
        placed = []
        for v in lead:
            x, y = pos[v]
            # move a label away from the labels already placed
            for dx, dy, ha in ((0, 0.09, "center"), (0.08, -0.12, "left"), (-0.08, -0.12, "right"), (0.1, 0.1, "left"),
                               (-0.1, 0.1, "right"), (0, -0.16, "center")):
                if all(abs(x + dx - px) > 0.22 or abs(y + dy - py) > 0.07 for px, py in placed):
                    break
            placed.append((x + dx, y + dy))
            ax.text(x + dx, y + dy, G.nodes[v]["name"].split()[-1], fontsize=6.2, ha=ha, color=INK,
                    bbox=dict(boxstyle="round,pad=0.1", fc="white", ec="none", alpha=0.8))
        ks = ", ".join(f"{dict((k, l) for k, l, _ in SYS)[k]} {n}" for k, n in sorted(kinds.items(), key=lambda kv: -kv[1]))
        ax.set_title(f"{G.number_of_nodes()} recurring authors\n{len(c['studies'])} studies\n({ks})", fontsize=6.8, color=INK)
        ax.axis("off")
    save(fig, "fig-coauthor.pdf")

# 3. continents against computer-science output, and affiliation (OSS Figs. 15, 16, 18)
CONTS = ["Asia", "Europe", "North America", "South America", "Oceania", "Africa"]
CC = ["#2a78d6", "#7fb0ea", "#1baf7a", "#eb6834", "#c9a227", "#8a6fd1"]
if "continents" in D:
    tot = sum(D["continents"].get(c, 0) for c in CONTS) or 1
    ours = [D["continents"].get(c, 0) / tot for c in CONTS]
    bt = sum(D["baseline_continents"].get(c, 0) for c in CONTS) or 1
    base = [D["baseline_continents"].get(c, 0) / bt for c in CONTS]
    aff = D.get("affiliation", {})

    def share(ids):
        ids = [i for i in ids if i in aff]
        return (sum(1 for i in ids if aff[i] == "academy") / max(1, len(ids)), len(ids))
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(6.2, 2.9), gridspec_kw={"height_ratios": [2, 3]})
    for row, (lab, v) in enumerate((("Computer science,\nOpenAlex 2020-2026", base), ("This map", ours))):
        left = 0
        for c, x, col in zip(CONTS, v, CC):
            a1.barh(row, x, left=left, color=col, height=0.6, edgecolor="white")
            if x > 0.05:
                a1.text(left + x / 2, row, f"{round(100 * x)}%", ha="center", va="center", fontsize=6.5, color="white")
            left += x
    a1.set_yticks([0, 1], ["Computer science,\nOpenAlex 2020-2026", "This map"])
    a1.set_xlim(0, 1)
    a1.set_xticks([])
    a1.legend([plt.Rectangle((0, 0), 1, 1, color=c) for c in CC], CONTS, ncol=6, frameon=False, fontsize=6.3,
              loc="lower center", bbox_to_anchor=(0.5, 1.0))
    clean(a1)
    a1.spines["bottom"].set_visible(False)
    rows = [("Computer science,\nOpenAlex 2020-2026", 1 - D.get("baseline_insttype", {}).get("company", 0), None),
            ("This map", *share(list(R))),
            ("Workflow and ML studies", *share([i for i in R if "agent" not in systems(R[i])])),
            ("Agent studies", *share([i for i in R if "agent" in systems(R[i])]))]
    for k, (lab, ac, n) in enumerate(rows):
        a2.barh(k, ac, color="#2a78d6", height=0.6, edgecolor="white")
        a2.barh(k, 1 - ac, left=ac, color="#eb6834", height=0.6, edgecolor="white")
        a2.text(ac / 2, k, f"{round(100 * ac)}%", ha="center", va="center", fontsize=6.5, color="white")
        a2.text(ac + (1 - ac) / 2, k, f"{round(100 * (1 - ac))}%", ha="center", va="center", fontsize=6.5, color="white")
    a2.set_yticks(range(len(rows)), [r[0] for r in rows])
    a2.set_xlim(0, 1)
    a2.set_xticks([0, 0.25, 0.5, 0.75, 1], ["0", "25", "50", "75", "100%"])
    a2.legend([plt.Rectangle((0, 0), 1, 1, color=c) for c in ("#2a78d6", "#eb6834")],
              ["Only academic or public institutions", "At least one company author"], ncol=2, frameon=False,
              fontsize=6.3, loc="lower center", bbox_to_anchor=(0.5, 1.0))
    clean(a2)
    fig.tight_layout(h_pad=1.6)
    save(fig, "fig-affiliation.pdf")

# 4. citations among the selected studies and between kinds of system (Costa and Murta Fig. 3)
if "citegraph" in D:
    G = nx.DiGraph()
    G.add_nodes_from(R)
    G.add_edges_from(D["citegraph"]["edges"])
    H = G.subgraph([v for v in G if G.degree(v) > 0]).to_undirected()
    comp = max(nx.connected_components(H), key=len)
    H = H.subgraph(comp)
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(6.6, 3.0), gridspec_kw={"width_ratios": [2.3, 1]})
    pos = nx.spring_layout(H, seed=3, k=0.5 / math.sqrt(H.number_of_nodes()), iterations=300)
    col = ["#1baf7a" if "agent" in systems(R[v]) else ("#eb6834" if "ml_pipeline" in systems(R[v]) and "workflow" not in systems(R[v]) else "#2a78d6") for v in H]
    nx.draw_networkx_edges(H, pos, ax=a1, width=0.25, edge_color="#c9c7c1", alpha=0.7)
    nx.draw_networkx_nodes(H, pos, ax=a1, node_size=[4 + 1.4 * G.in_degree(v) for v in H], node_color=col, linewidths=0)
    a1.set_title(f"Largest connected part: {H.number_of_nodes()} studies", fontsize=7.5, color=INK)
    a1.axis("off")
    a1.legend([plt.Line2D([], [], marker="o", ls="", color=c) for c in ("#1baf7a", "#2a78d6", "#eb6834")],
              ["Agents", "Workflows", "ML pipelines"], frameon=False, fontsize=6.5, loc="lower left")
    f = D["citeflows"]
    mat = [[f.get("AA", 0), f.get("AW", 0)], [f.get("WA", 0), f.get("WW", 0)]]
    a2.imshow([[math.log1p(x) for x in r] for r in mat], cmap="Greens")
    for y in range(2):
        for x in range(2):
            a2.text(x, y, mat[y][x], ha="center", va="center", fontsize=9, color="white" if mat[y][x] > 100 else INK)
    a2.set_xticks([0, 1], ["Agent", "Workflow\nor ML"])
    a2.set_yticks([0, 1], ["Agent", "Workflow\nor ML"])
    a2.set_xlabel("Cited study")
    a2.set_ylabel("Citing study")
    a2.set_title("Citations between kinds", fontsize=7.5, color=INK)
    save(fig, "fig-citations.pdf")

# 5. trends with Cochran-Armitage tests (OSS Fig. 14)
if "trends" in D:
    yrs = list(range(2020, 2027))
    fig, ax = plt.subplots(figsize=(5.6, 2.3))
    for name, label, c in (("AgentShare", "Agent studies among all", "#1baf7a"),
                           ("PreprintShare", "Preprints among all", "#52514e"),
                           ("ExplanationAll", "Explanations among all", "#eb6834")):
        t = D["trends"][name]
        # years with fewer than five studies in the denominator are not plotted (the test uses every year)
        ys = [s / n if n >= 5 else float("nan") for s, n in zip(t["suc"], t["tot"])]
        p = t["p"]
        ax.plot(yrs, ys, marker="o", ms=3, color=c, lw=1.3,
                label=f"{label} ($z$={round(t['z'], 2):.2f}, $p${'<0.001' if p < 0.001 else '=' + format(p, '.3f')})")
    ax.set_ylim(0, 1.02)
    ax.set_yticks([0, 0.25, 0.5, 0.75, 1], ["0", "25", "50", "75", "100%"])
    ax.grid(axis="y", color=GRID, lw=0.6)
    ax.legend(frameon=False, fontsize=6.3, loc="center left", bbox_to_anchor=(1.0, 0.5))
    clean(ax)
    save(fig, "fig-trends.pdf")

# 6. vocabulary: terms over-used by each group, log-likelihood keyness (OSS Table 12)
if "keyness" in D:
    k = D["keyness"]
    a = k["agent"][:12]
    w = k["wfml"][:12]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(6.4, 2.8))
    for ax, rows, c, title in ((a1, w, "#2a78d6", f"Workflow and ML studies ($n$={k['nW']})"),
                               (a2, a, "#1baf7a", f"Agent studies ($n$={k['nA']})")):
        rows = rows[::-1]
        ax.barh(range(len(rows)), [r[0] for r in rows], color=c, height=0.65)
        ax.set_yticks(range(len(rows)), [r[1] for r in rows], fontsize=6.8)
        ax.set_title(title, fontsize=7.5, color=INK)
        ax.set_xlabel("Keyness ($G^2$)", fontsize=7)
        ax.grid(axis="x", color=GRID, lw=0.6)
        clean(ax)
    fig.tight_layout(w_pad=2)
    save(fig, "fig-keyness.pdf")
print("figures written")
