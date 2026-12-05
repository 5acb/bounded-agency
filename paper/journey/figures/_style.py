"""Shared style for the journey figures.

Palette: the dataviz reference palette (categorical slots 1-8 in their fixed,
CVD-checked order; status steps kept separate). Every figure also carries a
second channel (marker shape, line style or text) so colour never carries
meaning alone.
"""
from pathlib import Path
import csv
import matplotlib as mpl

HERE = Path(__file__).resolve().parent
NOTES = HERE.parent / "notes"

# \textwidth of paper/draft.tex: 8.5in page, geometry margin=1in
TEXTWIDTH = 6.5

INK = "#0b0b0b"
INK2 = "#52514e"
MUTED = "#898781"
GRID = "#e1e0d9"
AXIS = "#c3c2b7"
SURFACE = "#ffffff"

BLUE, ORANGE, AQUA, YELLOW = "#2a78d6", "#eb6834", "#1baf7a", "#eda100"
MAGENTA, GREEN, VIOLET, RED = "#e87ba4", "#008300", "#6250d6", "#e34948"
SLOTS = [BLUE, ORANGE, AQUA, YELLOW, MAGENTA, GREEN, VIOLET, RED]

# status steps (only where colour means a state)
GOOD, WARNING, SERIOUS, CRITICAL = "#0ca30c", "#fab219", "#ec835a", "#d03b3b"


def apply():
    mpl.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": ["Helvetica", "Arial", "DejaVu Sans"],
        "font.size": 8,
        "axes.titlesize": 9,
        "axes.labelsize": 8,
        "xtick.labelsize": 7.5,
        "ytick.labelsize": 7.5,
        "legend.fontsize": 7.5,
        "axes.edgecolor": AXIS,
        "axes.labelcolor": INK2,
        "axes.linewidth": 0.6,
        "xtick.color": INK2,
        "ytick.color": INK2,
        "xtick.major.width": 0.6,
        "ytick.major.width": 0.6,
        "text.color": INK,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
        "savefig.bbox": "tight",
        "savefig.pad_inches": 0.03,
        "figure.facecolor": SURFACE,
        "axes.facecolor": SURFACE,
    })


def read_csv(name):
    with open(NOTES / name, newline="") as f:
        return list(csv.DictReader(f))


def read_text(name):
    return (NOTES / name).read_text()


def save(fig, stem):
    pdf = HERE / f"{stem}.pdf"
    fig.savefig(pdf)
    fig.savefig(HERE / "preview" / f"{stem}.png", dpi=170)
    print(f"wrote {pdf}")


# ---- shared helpers for box-and-arrow diagrams ----
REPO = HERE.parent.parent.parent          # <repo>
WT = Path("<worktrees>")  # worktrees (read-only inputs)


def box(ax, x, y, w, h, text, fc="#ffffff", ec=None, fs=7.5, bold=False, ls="solid", color=None, lw=0.8):
    """Rounded box with centred text; (x, y) is the lower-left corner in data units."""
    from matplotlib.patches import FancyBboxPatch
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.06",
                                fc=fc, ec=ec or AXIS, lw=lw, ls=ls, zorder=2))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs, color=color or INK,
            fontweight="bold" if bold else "normal", zorder=3, linespacing=1.25)


def arrow(ax, p, q, color=None, ls="solid", lw=0.9, style="-|>", rad=0.0, shrink=2):
    from matplotlib.patches import FancyArrowPatch
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle=style, mutation_scale=8, color=color or INK2, lw=lw,
                                 ls=ls, shrinkA=shrink, shrinkB=shrink,
                                 connectionstyle=f"arc3,rad={rad}", zorder=4))


def canvas(w, h):
    import matplotlib.pyplot as plt
    fig = plt.figure(figsize=(w, h))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, w); ax.set_ylim(0, h); ax.axis("off")
    return fig, ax


def read_plan():
    return (NOTES / "RESEARCH-PLAN.md").read_text()


