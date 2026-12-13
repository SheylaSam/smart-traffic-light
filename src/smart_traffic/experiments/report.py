"""Experiment 2 report: hypothesis checks (plan section 4), Markdown tables and three figures."""
from pathlib import Path
from math import ceil
from statistics import fmean
import json

INK, MUTED, GRID, SURFACE = "#0b0b0b", "#52514e", "#dcdbd6", "#fcfcfb"
REFERENCE, VARIANT, HIGHLIGHT = "#9a9993", "#2a78d6", "#eb6834"
CURVE_COLORS = {"L1": "#9a9993", "A": "#2a78d6", "D": "#eb6834", "W": "#1baf7a"}
REFERENCES = {"tagesplan": "Tagesplan", "bester_plan": "Bester Plan je Szenario", "faustregel": "Faustregel"}
# categorical slots 1–6 of the reference palette (validated); marker shape as secondary encoding
VARIANT_STYLE = {"L1": ("#2a78d6", "o"), "A": ("#1baf7a", "D"), "W": ("#eda100", "^"),
                 "F2": ("#e87ba4", "v"), "F10": ("#eb6834", "P"), "D": ("#6250d6", "X")}
RUSH = {"rushhour_ns": "ow", "rushhour_ow": "ns"}  # scenario -> its side road (Nebenstrasse)
LABELS = {"normal": "Normaler Verkehr", "rushhour_ns": "Rushhour Nord–Süd", "rushhour_ow": "Rushhour Ost–West"}


def _de(value: float, digits: int = 1) -> str:
    return f"{value:.{digits}f}".replace(".", ",")


def run_values(summary: dict, scenario: str, variant: str, runs, key: str) -> list[float]:
    return [summary[scenario][f"{variant}_run{s}"][key] for s in runs]


def side_road_max(summary: dict, scenario: str, variant: str, runs) -> list[float]:
    return run_values(summary, scenario, variant, runs, f"max_wait_{RUSH[scenario]}")


def beats(summary: dict, scenario: str, variant: str, runs, other: str) -> int:
    """How many runs have a lower mean wait than `other` (a reference or a variant's mean over its runs)."""
    if other in summary[scenario]:
        target = summary[scenario][other]["mean_wait"]
        return sum(w < target for w in run_values(summary, scenario, variant, runs, "mean_wait"))
    raise KeyError(other)


def tail_range(curves: dict[int, list[tuple[int, float]]], episodes: int) -> float:
    """Mean over runs of (max - min) of the greedy curve over the last 25 % of the episodes."""
    spans = []
    for curve in curves.values():
        tail = [w for e, w in curve if e >= 0.75 * episodes]
        spans.append(max(tail) - min(tail))
    return fmean(spans)


def most(n_runs: int) -> int:
    """"Fast alle" Läufe aus dem Versuchsplan: 4 von 5, allgemein 80 % aufgerundet."""
    return ceil(0.8 * n_runs)


def runs_text(variants: dict) -> str:
    counts = sorted({len(v["runs"]) for v in variants.values()})
    return str(counts[0]) if len(counts) == 1 else f"{counts[0]}–{counts[-1]}"


