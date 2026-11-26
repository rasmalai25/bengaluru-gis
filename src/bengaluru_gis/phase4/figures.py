"""Render static cartography and publish the Phase 4 QGIS layer catalog."""

from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio

from ..provenance import sha256_file, write_json
from ..recovery.common import Study
from .common import CAVEAT, FAMILIES, NAMES, finish, linked, run_dir, verify
from .core import CODES, JOINT, _source_files, specifications
from .integrity import validate_source
from .spatial import COMPASS

DISPLAY = {"alphaearth": "AlphaEarth", "sentinel": "Sentinel-2"}
CLASS_COLORS = ("#bf5b3d", "#49855a", "#2d7aaf", "#ceb079")
FAMILY_COLORS = ("#344f91", "#9b4a74")
JOINT_COLORS = ("#c6cdd2", "#157968", "#943716", "#4b75ab", "#bf5895", "#8a8c99")
TRANSITION_COLORS = (
    "#b38679",
    "#198056",
    "#006faa",
    "#bc6804",
    "#a74129",
    "#8aab88",
    "#4ba6d6",
    "#dfb846",
    "#79253a",
    "#5dbd85",
    "#91b5ce",
    "#978921",
    "#ce5340",
    "#227548",
    "#344e9b",
    "#d5c9aa",
)
MMU = {
    "0": "Stable or patch ≥ 25 pixels",
    "1": "Patch 1–3 pixels",
    "2": "Patch 4–8 pixels",
    "3": "Patch 9–24 pixels",
    "255": "Outside Mask C",
}


