"""Figures for the evaluation. matplotlib is optional (pip install -e .[analysis]) and only imported here."""
from collections import defaultdict
from statistics import fmean

INK, MUTED, GRID = "#0b0b0b", "#52514e", "#dcdbd6"
BASELINE, PLAN, RULE, AGENT = "#9a9993", "#2a78d6", "#eb6834", "#1baf7a"
# Directions in the fairness figure use two hues no controller uses; Ost/West is hatched as well, and every bar
# carries its value, so neither colour vision nor the low contrast of the yellow is needed to read it.
NORTH_SOUTH, EAST_WEST = "#6250d6", "#eda100"
# Every standard controller gets its own pattern (Tagesplan stays plain, plan and rule use diagonals), so none of
# them is told apart by colour alone: the 5 agent runs get five more.
AGENT_HATCHES = ("..", "xx", "++", "oo", "**")


def _pyplot():
    try:
        import matplotlib
    except ImportError as error:
        raise RuntimeError("Für Grafiken: pip install -e .[analysis]") from error
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    return plt


def _style(controller: str, agent_index: int) -> tuple[str, str, str]:
    """(legend label, fill colour, hatch) of a controller."""
    if controller == "tagesplan":
        return "Tagesplan (Baseline)", BASELINE, ""
    if controller == "bester_plan":
        return "Bester Plan je Szenario", PLAN, "//"
    if controller == "faustregel":
        return "Faustregel (Gap-Out)", RULE, "\\\\"
    if controller.startswith("agent_run"):
        hatch = AGENT_HATCHES[agent_index % len(AGENT_HATCHES)]
        return f"Agent, Lauf {controller.removeprefix('agent_run')}", AGENT, hatch
    return controller, BASELINE, "--"


def _finish(plt, fig, ax, path, title: str, ylabel: str, legend_below: bool = False) -> None:
    ax.set_title(title, color=INK)
    ax.set_ylabel(ylabel, color=MUTED)
    ax.tick_params(colors=MUTED)
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    legend = (dict(loc="upper center", bbox_to_anchor=(0.5, -0.1), ncol=4) if legend_below else dict(loc="upper right"))
    ax.legend(frameon=False, labelcolor=INK, **legend)
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)