def check_hypotheses(summary: dict, variants: dict, curves: dict) -> list[dict]:
    out = []

    def add(nr, text, ok, detail):
        out.append({"nr": nr, "hypothese": text, "erfuellt": ok, "detail": detail})

    if "A" in variants:
        l1 = tail_range(curves["L1"], variants["L1"]["episodes"])
        a = tail_range(curves["A"], variants["A"]["episodes"])
        add("H1", "Längeres Training stabilisiert die Lernkurve.", a < l1,
            f"Spanne der Lernkurve im letzten Viertel: Lauf 1 {_de(l1, 2)} s, A {_de(a, 2)} s")
        counts = {sc: beats(summary, sc, "A", variants["A"]["runs"], "faustregel") for sc in RUSH}
        add("H2", "Längeres Training reicht, um die Faustregel zu schlagen.", all(c >= most(len(variants["A"]["runs"])) for c in counts.values()),
            "; ".join(f"{LABELS[sc]}: {c} von {len(variants['A']['runs'])} Läufen besser als die Faustregel"
                      for sc, c in counts.items()))
    if "F10" in variants and "W" in variants:
        parts, ok = [], True
        for sc in RUSH:
            f10 = fmean(side_road_max(summary, sc, "F10", variants["F10"]["runs"]))
            w = fmean(side_road_max(summary, sc, "W", variants["W"]["runs"]))
            ok &= f10 < w
            parts.append(f"{LABELS[sc]}: längste Wartezeit Nebenstrasse W {_de(w)} s, F10 {_de(f10)} s")
        add("H3", "Die Fairness-Strafe senkt die längste Wartezeit auf der Nebenstrasse.", ok, "; ".join(parts))
    if "F2" in variants and "W" in variants:
        parts, ok = [], True
        for sc in RUSH:
            f2 = fmean(run_values(summary, sc, "F2", variants["F2"]["runs"], "mean_wait"))
            w = fmean(run_values(summary, sc, "W", variants["W"]["runs"], "mean_wait"))
            ok &= f2 <= 1.05 * w
            parts.append(f"{LABELS[sc]}: mittlere Wartezeit W {_de(w, 2)} s, F2 {_de(f2, 2)} s "
                         f"({_de(100 * (f2 / w - 1))} %)")
        add("H4", "Fairness kostet wenig mittlere Wartezeit (F2 höchstens +5 % gegenüber W).", ok, "; ".join(parts))
    if "D" in variants and "A" in variants:
        parts, ok = [], True
        a_mean = {sc: fmean(run_values(summary, sc, "A", variants["A"]["runs"], "mean_wait")) for sc in RUSH}
        for sc in RUSH:
            waits = run_values(summary, sc, "D", variants["D"]["runs"], "mean_wait")
            vs_a = sum(w < a_mean[sc] for w in waits)
            vs_rule = beats(summary, sc, "D", variants["D"]["runs"], "faustregel")
            ok &= vs_a >= most(len(waits)) and vs_rule >= most(len(waits))
            n = len(waits)
            parts.append(f"{LABELS[sc]}: {vs_a} von {n} Läufen besser als A (Mittel), {vs_rule} von {n} besser "
                         "als die Faustregel")
        add("H5", "Ein DQN auf dem ungerundeten Zustand übertrifft die Tabelle und die Faustregel.", ok,
            "; ".join(parts))
    return out


def _pyplot():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 10, "axes.edgecolor": GRID, "axes.labelcolor": MUTED,
                         "xtick.color": MUTED, "ytick.color": MUTED, "figure.facecolor": SURFACE,
                         "axes.facecolor": SURFACE})
    return plt


def plot_mean_wait(summary, variants, path, n_seeds: int = 50):
    """One panel per scenario: a row per controller, dot = mean over runs, line = range over runs."""
    plt = _pyplot()
    names = list(REFERENCES) + list(variants)
    fig, axes = plt.subplots(1, 3, figsize=(12, 4.6), sharey=True)
    for ax, scenario in zip(axes, LABELS):
        for y, name in enumerate(names):
            if name in REFERENCES:
                value = summary[scenario][name]["mean_wait"]
                ax.plot([value], [y], "s", color=REFERENCE, markersize=8)
                ax.annotate(_de(value), (value, y), xytext=(7, 0), textcoords="offset points",
                            va="center", color=INK, fontsize=8)
            else:
                waits = run_values(summary, scenario, name, variants[name]["runs"], "mean_wait")
                ax.plot([min(waits), max(waits)], [y, y], color=VARIANT, linewidth=2, solid_capstyle="round")
                ax.plot([fmean(waits)], [y], "o", color=VARIANT, markersize=8,
                        markeredgecolor=SURFACE, markeredgewidth=2)
                ax.annotate(_de(fmean(waits)), (max(waits), y), xytext=(7, 0), textcoords="offset points",
                            va="center", color=INK, fontsize=8)
        rule = summary[scenario]["faustregel"]["mean_wait"]
        ax.axvline(rule, color=REFERENCE, linestyle="--", linewidth=1)
        ax.set_title(LABELS[scenario], color=INK)
        ax.set_xlabel("Mittlere Wartezeit (s), kleiner ist besser")
        ax.grid(axis="x", color=GRID, linewidth=0.8)
        ax.set_axisbelow(True)
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
        low = min(summary[scenario][n]["mean_wait"] for n in summary[scenario])
        ax.set_xlim(low * 0.9, summary[scenario]["tagesplan"]["mean_wait"] * 1.12)
    axes[0].set_yticks(range(len(names)))
    axes[0].set_yticklabels([REFERENCES.get(n) or variants[n]["label"] for n in names], color=INK)
    axes[0].invert_yaxis()
    fig.text(0.01, -0.02, f"Quadrat: feste Vergleichssteuerung · Punkt: Mittel über {runs_text(variants)} Trainingsläufe, "
             f"Linie: schlechtester bis bester Lauf · gestrichelt: Faustregel · {n_seeds} Test-Seeds je Szenario",
             color=MUTED, fontsize=8)
    fig.tight_layout()
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)