def render(settings, integrity_path, change_path, spatial_path, robustness_path, historical_path):
    import matplotlib as mpl

    mpl.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import BoundaryNorm, ListedColormap
    from matplotlib.patches import Patch

    integrity = validate_source(settings, integrity_path)
    change = verify(settings, change_path, "change")
    spatial = verify(settings, spatial_path, "spatial")
    robust = verify(settings, robustness_path, "robustness")
    history = verify(settings, historical_path, "historical")
    inputs = [integrity_path, change_path, spatial_path, robustness_path, historical_path]
    root = run_dir(settings, "figures", inputs, [Path(__file__)])
    if (root / "manifest.json").is_file():
        verify(settings, root / "manifest.json", "figures")
        return root / "manifest.json"
    out = settings.local(f"outputs/figures/phase4/{root.name}")
    out.mkdir(parents=True, exist_ok=True)
    study = Study.load(settings, full_hash=False)
    boundary = gpd.GeoSeries([study.polygon], crs=32643).scale(
        xfact=0.001, yfact=0.001, origin=(0, 0)
    )
    geo = linked(settings, spatial, "spatial_summary.gpkg")
    captions = []
    display_run = (
        "Provisional · Phase 3.5 pending"
        if integrity["details"]["PHASE3_5_STATUS"] == "PENDING"
        else "Phase 3.5 dependencies reconciled"
    )
    mpl.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 10,
            "axes.titlesize": 12,
            "axes.labelcolor": "#304254",
            "axes.titlecolor": "#1d2c3a",
            "figure.facecolor": "white",
        }
    )

    def file(fig, name, caption):
        fig.text(0.5, 0.044, CAVEAT, ha="center", fontsize=7.0, color="#405365")
        fig.text(0.5, 0.021, display_run, ha="center", fontsize=7.0, color="#405365")
        dest = out / (name + ".png")
        temp = dest.with_suffix(".partial.png")
        fig.savefig(temp, dpi=260)
        plt.close(fig)
        temp.replace(dest)
        captions.append(
            {
                "path": dest.relative_to(settings.root).as_posix(),
                "sha256": sha256_file(dest),
                "caption": caption,
            }
        )

    def outline(ax):
        boundary.boundary.plot(ax=ax, linewidth=0.48, color="#26384a", zorder=5)
        ax.set_xlabel("UTM easting (km)")
        ax.set_ylabel("UTM northing (km)")
        ax.set_aspect("equal")
        ax.ticklabel_format(style="plain", useOffset=False)
        for spine in ax.spines.values():
            spine.set_color("#98a4aa")

    def categorical(ax, path, values, names, colors, title):
        with rasterio.open(path) as ds:
            data = ds.read(1)
            bounds = ds.bounds
        mapped = np.zeros(data.shape, np.uint8)
        for j, k in enumerate(values, 1):
            mapped[data == k] = j
        axes_extent = [
            bounds.left / 1000,
            bounds.right / 1000,
            bounds.bottom / 1000,
            bounds.top / 1000,
        ]
        cm = ListedColormap(("#ffffff", *colors))
        ax.imshow(
            mapped,
            extent=axes_extent,
            cmap=cm,
            norm=BoundaryNorm(np.arange(-0.5, len(colors) + 1.5), len(colors) + 1),
            interpolation="nearest",
        )
        ax.set_title(title, loc="left", fontweight="semibold")
        outline(ax)
        return [Patch(facecolor=c, label=names[k]) for k, c in zip(values, colors, strict=True)]

    values = tuple(NAMES)
    for year, path in zip((2019, 2024), _source_files(settings, integrity)[:2], strict=True):
        fig, ax = plt.subplots(figsize=(8.5, 7.0))
        fig.subplots_adjust(left=0.12, right=0.96, top=0.91, bottom=0.23)
        legend = categorical(
            ax, path, values, NAMES, CLASS_COLORS, f"AlphaEarth land-cover predictions · {year}"
        )
        fig.legend(
            handles=legend, loc="lower center", bbox_to_anchor=(0.5, 0.11), ncol=4, frameon=False
        )
        file(
            fig,
            f"alphaearth_{year}",
            f"Frozen {year} AlphaEarth class mosaic. Class 0 is outside the supported area.",
        )

    labels = {n: f"{NAMES[n // 10]} → {NAMES[n % 10]}" for n in CODES}
    for fam in FAMILIES:
        fig, ax = plt.subplots(figsize=(10.8, 8.2))
        fig.subplots_adjust(left=0.10, right=0.96, top=0.92, bottom=0.30)
        legend = categorical(
            ax,
            linked(settings, change, fam + "_transition.tif"),
            CODES,
            labels,
            TRANSITION_COLORS,
            f"{DISPLAY[fam]} predicted transitions · 2019–2024",
        )
        fig.legend(
            handles=legend,
            loc="lower center",
            bbox_to_anchor=(0.5, 0.095),
            ncol=4,
            frameon=False,
            fontsize=8,
        )
        file(
            fig,
            fam + "_transitions",
            f"All 16 predicted class transitions on {'A' if fam == 'alphaearth' else 'B'}. C is used for numeric family comparisons.",
        )

    fig, axes = plt.subplots(2, 2, figsize=(10.8, 9.4))
    fig.subplots_adjust(left=0.12, right=0.97, top=0.91, bottom=0.12, hspace=0.38, wspace=0.26)
    for i, fam in enumerate(FAMILIES):
        for j, event in enumerate(("gain", "loss")):
            categorical(
                axes[i, j],
                linked(settings, change, fam + "_" + event + ".tif"),
                [1],
                {1: event},
                ("#156c88",) if j == 0 else ("#b25927",),
                f"{DISPLAY[fam]} · {event}",
            )
    fig.suptitle("Predicted built-up gains and losses · 2019–2024", fontsize=15)
    file(
        fig,
        "built_up_gains_losses",
        "Blue denotes predicted gains. Orange denotes predicted losses. Panels use each family's temporal support.",
    )

    fig, ax = plt.subplots(figsize=(9.5, 7.3))
    fig.subplots_adjust(left=0.12, right=0.96, top=0.91, bottom=0.26)
    legend = categorical(
        ax,
        linked(settings, change, "transition_agreement.tif"),
        list(JOINT),
        JOINT,
        JOINT_COLORS,
        "Agreement on predicted transitions · common footprint",
    )
    fig.legend(
        handles=legend, loc="lower center", bbox_to_anchor=(0.5, 0.105), ncol=2, frameon=False
    )
    file(
        fig,
        "change_agreement",
        "Six mutually exclusive agreement categories over the four-map intersection.",
    )

    hotspots = gpd.read_file(geo, layer="grid_500m")
    hotspots = hotspots.set_geometry(
        hotspots.geometry.scale(xfact=0.001, yfact=0.001, origin=(0, 0))
    )
    fig, axes = plt.subplots(1, 2, figsize=(11, 6.3))
    fig.subplots_adjust(left=0.10, right=0.96, top=0.86, bottom=0.20, wspace=0.31)
    for i, (ax, fam) in enumerate(zip(axes, FAMILIES, strict=True)):
        hotspots.plot(ax=ax, color="#e9edef", edgecolor="white", linewidth=0.22)
        selected = hotspots[hotspots[fam + "_hotspot"] == 1]
        if not selected.empty:
            selected.plot(ax=ax, color=FAMILY_COLORS[i], edgecolor="white", linewidth=0.20)
        ax.set_title(f"{DISPLAY[fam]} · {len(selected)} cells", loc="left")
        outline(ax)
    fig.suptitle("Descriptive 500 m built-up gain hotspots", fontsize=15)
    fig.text(
        0.5,
        0.116,
        "Gain ≥ 20% of valid centers · Common support ≥ 50% of the nominal cell",
        ha="center",
        fontsize=8.5,
    )
    file(
        fig,
        "hotspots_500m",
        "Threshold hotspots on the fixed grid. The figure displays descriptive concentrations and uses valid-area denominators.",
    )

    fig, axes = plt.subplots(1, 2, figsize=(11, 6.0))
    fig.subplots_adjust(left=0.14, right=0.96, top=0.85, bottom=0.24, wspace=0.46)
    class_short = ("Built-up", "Vegetation", "Water", "Bare/open")
    for ax, fam in zip(axes, FAMILIES, strict=True):
        area = np.array(change["details"]["matrices"][fam + "_common"]) * 0.0001
        ax.imshow(np.log10(area + 1), cmap="Blues", vmin=0, vmax=2.75)
        for i, j in np.ndindex(area.shape):
            ax.text(
                j,
                i,
                f"{area[i, j]:.2f}",
                ha="center",
                va="center",
                color="white" if area[i, j] > 120 else "#1e3142",
            )
        ax.set_xticks(range(4), class_short, rotation=28, ha="right")
        ax.set_yticks(range(4), class_short)
        ax.set(xlabel="2024 predicted class", ylabel="2019 predicted class", title=DISPLAY[fam])
    fig.suptitle("Predicted transition area (km²) · common footprint", fontsize=15)
    file(
        fig,
        "transition_matrices",
        "Paired C matrices. Cell labels show km² and color uses a log-scaled display.",
    )

    table = pd.read_csv(linked(settings, change, "class_area.csv"))
    fig, axes = plt.subplots(1, 2, figsize=(10, 5.9), sharey=True)
    fig.subplots_adjust(left=0.10, right=0.98, top=0.86, bottom=0.25, wspace=0.12)
    for year, ax in zip((2019, 2024), axes, strict=True):
        for i, f in enumerate(FAMILIES):
            a = table[table.family.eq(f) & table.population.eq("common")].sort_values("class_code")
            ax.bar(
                np.arange(4) + (0.19 if i else -0.19),
                a[f"km2_{year}"],
                width=0.36,
                color=FAMILY_COLORS[i],
                label=DISPLAY[f],
            )
        ax.set_xticks(range(4), class_short, rotation=25, ha="right")
        ax.set_title(str(year))
        ax.grid(axis="y", alpha=0.18)
        ax.set_axisbelow(True)
    axes[0].set_ylabel("Predicted class area (km²)")
    fig.suptitle("Predicted class areas on identical support", fontsize=15)
    fig.legend(
        *axes[0].get_legend_handles_labels(),
        loc="lower center",
        bbox_to_anchor=(0.5, 0.105),
        frameon=False,
        ncol=2,
    )
    file(fig, "class_areas", "Predicted class areas for both families and years on Mask C.")

    rays = pd.read_csv(linked(settings, spatial, "directional_summary.csv"))
    fig, axes = plt.subplots(1, 2, figsize=(10, 6.0), subplot_kw={"projection": "polar"})
    fig.subplots_adjust(left=0.08, right=0.92, top=0.83, bottom=0.23, wspace=0.40)
    theta = np.deg2rad(np.arange(8) * 45)
    for ax, event in zip(axes, ("gain", "loss"), strict=True):
        for i, f in enumerate(FAMILIES):
            by_sector = rays[rays.family.eq(f) & rays.population.eq("common")].set_index(
                "sector_or_radius"
            )
            qty = by_sector.loc[list(COMPASS), event + "_km2"].to_numpy()
            ax.plot(
                np.r_[theta, theta[0]],
                np.r_[qty, qty[0]],
                marker="o",
                markersize=3,
                color=FAMILY_COLORS[i],
                label=DISPLAY[f],
            )
        ax.set_theta_zero_location("N")
        ax.set_theta_direction(-1)
        ax.set_xticks(theta, COMPASS)
        ax.set_title("Predicted " + event + " (km²)", pad=20)
    fig.suptitle("Directional profile from the frozen BBMP centroid", fontsize=15)
    fig.legend(
        *axes[0].get_legend_handles_labels(),
        loc="lower center",
        bbox_to_anchor=(0.5, 0.10),
        frameon=False,
        ncol=2,
    )
    file(
        fig,
        "directional_profile",
        "Clockwise UTM sectors from the polygon centroid, common support throughout.",
    )

    dated = pd.read_csv(linked(settings, history, "historical_context.csv"))
    fig, axes = plt.subplots(3, 8, figsize=(13.2, 6.6))
    fig.subplots_adjust(left=0.035, right=0.99, top=0.87, bottom=0.14, wspace=0.16, hspace=0.48)
    for ax, record in zip(axes.flat, dated.itertuples(), strict=False):
        if isinstance(record.file, str):
            with rasterio.open(linked(settings, history, record.file)) as ds:
                rgb = ds.read([1, 2, 3]).transpose(1, 2, 0)
            ax.imshow(np.power(np.clip(rgb / 3200, 0, 1), 0.8), interpolation="nearest")
            ax.plot(10, 10, "+", color="white", markersize=6)
            ax.set_title(f"{record.site_id}\n{record.acquired}", fontsize=7)
        else:
            ax.set_title(f"{record.site_id} · {record.year}", fontsize=7)
        ax.set_axis_off()
    fig.suptitle("Dated Sentinel-2 context at unresolved predicted transitions", fontsize=15)
    file(
        fig,
        "historical_context",
        "Dated 210 m RGB windows from pinned Sentinel-2 scenes. Crosses identify the sampled 10 m centers. Dates and cloud metrics are retained in the source table.",
    )

    base = []
    for name, (nodata, legend) in specifications().items():
        path = linked(settings, change, name + ".tif")
        title = name.replace("_", " ").capitalize()
        for key, label in DISPLAY.items():
            if name.startswith(key):
                title = label + " " + name[len(key) + 1 :].replace("_", " ")
        base.append(
            {
                "name": title,
                "path": path.relative_to(settings.root).as_posix(),
                "sha256": sha256_file(path),
                "nodata": nodata,
                "legend": legend,
            }
        )
    combined = {
        "core": base,
        "endpoint_class_layers": [
            r | {"legend": {str(k): v for k, v in NAMES.items()}}
            for r in integrity["details"]["layers"]
            if r["role"] == "class"
        ],
        "patch_layers": [
            {
                "name": f"{DISPLAY[f]} minimum mapping unit sensitivity",
                "path": p.relative_to(settings.root).as_posix(),
                "sha256": sha256_file(p),
                "legend": MMU,
            }
            for f in FAMILIES
            for p in [linked(settings, robust, f + "_minimum_mapping_unit.tif")]
        ],
        "vector_layers": [
            {
                "name": label,
                "path": geo.relative_to(settings.root).as_posix(),
                "sha256": sha256_file(geo),
                "layer": layer,
            }
            for label, layer in (
                ("Common 500 m summary", "grid_500m"),
                ("Frozen 2 km blocks", "blocks_2km"),
                ("Descriptive 500 m gain hotspots", "descriptive_hotspots_500m"),
            )
        ],
        "directional_csv": linked(settings, spatial, "directional_summary.csv")
        .relative_to(settings.root)
        .as_posix(),
        "scientific_wording": CAVEAT,
    }
    index = settings.local(f"outputs/maps/phase4/{root.name}/qgis_phase4_layer_index.json")
    write_json(index, combined)
    figure_manifest = out / "figure_index.json"
    write_json(figure_manifest, {"figures": captions, "scientific_wording": CAVEAT})
    return finish(
        settings,
        root,
        "figures",
        inputs,
        [index, figure_manifest, *[settings.local(row["path"]) for row in captions]],
        {
            "figures": len(captions),
            "matplotlib": mpl.__version__,
            "cartography": "fixed UTM grid, unresampled source categories",
        },
    )
