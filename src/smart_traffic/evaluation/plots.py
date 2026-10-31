"""Figures for the evaluation. matplotlib is optional (pip install -e .[analysis]) and only imported here."""
from collections import defaultdict
from statistics import fmean

INK, MUTED, GRID = "#0b0b0b", "#52514e", "#dcdbd6"
BASELINE, PLAN, RULE, AGENT = "#9a9993", "#2a78d6", "#eb6834", "#1baf7a"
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


def _grouped_bars(summary: dict, key: str, path, title: str, ylabel: str, error_key: str | None = None) -> None:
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
    ax.set_xticks(range(len(scenarios)), scenarios)
    _finish(plt, fig, ax, path, title, ylabel, legend_below=True)


def plot_mean_wait(summary: dict, path) -> None:
    _grouped_bars(summary, "mean_wait", path, "Mittlere Wartezeit je Szenario (Balken: Streuung über die Test-Seeds)",
                  "Mittlere Wartezeit (s)", error_key="mean_wait_std")


def plot_fairness(summary: dict, path) -> None:
    _grouped_bars(summary, "max_lane_wait", path,
                  "Längste Wartezeit einer Zufahrt (Maximum über alle Test-Seeds)",
                  "Längste Wartezeit (s)")
