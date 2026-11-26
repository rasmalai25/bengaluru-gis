"""Matplotlib chart helpers for the Phase 6 Streamlit dashboard."""

from __future__ import annotations

import matplotlib.pyplot as plt
import pandas as pd


def plot_learning_curves(df: pd.DataFrame, *, year: int, classifier: str = "rf"):
    """Plot AlphaEarth vs Sentinel-2 proxy macro-F1 learning curves."""
    sub = df[(df["year"] == year) & (df["classifier"] == classifier) & (df["method"] == "temporal")]
    fig, ax = plt.subplots(figsize=(6.5, 4), constrained_layout=True)
    for fam, color in (("alphaearth", "#d95f02"), ("sentinel", "#1b9e77")):
        fsub = sub[sub["family"] == fam].sort_values("budget")
        ax.errorbar(
            fsub["budget"],
            fsub["macro_f1_mean"],
            yerr=fsub["macro_f1_sd"],
            marker="o",
            capsize=4,
            label=fam,
            color=color,
        )
    ax.set_xlabel("Labels per class")
    ax.set_ylabel("Macro F1 (PROXY)")
    ax.set_title(f"{year} {classifier.upper()} Proxy Macro-F1 (Temporal Recipe)")
    ax.set_ylim(0.75, 1.0)
    ax.legend()
    return fig


def plot_scatter(df: pd.DataFrame, *, x_col: str, y_col: str, x_label: str, y_label: str):
    """Plot 500 m eligible-cell scatterplot."""
    elig = df[df["eligible"].astype(bool)]
    fig, ax = plt.subplots(figsize=(6, 4), constrained_layout=True)
    ax.scatter(elig[x_col], elig[y_col], s=10, alpha=0.35, edgecolors="none")
    ax.axhline(0, color="gray", lw=0.8, ls="--")
    ax.set_xlabel(x_label)
    ax.set_ylabel(y_label)
    ax.set_title(f"{x_label} vs {y_label} (n={len(elig)})")
    return fig
