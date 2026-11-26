"""Plot Phase 2A population audit and unreviewed candidate geography with Matplotlib."""

import argparse
from pathlib import Path

import matplotlib
import pandas as pd

matplotlib.use("Agg")

from matplotlib import pyplot as plt  # noqa: E402

PALETTE = {1: "#9e4d25", 2: "#246845", 3: "#1d5f9f", 4: "#8c5618", 5: "#583c8d", 6: "#66757f"}
CLASSES = {
    1: "Built-up",
    2: "Vegetation",
    3: "Water",
    4: "Bare/open",
    5: "Flooded vegetation",
    6: "Snow/ice",
}


def draw(audit, discovery, output):
    prob = pd.read_csv(discovery / "seasonal_probability_histograms.csv")
    fields = pd.read_csv(audit / "population_histograms.csv")
    water = pd.read_csv(audit / "water_sampling_sensitivity.csv")
    queue = pd.read_csv(discovery / "review_queue.csv")
    output.mkdir(parents=True, exist_ok=True)
    fig, axes = plt.subplots(2, 3, figsize=(13.4, 7.3), layout="constrained")
    for col, year in enumerate((2019, 2024)):
        values = prob[(prob.year == year) & prob.field.eq("annual_bare")]
        for code, rows in values.groupby("winner"):
            vals = rows.groupby("bin").pixels.sum()
            if vals.sum():
                axes[col, 0].step(
                    (vals.index + 0.5) / 50,
                    vals / vals.sum(),
                    where="mid",
                    lw=1.4,
                    color=PALETTE[code],
                    label=CLASSES[code],
                )
        axes[col, 0].set(
            title=f"{year} annual bare probability by winning group",
            xlabel="Dynamic World probability",
            ylabel="Fraction within winning group",
            xlim=(0, 0.85),
            yscale="log",
        )
        axes[col, 0].axvline(
            0.70, color="#505760", linestyle="--", linewidth=1.1, label="Frozen 0.70 threshold"
        )
        axes[col, 0].legend(loc="upper right", frameon=False, fontsize=7)
        bsi = fields[(fields.year == year) & fields.field.eq("bsi")]
        for code, rows in bsi.groupby("annual_winner"):
            vals = rows.groupby("lower").pixels.sum()
            if vals.sum():
                axes[col, 1].step(
                    vals.index, vals / vals.sum(), where="post", lw=1.4, color=PALETTE[code]
                )
        axes[col, 1].set(
            title=f"{year} exposed-soil index by winning group",
            xlabel="Sentinel-2 bare-soil index",
            xlim=(-0.55, 0.6),
            yscale="log",
        )
        points = queue[queue.year == year]
        for code, subset in points.groupby("target_class"):
            axes[col, 2].scatter(
                subset.x / 1000,
                subset.y / 1000,
                s=4,
                alpha=0.55,
                color=PALETTE[code],
                label=f"{CLASSES[code]} lead",
            )
        axes[col, 2].legend(loc="lower right", frameon=False, fontsize=8)
        axes[col, 2].set(
            title=f"{year} spatially spaced review leads",
            xlabel="UTM easting (km)",
            ylabel="UTM northing (km)",
            aspect="equal",
        )
    for ax in axes.flat:
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(alpha=0.16)
    fig.suptitle("Bengaluru training-label recovery | real data, unreviewed", fontsize=16)
    fig.savefig(output / "phase2a_probability_and_geography.png", dpi=180)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(9, 4.2), layout="constrained")
    methods = {
        "frozen": "Frozen order, original caps",
        "min_degree_same_caps": "Alternative order, original caps",
        "min_degree_uncapped_diagnostic": "Alternative order, uncapped diagnostic",
        "caps_without_50m_diagnostic": "Original caps, without 50 m (diagnostic)",
    }
    for i, method in enumerate(methods):
        for shift, year, color in [(-0.13, 2019, "#1d5f9f"), (0.13, 2024, "#246845")]:
            case = water[(water.year == year) & water.method.eq(method)]
            ax.scatter(
                case.selected,
                [i + shift] * len(case),
                color=color,
                s=19,
                label=str(year) if i == 0 else None,
                alpha=0.6,
            )
    ax.set(
        yticks=range(len(methods)),
        yticklabels=methods.values(),
        xlabel="Selected water points",
        title="Water packing on identical eligible inputs across ten seeds",
    )
    ax.axvline(500, color="#303f49", linestyle="--", linewidth=0.9)
    ax.grid(axis="x", alpha=0.2)
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False, loc="upper left")
    fig.savefig(output / "phase2a_water_sensitivity.png", dpi=180)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audit", type=Path, required=True, help="audit output directory")
    parser.add_argument("--discovery", type=Path, required=True, help="discovery output directory")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    draw(args.audit, args.discovery, args.output)