def plot_fairness_tradeoff(summary, variants, path, n_seeds: int = 50, max_wait: int = 90):
    """Price of fairness (Rushhour Nord–Süd): mean wait vs. longest wait on the side road."""
    plt = _pyplot()
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.6))
    for ax, scenario in zip(axes, RUSH):
        side = RUSH[scenario]
        for name, label in REFERENCES.items():
            s = summary[scenario][name]
            ax.plot(s["mean_wait"], s[f"max_wait_{side}"], "s", color=REFERENCE, markersize=8)
            ax.annotate(label, (s["mean_wait"], s[f"max_wait_{side}"]), xytext=(6, 4),
                        textcoords="offset points", color=MUTED, fontsize=8)
        for name, info in variants.items():
            x = fmean(run_values(summary, scenario, name, info["runs"], "mean_wait"))
            y = fmean(side_road_max(summary, scenario, name, info["runs"]))
            color, marker = VARIANT_STYLE.get(name, (VARIANT, "o"))
            ax.plot(x, y, marker, color=color, markersize=10, markeredgecolor=SURFACE, markeredgewidth=1.5,
                    linestyle="none", label="Lauf 1 (Referenz)" if name == "L1" else info["label"])
        lo = min(summary[scenario][n]["mean_wait"] for n in summary[scenario])
        ax.set_xlim(lo - 0.6, summary[scenario]["tagesplan"]["mean_wait"] + 1.2)
        ax.axhline(max_wait, color=REFERENCE, linestyle=":", linewidth=1)
        ax.annotate(f"Wartezeit-Schutz {max_wait} s", (ax.get_xlim()[0], max_wait), xytext=(4, 3), textcoords="offset points",
                    color=MUTED, fontsize=8)
        ax.set_title(f"{LABELS[scenario]}: Preis der Fairness", color=INK)
        ax.set_xlabel("Mittlere Wartezeit (s)")
        ax.set_ylabel("Längste Wartezeit Nebenstrasse (s)")
        ax.grid(color=GRID, linewidth=0.8)
        ax.set_axisbelow(True)
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, -0.02), ncol=6, frameon=False,
               labelcolor=INK)
    fig.text(0.01, -0.13, f"Unten links ist besser. Varianten: Mittel über {runs_text(variants)} Trainingsläufe. Graue Quadrate: feste "
             f"Vergleichssteuerungen. {n_seeds} Test-Seeds. Zahlen: summary.md.", color=MUTED, fontsize=8)
    fig.tight_layout()
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)


def plot_curves(curves, variants, path, baseline_wait: float | None = None):
    plt = _pyplot()
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.4), sharey=True)
    panels = [("Tabelle: Lauf 1 (500) gegen A (2000 Episoden)", ["L1", "A"]), ("Deep Q-Network (D)", ["D"])]
    for ax, (title, names) in zip(axes, panels):
        for name in names:
            if name not in curves:
                continue
            by_ep = {}
            for curve in curves[name].values():
                for e, w in curve:
                    by_ep.setdefault(e, []).append(w)
            eps = sorted(by_ep)
            mean = [fmean(by_ep[e]) for e in eps]
            color = CURVE_COLORS.get(name, VARIANT)
            ax.fill_between(eps, [min(by_ep[e]) for e in eps], [max(by_ep[e]) for e in eps], color=color,
                            alpha=0.15, linewidth=0)
            ax.plot(eps, mean, color=color, linewidth=2,
                    label=variants[name]["label"] if name != "L1" else "Lauf 1 (Referenz)")
        if baseline_wait:
            ax.axhline(baseline_wait, color=REFERENCE, linestyle="--", linewidth=1, label="Tagesplan")
        ax.set_ylim(0, 30)
        ax.set_title(title, color=INK)
        ax.set_xlabel("Trainingsepisoden")
        ax.grid(color=GRID, linewidth=0.8)
        ax.set_axisbelow(True)
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
        ax.legend(frameon=False, labelcolor=INK)
    axes[0].set_ylabel("Greedy-Wartezeit Rushhour N–S (s)")
    fig.text(0.01, -0.03, f"Linie: Mittel über {runs_text(variants)} Läufe, Fläche: schlechtester bis bester Lauf; Validierungs-Seeds "
             "1000–1002. Werte über 30 s abgeschnitten (untrainiert ca. 59 s).", color=MUTED, fontsize=8)
    fig.tight_layout()
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)


