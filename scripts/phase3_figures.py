"""Plot paired held-out proxy learning curves with seed variability."""

import argparse
from pathlib import Path

import matplotlib
import pandas as pd

matplotlib.use("Agg")

from matplotlib import pyplot as plt  # noqa: E402

CAVEAT = "Performance measured against automated proxy labels; not independently validated land-cover accuracy."
FAMILIES = {"alphaearth": ("AlphaEarth", "#205a88"), "sentinel": ("Sentinel-2", "#ac4d26")}


def make(final, output):
    output.mkdir(parents=True, exist_ok=True)
    table = pd.read_csv(final / "learning_curves.csv")
    table = table[(table.method == "temporal") & (table.classifier == "rf")]
    specs = (
        ("macro_f1", "Macro F1"),
        ("balanced_accuracy", "Balanced accuracy"),
        ("fitting_seconds", "Fit time (s)"),
    )
    fig, axes = plt.subplots(2, 3, figsize=(13, 7))
    for i, year in enumerate((2019, 2024)):
        for j, (key, title) in enumerate(specs):
            ax = axes[i, j]
            for family, (label, color) in FAMILIES.items():
                p = table[(table.year == year) & (table.family == family)].sort_values("budget")
                y = p[key + "_mean"]
                sd = p[key + "_sd"].fillna(0)
                ax.errorbar(p.budget, y, yerr=sd, fmt="-o", capsize=5, label=label, color=color)
            ax.set(title=f"{year} · {title}", xlabel="Training labels per class")
            ax.set_xticks(sorted(table.budget.unique()))
            ax.grid(alpha=0.20)
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper right", bbox_to_anchor=(0.98, 0.99), frameon=False)
    fig.suptitle("Final held-out proxy agreement · Random Forest", fontsize=17, y=0.98)
    fig.text(
        0.5,
        0.017,
        CAVEAT + " Error bars show ±1 SD across the same ten seeds.",
        ha="center",
        fontsize=9,
    )
    fig.tight_layout(rect=(0, 0.06, 1, 0.92))
    fig.savefig(output / "phase3_proxy_learning_curves.png", dpi=175)
    plt.close(fig)
    classes = pd.read_csv(final / "per_class_proxy_metrics.csv")
    classes = classes[(classes.method == "temporal") & (classes.classifier == "rf")]
    means = (
        classes.groupby(["year", "class_code", "family", "budget"])
        .f1.agg(["mean", "std"])
        .reset_index()
    )
    fig, axes = plt.subplots(2, 4, figsize=(13, 6), sharey=True)
    names = ("Built-up", "Vegetation", "Water", "Bare/open")
    for i, year in enumerate((2019, 2024)):
        for j, cls in enumerate(range(1, 5)):
            ax = axes[i, j]
            for fam, (label, color) in FAMILIES.items():
                p = means[
                    (means.year == year) & (means.class_code == cls) & (means.family == fam)
                ].sort_values("budget")
                ax.errorbar(
                    p.budget,
                    p["mean"],
                    yerr=p["std"].fillna(0),
                    fmt="-o",
                    capsize=3,
                    label=label,
                    color=color,
                )
            ax.set(xlabel="Labels per class", title=f"{year} · {names[j]}", ylim=(0, 1.05))
            ax.set_xticks(sorted(table.budget.unique()))
            ax.grid(alpha=0.20)
    fig.suptitle("Final held-out per-class proxy F1", fontsize=17)
    fig.legend(handles, labels, loc="upper right", bbox_to_anchor=(0.98, 0.99), frameon=False)
    fig.text(0.5, 0.02, CAVEAT, ha="center", fontsize=9)
    fig.tight_layout(rect=(0, 0.07, 1, 0.93))
    fig.savefig(output / "phase3_proxy_per_class.png", dpi=175)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--final", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    make(args.final, args.output)
