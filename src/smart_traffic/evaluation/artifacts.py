"""Read what `tune` and `train` left in the models folder; a missing or incomplete file is named with its path."""
import json
from pathlib import Path

MANIFEST_KEYS = ("runs", "episodes", "checkpoints", "episode_seconds", "eval_scenario", "eval_seeds")
TRAIN_HINT = "Training unvollständig, erneut `smart-traffic train` ausführen"


def _missing(path: Path, hint: str) -> FileNotFoundError:
    return FileNotFoundError(f"{path} fehlt; {hint}")


def read_manifest(models: Path) -> dict:
    """training.json, the list of the finished runs and how they were trained."""
    path = models / "training.json"
    if not path.is_file():
        raise _missing(path, "zuerst `smart-traffic train` ausführen")
    manifest = json.loads(path.read_text(encoding="utf-8"))
    absent = [key for key in MANIFEST_KEYS if key not in manifest]
    if absent:
        raise FileNotFoundError(f"{path} unvollständig (es fehlt: {', '.join(absent)}); "
                                "erneut `smart-traffic train` ausführen")
    return manifest


def read_plans(models: Path) -> dict:
    """plans.json, the tuned fixed plans."""
    path = models / "plans.json"
    if not path.is_file():
        raise _missing(path, "zuerst `smart-traffic tune` ausführen")
    return json.loads(path.read_text(encoding="utf-8"))


def qtable_path(models: Path, run: int, episode: int) -> Path:
    """Q-table of a run after `episode` training episodes; it has to exist."""
    path = models / f"run{run}" / f"q_ep{episode:04d}.json"
    if not path.is_file():
        raise _missing(path, TRAIN_HINT)
    return path


def read_curve(models: Path, run: int) -> list[tuple[int, float]]:
    """(episodes trained, mean wait) pairs of one run's learning curve."""
    path = models / f"run{run}" / "curve.json"
    if not path.is_file():
        raise _missing(path, TRAIN_HINT)
    return [(episode, wait) for episode, wait in json.loads(path.read_text(encoding="utf-8"))]