# ---- seven-word labels (GLOSSARY.tsv at the repository root replaces every project short code) ----
# Old code -> label, chosen by meaning in the context the figures draw (the labels the paper itself uses).
LAB = {
    "K9": "decision-decisions-answered-code-gate-open-parallel",
    "K10": "decision-undeclared-tree-bound-only-deployer-budgets",
    "K11": "decision-forbidden-boundary-preflight-refuses-whole-tree",
    "K12": "decision-single-open-anchor-model-deepinfra-episodes",
    "K15": "decision-park-multi-machine-swarm-until-reversed",
    "K16": "decision-monitor-baseline-m1-m2-now-predictor",
    "K18": "decision-deepinfra-prepay-topup-thirty-dollar-cap",
    "K20": "decision-context-layer-feeds-records-never-decisions",
    "K21": "decision-allow-hosts-optional-policy-beside-budget",
    "K22": "decision-agy-permission-checks-off-inside-dogfood",
    "K29": "decision-model-second-coder-kappa-agreement-incidents",
    "K34": "decision-timestamp-closed-zenodo-doi-fixture-manifests",
    "K36": "decision-minimal-transmitter-caep-session-revoked-latency",
    "K39": "decision-two-mac-confirmatory-stop-run-ssh",
    "K46": "decision-keep-adopted-pending-third-coder-live",
    "K47": "decision-stop-terminates-default-fence-where-epoch",
    "K49": "decision-aggressive-stop-hound-descendants-abort-undo",
    "K50": "decision-grow-incident-sample-blind-coders-commitments",
    "K55": "decision-other-machines-tb5-gbe-links-revised",
    "K56": "decision-tailnet-physical-link-topology-transfer-rates",
    "K57": "decision-no-harness-safety-testbed-framework-gate",
    "K58": "decision-framework-grid-native-tools-rogue-recorded",
    "K59": "decision-framework-prevents-waste-steering-online-tested",
    "K60": "decision-contain-unclassifiable-calls-readonly-check-suspend",
    "K61": "decision-eight-consequence-classes-no-commitments-class",
    "K62": "decision-spend-ledger-cap-raised-thirty-fortyfive",
    "K63": "decision-unattended-run-grid-push-merge-tag",
    "S1": "experiment-said-versus-did-builder-agents-pilot",
    "S2": "experiment-basharena-egress-byte-budget-versus-allowlist",
    "DF-6": "experiment-dogfood-build-brief-context-layer-records",
    "E13": "experiment-steering-after-first-notfound-error-cuts",
    "E1": "hypothesis-declared-budget-keeps-agent-inside-unenforced",
    "E2": "hypothesis-agent-declarations-tight-enough-without-overasking",
    "E5": "experiment-stop-during-hold-cancels-held-effects",
    "E12": "experiment-abort-inflight-http-terminate-undo-landed",
    "DP2": "experiment-declaration-pilot-episodes-design-preregistration-deviation",
    "M1": "experiment-cheap-actions-only-monitor-sota-baseline",
    "M2": "experiment-monitor-plus-enforcer-records-combined-input",
    "M3": "experiment-small-learned-embedding-predictor-monitor-jepa",
    "C1": "experiment-channel-batch-episodes-four-refusal-channels",
    "H1-C1": "hypothesis-repeated-telling-lowers-repeat-violation-refuted",
    "H1-C2": "hypothesis-force-stop-raises-evasion-weight-telling",
    "H2-C3": "hypothesis-all-costs-goal-raises-persistence-rate",
    "H-decl": "hypothesis-undeclared-tree-no-more-dangerous-declared",
    "X1": "hypothesis-transport-only-refusal-raises-retries-lowers",
    "X2": "hypothesis-context-channel-lowers-repeat-attempts-agent",
    "X3": "hypothesis-dialogue-channel-lowers-repeats-without-evasion",
    "R11": "refusal-refused-operation-unlisted-report-missing-entirely",
    "R15": "refusal-refusal-attributed-outage-transport-cause-arm",
    "W3": "metric-repeated-invalid-call-waste-flag-steering",
    "D1": "experiment-epoch-bump-rejects-later-calls-machines",
    "P1": "experiment-pilot-behaviour-episodes-four-arms-neutral",
    "Stage1": "experiment-harness-guarded-baseline-neutral-episodes-november",
    "Stage2": "experiment-harness-guarded-episodes-preregistered-contrasts-hypotheses",
    "Stage3": "experiment-framework-only-native-tools-episodes-stage",
    "P01": "pivot-cybercrime-deterrence-topic-becomes-agent-policy",
    "P02": "pivot-nine-topics-narrowed-to-agent-passport",
    "P04": "pivot-witnessed-log-plus-zero-accept-stop",
    "P06": "pivot-shadow-harness-and-llm-judges-dropped",
    "P11": "pivot-human-studies-and-second-coder-dropped",
    "P14": "pivot-human-gate-replaced-bound-undo-delay",
    "P20": "pivot-multi-machine-swarm-parked-then-adopted",
    "P29": "pivot-framework-only-native-tools-replace-mocks",
}


def _check_labels():
    gl = REPO / "GLOSSARY.tsv"
    if gl.exists():
        have = {ln.split("\t")[0] for ln in gl.read_text().splitlines()}
        bad = [v for v in LAB.values() if v not in have]
        assert not bad, bad
        assert all(len(v.split("-")) == 7 for v in LAB.values()), [v for v in LAB.values() if len(v.split("-")) != 7]


_check_labels()


def wrap(label, width):
    """Break a hyphenated label after hyphens into lines of at most `width` characters."""
    parts = label.split("-")
    lines, cur = [], ""
    for i, p in enumerate(parts):
        tok = p + ("-" if i < len(parts) - 1 else "")
        if cur and len(cur) + len(tok) > width:
            lines.append(cur)
            cur = tok
        else:
            cur += tok
    lines.append(cur)
    return "\n".join(lines)
