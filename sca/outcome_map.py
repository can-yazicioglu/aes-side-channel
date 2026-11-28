"""Turn a campaign log into an outcome map: a CSV of per-point outcome counts
and a PNG heat map. Kept separate from the runner so the counts can be checked
by an independent recount (experiments/recount_campaign.py)."""
import csv
import json
import pathlib
from collections import Counter

from .campaign import OUTCOMES, read_log

# Priority when colouring a cell by a single label: a fault anywhere at a point
# dominates, then reset, then timeout, else normal. Matches the model's regions.
_PRIORITY = ("fault", "reset", "timeout", "normal")


def summarize(recs):
    """point_key (JSON) -> {point, counts Counter over OUTCOMES, n}."""
    out = {}
    for r in recs:
        pk = json.dumps(r["point"], sort_keys=True)
        if pk not in out:
            out[pk] = {"point": r["point"], "counts": Counter()}
        out[pk]["counts"][r["outcome"]] += 1
    for v in out.values():
        v["n"] = sum(v["counts"].values())
    return out


def dominant_label(counts):
    for label in _PRIORITY:
        if counts.get(label, 0) > 0:
            return label
    return "normal"


def write_csv(log_path, csv_path):
    recs = read_log(log_path)
    summary = summarize(recs)
    axis_names = sorted(next(iter(summary.values()))["point"].keys()) if summary else []
    csv_path = pathlib.Path(csv_path)
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    with csv_path.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(list(axis_names) + ["n"] + [f"n_{o}" for o in OUTCOMES] + ["label"])
        for pk in sorted(summary):
            v = summary[pk]
            row = [v["point"][a] for a in axis_names]
            row += [v["n"]] + [v["counts"].get(o, 0) for o in OUTCOMES]
            row += [dominant_label(v["counts"])]
            w.writerow(row)
    return csv_path


def write_heatmap(log_path, png_path, x_axis, y_axis, title="Fault-injection outcome map (simulated)"):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        from matplotlib.colors import ListedColormap, BoundaryNorm
    except Exception as e:  # pragma: no cover
        raise RuntimeError(
            "matplotlib is required for the heat map (pip install matplotlib)") from e
    import numpy as np

    recs = read_log(log_path)
    summary = summarize(recs)
    xs = sorted({v["point"][x_axis] for v in summary.values()})
    ys = sorted({v["point"][y_axis] for v in summary.values()})
    xi = {x: i for i, x in enumerate(xs)}
    yi = {y: i for i, y in enumerate(ys)}
    code = {"normal": 0, "timeout": 1, "reset": 2, "fault": 3}
    grid = np.full((len(ys), len(xs)), np.nan)
    for v in summary.values():
        grid[yi[v["point"][y_axis]], xi[v["point"][x_axis]]] = code[dominant_label(v["counts"])]

    cmap = ListedColormap(["#dfe6ee", "#f0c419", "#d7191c", "#1a9641"])  # normal,timeout,reset,fault
    norm = BoundaryNorm([-0.5, 0.5, 1.5, 2.5, 3.5], cmap.N)
    fig, ax = plt.subplots(figsize=(7, 5))
    ax.imshow(grid, origin="lower", aspect="auto", cmap=cmap, norm=norm,
              extent=[min(xs), max(xs), min(ys), max(ys)])
    ax.set_xlabel(x_axis)
    ax.set_ylabel(y_axis)
    ax.set_title(title)
    handles = [plt.Rectangle((0, 0), 1, 1, color=c) for c in cmap.colors]
    ax.legend(handles, ["normal", "timeout", "reset", "fault"],
              loc="center left", bbox_to_anchor=(1.01, 0.5), frameon=False)
    fig.tight_layout()
    png_path = pathlib.Path(png_path)
    png_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(png_path, dpi=120, bbox_inches="tight")
    plt.close(fig)
    return png_path