def markdown(summary: dict, variants: dict, hypotheses: list[dict], seeds) -> str:
    lines = ["# Experiment 2 – Ergebnistabellen", "",
             f"Test-Seeds {seeds[0]}–{seeds[-1]} ({len(seeds)} Seeds), Baseline Tagesplan. Varianten: Mittel über "
             f"ihre {runs_text(variants)} Trainingsläufe, in Klammern schlechtester bis bester Lauf. Verbesserung gegen den Tagesplan, "
             "je Seed gepaart und dann über Seeds und Läufe gemittelt. Längste Wartezeit Nebenstrasse: Maximum "
             f"über die {len(seeds)} Seeds, gemittelt über die Läufe. Versuchsplan: "
             "[exp2-versuchsplan.md](../experiments/exp2-versuchsplan.md).", "",
             "## Hypothesen", "", "| Nr. | Hypothese | Ergebnis | Zahlen |", "|---|---|---|---|"]
    for h in hypotheses:
        lines.append(f"| {h['nr']} | {h['hypothese']} | {'erfüllt' if h['erfuellt'] else 'nicht erfüllt'} "
                     f"| {h['detail']} |")
    for scenario in LABELS:
        side = RUSH.get(scenario)
        lines += ["", f"## {LABELS[scenario]}", "",
                  "| Steuerung | Mittlere Wartezeit (s) | Verbesserung | Längste Wartezeit Nord/Süd (s) "
                  "| Längste Wartezeit Ost/West (s) | Läufe besser als Faustregel |", "|---|---|---|---|---|---|"]
        for name, label in REFERENCES.items():
            s = summary[scenario][name]
            lines.append(f"| {label} | {_de(s['mean_wait'], 2)} | "
                         f"{'–' if name == 'tagesplan' else _de(100 * s['improvement']) + ' %'} | "
                         f"{s['max_wait_ns']} | {s['max_wait_ow']} | – |")
        for name, info in variants.items():
            runs = info["runs"]
            w = run_values(summary, scenario, name, runs, "mean_wait")
            imp = run_values(summary, scenario, name, runs, "improvement")
            ns = run_values(summary, scenario, name, runs, "max_wait_ns")
            ow = run_values(summary, scenario, name, runs, "max_wait_ow")
            lines.append(f"| {info['label']} (Demo: Lauf {info['demo_run']}) | {_de(fmean(w), 2)} "
                         f"({_de(min(w), 2)}–{_de(max(w), 2)}) | {_de(100 * fmean(imp))} % | {_de(fmean(ns), 0)} "
                         f"({min(ns)}–{max(ns)}) | {_de(fmean(ow), 0)} ({min(ow)}–{max(ow)}) | "
                         f"{beats(summary, scenario, name, runs, 'faustregel')} von {len(runs)} |")
        if side:
            lines.append(f"\nNebenstrasse in diesem Szenario: {'Ost/West' if side == 'ow' else 'Nord/Süd'}.")
    return "\n".join(lines) + "\n"


def write_report(summary, variants, curves, seeds, folder: Path, max_wait: int = 90,
                 baseline_wait: float | None = None) -> list[dict]:
    folder.mkdir(parents=True, exist_ok=True)
    hypotheses = check_hypotheses(summary, variants, curves)
    (folder / "hypothesen.json").write_text(json.dumps(hypotheses, indent=2, ensure_ascii=False), encoding="utf-8")
    (folder / "summary.md").write_text(markdown(summary, variants, hypotheses, seeds), encoding="utf-8")
    plot_mean_wait(summary, variants, folder / "wartezeit_varianten.png", len(seeds))
    plot_fairness_tradeoff(summary, variants, folder / "preis_der_fairness.png", len(seeds), max_wait)
    plot_curves(curves, variants, folder / "lernkurven_exp2.png", baseline_wait)
    return hypotheses
