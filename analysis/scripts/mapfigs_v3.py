"""Figures added for the mapping-study revision of 20/11/2026 (rule M7): included studies per year by kind of
system, quality-assessment answers per question, and the share of studies of each kind of system that record each
behavior. Reads research/search/extraction.tsv (the selected studies). Run with the project .venv."""
import csv
from collections import Counter
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent.parent
R = list(csv.DictReader(open(ROOT / "research/search/extraction.tsv"), delimiter="\t", quoting=csv.QUOTE_NONE))
INK, MUTED, GRID = "#0b0b0b", "#52514e", "#e4e3df"
SYS = [("workflow", "Workflows", "#2a78d6"), ("ml_pipeline", "ML pipelines", "#eb6834"), ("agent", "Agents", "#1baf7a")]
plt.rcParams.update({"font.size": 8, "axes.edgecolor": MUTED, "xtick.color": MUTED, "ytick.color": MUTED})


def vals(c):
    return [v.strip().lower() for v in (c or "").split("|") if v.strip() and v.strip().lower() not in ("none", "n/a")]


def systems(r):
    return vals(r.get("system_type")) or ["agent"]


def clean(ax):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)


# 1. studies per year by kind of system (a study can concern more than one kind; stacked counts are study-system pairs)
years = [str(y) for y in range(2020, 2027)]
cnt = Counter((r["year"], s) for r in R for s in systems(r))
fig, ax = plt.subplots(figsize=(5.6, 2.5))
bottom = [0] * len(years)
for key, label, col in SYS:
    h = [cnt[(y, key)] for y in years]
    ax.bar(years, h, bottom=bottom, color=col, width=0.62, label=label, edgecolor="white", linewidth=1.2)
    bottom = [b + x for b, x in zip(bottom, h)]
for i, b in enumerate(bottom):
    ax.text(i, b + 2, str(b), ha="center", va="bottom", color=INK)
ax.set_ylim(0, max(bottom) * 1.15)
ax.set_ylabel("Study-system pairs", color=MUTED)
ax.legend(frameon=False, loc="upper left")
clean(ax)
fig.tight_layout()
fig.savefig(ROOT / "gen" / "fig-years.pdf")
plt.close(fig)

# 2. quality assessment: answers per question
QS = [("qa1", "QA1 aim and problem stated"), ("qa2", "QA2 record precise enough to reimplement"),
      ("qa3", "QA3 evaluated on real executions"), ("qa4", "QA4 limitations discussed"), ("qa5", "QA5 code or data published")]
ANS = [("1", "Yes", "#184f95"), ("0.5", "Partly", "#5598e7"), ("0", "No", "#b7d3f6")]
fig, ax = plt.subplots(figsize=(5.6, 2.1))
for i, (q, lab) in enumerate(reversed(QS)):
    c = Counter(str(float(r.get(q) or 0)).replace(".0", "") for r in R)
    left = 0
    for a, al, col in ANS:
        n = c[a]
        ax.barh(i, n, left=left, color=col, height=0.62, edgecolor="white", linewidth=1.2, label=al if i == 0 else None)
        if n >= 18:
            ax.text(left + n / 2, i, str(n), ha="center", va="center", color="white" if a != "0" else INK)
        left += n
ax.set_yticks(range(len(QS)), [lab for _, lab in reversed(QS)])
ax.set_xlabel("Selected studies", color=MUTED)
ax.set_xlim(0, len(R))
ax.legend(frameon=False, ncol=3, loc="lower center", bbox_to_anchor=(0.4, 1.0))
clean(ax)
fig.tight_layout()
fig.savefig(ROOT / "gen" / "fig-qa.pdf")
plt.close(fig)

# 3. share of the studies of each kind of system that record each behavior
# rows in the order and with the names of Figure 9 (selected studies by recorded behavior): most frequent first
BEH = [("calls", "Model and tool calls"), ("lineage", "Lineage"), ("failure", "Failures"), ("check_approval", "Checks or approvals"),
       ("accountability", "Accountability"), ("effect", "External effects"), ("handoff", "Handoffs"),
       ("memory", "Memory"), ("loop_retry", "Loops and retries"), ("parallel", "Parallel branches"), ("routing", "Routing decisions")]
BEH.sort(key=lambda bl: -sum(1 for r in R if bl[0] in vals(r.get("behaviors"))))
BEH = [(b, lab.lower()) for b, lab in BEH]   # lower case, as the labels of Figure 9
n_sys = Counter(s for r in R for s in systems(r))
grid = [[100 * sum(1 for r in R if k in systems(r) and b in vals(r.get("behaviors"))) / max(1, n_sys[k])
         for k, _, _ in SYS] for b, _ in BEH]
fig, ax = plt.subplots(figsize=(4.4, 3.4))
im = ax.imshow(grid, cmap=matplotlib.colors.LinearSegmentedColormap.from_list("b", ["#f4f8fd", "#cde2fb", "#6da7ec", "#256abf", "#0d366b"]),
               vmin=0, vmax=100, aspect="auto")
for i, row in enumerate(grid):
    for j, v in enumerate(row):
        ax.text(j, i, f"{v:.0f}", ha="center", va="center", color="white" if v >= 55 else INK)
ax.set_xticks(range(3), [lab.replace(" ", "\n") + f"\n(n={n_sys[k]})" for k, lab, _ in SYS])
ax.set_yticks(range(len(BEH)), [lab for _, lab in BEH])
ax.tick_params(length=0)
for s in ax.spines.values():
    s.set_visible(False)
ax.set_xticks([x - 0.5 for x in range(1, 3)], minor=True)
ax.set_yticks([y - 0.5 for y in range(1, len(BEH))], minor=True)
ax.grid(which="minor", color="white", linewidth=2)
cb = fig.colorbar(im, ax=ax, fraction=0.05, pad=0.03)
cb.set_label("% of the studies of the kind", color=MUTED)
cb.outline.set_visible(False)
fig.tight_layout()
fig.savefig(ROOT / "gen" / "fig-heat-behaviors.pdf")
plt.close(fig)
print(n_sys)