def plot_learning_curves(curves: dict[int, list[tuple[int, float]]], baseline_wait: float, path) -> None:
    plt = _pyplot()
    by_episode = defaultdict(list)
    for curve in curves.values():
        for episode, wait in curve:
            by_episode[episode].append(wait)
    episodes = sorted(by_episode)
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.fill_between(episodes, [min(by_episode[e]) for e in episodes], [max(by_episode[e]) for e in episodes],
                    color=AGENT, alpha=0.25, linewidth=0, label=f"Agent: Min–Max über {len(curves)} Läufe")
    ax.plot(episodes, [fmean(by_episode[e]) for e in episodes], color=AGENT, linewidth=2, marker="o", markersize=5,
            markevery=max(len(episodes) // 10, 1), label=f"Agent: Mittel über {len(curves)} Läufe")
    ax.axhline(baseline_wait, color=MUTED, linewidth=2, linestyle="--", label="Tagesplan (feste Ampel)")
    ax.set_xlabel("Trainingsepisoden", color=MUTED)
    ax.set_ylim(bottom=0)
    _finish(plt, fig, ax, path, "Lernkurve auf Rushhour Nord–Süd", "Mittlere Wartezeit (s)")


def _seed_count(summary: dict) -> str:
    counts = {entry["n_seeds"] for scenario in summary.values() for entry in scenario.values()}
    return f"{counts.pop()} " if len(counts) == 1 else ""


def _grouped_bars(summary: dict, key: str, path, title: str, ylabel: str, error_key: str | None = None,
                  labels: dict[str, str] | None = None) -> None:
    plt = _pyplot()
    scenarios = list(summary)
    controllers = list(dict.fromkeys(c for scenario in summary.values() for c in scenario))
    width = 0.8 / len(controllers)
    fig, ax = plt.subplots(figsize=(11, 5))
    agent_index = 0
    for i, controller in enumerate(controllers):
        label, color, hatch = _style(controller, agent_index)
        agent_index += controller.startswith("agent_run")
        entries = [summary[scenario].get(controller) for scenario in scenarios]
        ax.bar([x + (i - (len(controllers) - 1) / 2) * width for x in range(len(scenarios))],
               [e[key] if e else 0 for e in entries], width * 0.92, label=label, color=color, hatch=hatch,
               edgecolor=INK, linewidth=0.6,
               yerr=[e[error_key] if e else 0 for e in entries] if error_key else None,
               error_kw={"ecolor": INK, "elinewidth": 1, "capsize": 2})
    ax.set_xticks(range(len(scenarios)), [(labels or {}).get(s, s) for s in scenarios])
    _finish(plt, fig, ax, path, title, ylabel, legend_below=True)


def plot_mean_wait(summary: dict, path, labels: dict[str, str] | None = None) -> None:
    _grouped_bars(summary, "mean_wait", path,
                  f"Mittlere Wartezeit je Szenario (Fehlerbalken: Standardabweichung über die "
                  f"{_seed_count(summary)}Test-Seeds)", "Mittlere Wartezeit (s)", error_key="mean_wait_std",
                  labels=labels)


def plot_fairness(summary: dict, path, labels: dict[str, str] | None = None, max_wait: int | None = None) -> None:
    """Longest wait per direction: one panel per scenario, Nord/Süd and Ost/West side by side per controller."""
    plt = _pyplot()
    scenarios = list(summary)
    fig, axes = plt.subplots(1, len(scenarios), figsize=(4.8 * len(scenarios), 5), sharey=True, squeeze=False)
    width = 0.4
    for ax, scenario in zip(axes[0], scenarios):
        controllers = list(summary[scenario])
        x = range(len(controllers))
        for offset, key, label, color, hatch in ((-width / 2, "max_wait_ns", "Nord/Süd", NORTH_SOUTH, ""),
                                                 (width / 2, "max_wait_ow", "Ost/West", EAST_WEST, "///")):
            bars = ax.bar([i + offset for i in x], [summary[scenario][c][key] for c in controllers], width * 0.92,
                          label=label, color=color, hatch=hatch, edgecolor=INK, linewidth=0.6)
            ax.bar_label(bars, padding=1, fontsize=7, color=INK, zorder=4,  # readable where the 90 s line crosses
                         bbox={"facecolor": "white", "edgecolor": "none", "pad": 0.4})
        if max_wait is not None:
            ax.axhline(max_wait, color=MUTED, linewidth=1.2, linestyle="--",
                       label=f"Wartezeit-Schutz greift ab {max_wait} s")
        agent_index, names = 0, []
        for controller in controllers:
            names.append(_style(controller, agent_index)[0])
            agent_index += controller.startswith("agent_run")
        ax.set_xticks(list(x), names, rotation=40, ha="right")
        ax.set_title((labels or {}).get(scenario, scenario), color=INK)
        ax.tick_params(colors=MUTED)
        ax.grid(axis="y", color=GRID, linewidth=0.8)
        ax.set_axisbelow(True)
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
    axes[0][0].set_ylabel("Längste Wartezeit (s)", color=MUTED)
    fig.suptitle(f"Längste Wartezeit je Richtung (Maximum über alle {_seed_count(summary)}Test-Seeds "
                 "und beide Zufahrten der Achse)", color=INK)
    first = axes[0][0]
    handles = [*first.containers, *first.get_lines()]  # directions first, then the guard threshold
    fig.legend(handles, [h.get_label() for h in handles], loc="upper center", bbox_to_anchor=(0.5, 0.0),
               ncol=len(handles), frameon=False, labelcolor=INK)
    fig.tight_layout()
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
