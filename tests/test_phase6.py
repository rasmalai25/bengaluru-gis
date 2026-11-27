"""Tests for Phase 6 portable QGIS bundle validation, dashboard data loading, and negative cases."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from bengaluru_gis.config import load_settings
from bengaluru_gis.dashboard.data import (
    compute_overview_metrics,
    filter_built_up_common,
    load_dashboard_data,
)
from bengaluru_gis.reporting.gis_bundle import validate_bundle_index
from bengaluru_gis.visualization.charts import plot_learning_curves
from bengaluru_gis.visualization.layers import load_raster_preview

BUNDLE_REL = "outputs/maps/phase6_v2/phase6_bundle_index.json"


def test_phase6_bundle_portability_and_dashboard_consistency(tmp_path):
    root = Path(__file__).resolve().parents[1]
    index_path = root / BUNDLE_REL
    assert index_path.is_file(), f"Missing Phase 6 v2 bundle: {index_path}"

    data = load_dashboard_data(root, bundle_rel=BUNDLE_REL)
    assert data.bundle["portable"] is True
    assert data.bundle["schema_version"] == 2
    assert data.bundle["independent_validation"] == "REFERENCE_GROUND_TRUTH_UNAVAILABLE"
    assert len(data.rasters) == 19
    assert len(data.vectors) == 2
    assert len(data.tables) == 11
    assert len(data.bundle["styles"]) == 2

    # Built-up table filter strictly uses population == "common"
    bu_common = filter_built_up_common(data.tables["built_up"])
    assert set(bu_common["population"].unique()) == {"common"}

    # Overview distinguishes 30 m citywide mean from 500 m unweighted eligible-cell mean
    ov = compute_overview_metrics(data)
    assert ov["common_pixels_30m"] == 561404
    assert ov["eligible_cells"] > 1000
    assert ov["pixel_mu_2019_c"] != pytest.approx(ov["cell_mean_lst_2019_c"], abs=1e-4)

    # Learning curve plot uses "linear" (not "logistic")
    fig = plot_learning_curves(data.tables["learning_curves"], year=2024, classifier="linear")
    assert len(fig.axes[0].lines) == 6

    # Raster preview preserves CRS and downsamples cleanly
    arr, meta = load_raster_preview(data.rasters["lst_2019_l8_c"]["abs_path"], max_dim=150)
    assert meta["crs"] == "EPSG:32643"
    assert max(arr.shape) <= 150

    # Portability: copy bundle folder alone into tmp_path and validate without repo paths
    portable_dir = tmp_path / "portable_phase6_v2"
    shutil.copytree(index_path.parent, portable_dir)
    validated = validate_bundle_index(data.settings, portable_dir / "phase6_bundle_index.json")
    assert validated["portable"] is True


def test_phase6_bundle_negative_validation_cases(tmp_path):
    root = Path(__file__).resolve().parents[1]
    settings = load_settings(root)
    src_dir = root / "outputs/maps/phase6_v2"
    assert (src_dir / "phase6_bundle_index.json").is_file()

    bdir = tmp_path / "bundle_mut"
    shutil.copytree(src_dir, bdir)
    idx_path = bdir / "phase6_bundle_index.json"
    base = json.loads(idx_path.read_text("utf-8"))

    # 1. Empty index
    empty = bdir / "empty.json"
    empty.write_text("{}", encoding="utf-8")
    with pytest.raises(ValueError, match="missing required fields"):
        validate_bundle_index(settings, empty)

    # 2. Duplicate raster ID
    dup = bdir / "dup.json"
    dup_doc = json.loads(json.dumps(base))
    dup_doc["rasters"].append(dict(dup_doc["rasters"][0]))
    dup.write_text(json.dumps(dup_doc), encoding="utf-8")
    with pytest.raises(ValueError, match="duplicate raster id"):
        validate_bundle_index(settings, dup)

    # 3. Model .joblib forbidden
    mod = bdir / "mod.json"
    mod_doc = json.loads(json.dumps(base))
    mod_doc["tables"][0]["path"] = "tables/model.joblib"
    mod.write_text(json.dumps(mod_doc), encoding="utf-8")
    with pytest.raises(ValueError, match="Model artifacts are forbidden"):
        validate_bundle_index(settings, mod)

    # 4. Escaping relative path in portable bundle
    esc = bdir / "esc.json"
    esc_doc = json.loads(json.dumps(base))
    esc_doc["tables"][0]["path"] = "../../outside.csv"
    esc.write_text(json.dumps(esc_doc), encoding="utf-8")
    with pytest.raises(ValueError, match="escapes bundle root"):
        validate_bundle_index(settings, esc)

    # 5. Stale Phase 5 stage
    stale = bdir / "stale.json"
    stale_doc = json.loads(json.dumps(base))
    t_man_path = bdir / stale_doc["manifests"]["thermal"]["path"]
    t_man_orig = t_man_path.read_text("utf-8")
    t_man_json = json.loads(t_man_orig)
    t_man_json["stage"] = "phase5.thermal_acquire"
    t_man_path.write_text(json.dumps(t_man_json), encoding="utf-8")
    from bengaluru_gis.provenance import sha256_file

    stale_doc["manifests"]["thermal"]["sha256"] = sha256_file(t_man_path)
    stale_doc["manifests"]["thermal"]["bytes"] = t_man_path.stat().st_size
    stale.write_text(json.dumps(stale_doc), encoding="utf-8")
    with pytest.raises(ValueError, match="Stale or mismatched manifest stage"):
        validate_bundle_index(settings, stale)
    t_man_path.write_text(t_man_orig, encoding="utf-8")

    # 6. Style referencing nonexistent layer
    bad_style = bdir / "bad_style.json"
    bs_doc = json.loads(json.dumps(base))
    bs_doc["styles"][0]["applies_to"].append("nonexistent_layer")
    bad_style.write_text(json.dumps(bs_doc), encoding="utf-8")
    with pytest.raises(ValueError, match="nonexistent layer"):
        validate_bundle_index(settings, bad_style)

    # 7. Plain-text file masquerading as .tif (with updated hash so rasterio open check catches it)
    fake_tif = bdir / "fake_tif.json"
    ft_doc = json.loads(json.dumps(base))
    tif_p = bdir / ft_doc["rasters"][0]["path"]
    tif_orig = tif_p.read_bytes()
    tif_p.write_text("not a geotiff", encoding="utf-8")
    ft_doc["rasters"][0]["sha256"] = sha256_file(tif_p)
    ft_doc["rasters"][0]["bytes"] = tif_p.stat().st_size
    fake_tif.write_text(json.dumps(ft_doc), encoding="utf-8")
    import rasterio

    with pytest.raises(rasterio.errors.RasterioIOError):
        validate_bundle_index(settings, fake_tif)
    tif_p.write_bytes(tif_orig)


def test_visualization_layers_does_not_import_matplotlib():
    res = subprocess.run(
        [
            sys.executable,
            "-c",
            "import sys; import bengaluru_gis.visualization.layers; assert 'matplotlib' not in sys.modules",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert res.returncode == 0, res.stderr
