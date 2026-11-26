"""Build and validate the unified Phase 6 QGIS bundle, QML styles, and dashboard index."""

from __future__ import annotations

import json
from pathlib import Path

import geopandas as gpd
import rasterio

from ..provenance import sha256_file, write_json
from ..sampling.inputs import verify_manifest

QML_CLASS_STYLE = """<!DOCTYPE qgis PUBLIC 'http://mrcc.com/qgis.dtd' 'SYSTEM'>
<qgis version="3.34" styleCategories="Symbology">
  <pipe>
    <rasterrenderer opacity="1" alphaBand="-1" band="1" type="paletted">
      <colorPalette>
        <paletteEntry value="1" alpha="255" color="#d95f02" label="1: Built-up"/>
        <paletteEntry value="2" alpha="255" color="#1b9e77" label="2: Vegetation"/>
        <paletteEntry value="3" alpha="255" color="#386cb0" label="3: Water"/>
        <paletteEntry value="4" alpha="255" color="#e6ab02" label="4: Bare/open"/>
      </colorPalette>
    </rasterrenderer>
  </pipe>
</qgis>
"""

QML_HOTSPOT_STYLE = """<!DOCTYPE qgis PUBLIC 'http://mrcc.com/qgis.dtd' 'SYSTEM'>
<qgis version="3.34" styleCategories="Symbology">
  <renderer-v2 type="categorizedSymbol" attr="mean_embedding_angle_dir" symbollevels="0">
    <categories>
      <category value="hotspot" label="Hotspot (BY q<=0.05)" symbol="0" render="true"/>
      <category value="coldspot" label="Coldspot (BY q<=0.05)" symbol="1" render="true"/>
      <category value="not_significant" label="Not significant" symbol="2" render="true"/>
    </categories>
    <symbols>
      <symbol name="0" type="fill"><layer class="SimpleFill"><Option name="color" value="215,48,39,255"/></layer></symbol>
      <symbol name="1" type="fill"><layer class="SimpleFill"><Option name="color" value="69,117,180,255"/></layer></symbol>
      <symbol name="2" type="fill"><layer class="SimpleFill"><Option name="color" value="224,224,224,255"/></layer></symbol>
    </symbols>
  </renderer-v2>
</qgis>
"""


def _check_raster(path: Path) -> dict:
    with rasterio.open(path) as src:
        if src.crs is None or src.crs.to_epsg() != 32643:
            raise ValueError(f"Expected EPSG:32643 in {path}, got {src.crs}")
        return {
            "kind": "raster",
            "crs": "EPSG:32643",
            "shape": [src.height, src.width],
            "dtype": src.dtypes[0],
            "nodata": src.nodata,
            "sha256": sha256_file(path),
            "bytes": path.stat().st_size,
        }


def _check_vector(path: Path, layer: str) -> dict:
    gdf = gpd.read_file(path, layer=layer)
    if gdf.crs is None or gdf.crs.to_epsg() != 32643:
        raise ValueError(f"Expected EPSG:32643 in {path}:{layer}, got {gdf.crs}")
    return {
        "kind": "vector",
        "layer": layer,
        "crs": "EPSG:32643",
        "features": int(len(gdf)),
        "sha256": sha256_file(path),
        "bytes": path.stat().st_size,
    }


def _check_table(path: Path) -> dict:
    return {
        "kind": "table",
        "sha256": sha256_file(path),
        "bytes": path.stat().st_size,
    }


def validate_bundle_index(settings, index_path: Path) -> dict:
    """Validate schema, checksums, non-model rule, and CRS of a Phase 6 bundle index."""
    doc = json.loads(index_path.read_text("utf-8"))
    if doc.get("schema_version") != 1:
        raise ValueError("Unsupported Phase 6 bundle schema_version")
    if doc.get("independent_validation") != "REFERENCE_GROUND_TRUTH_UNAVAILABLE":
        raise ValueError("Bundle must explicitly record REFERENCE_GROUND_TRUTH_UNAVAILABLE")

    for section in ("rasters", "vectors", "tables", "figures"):
        for item in doc.get(section, []):
            rel = item["path"]
            if rel.endswith(".joblib"):
                raise ValueError(f"Model artifacts are forbidden in dashboard bundle: {rel}")
            p = settings.local(rel)
            if not p.is_file():
                raise FileNotFoundError(f"Missing registered bundle artifact: {rel}")
            if sha256_file(p) != item["sha256"]:
                raise ValueError(f"Checksum mismatch for {rel}")
            if section in ("rasters", "vectors") and item.get("crs") != "EPSG:32643":
                raise ValueError(f"Expected EPSG:32643 for {rel}")
    return doc


def build_phase6_bundle(settings) -> Path:
    """Create the validated Phase 6 QGIS layer index, QML styles, and dashboard index."""
    out_dir = settings.local("outputs/maps/phase6")
    styles_dir = out_dir / "styles"
    styles_dir.mkdir(parents=True, exist_ok=True)

    qml_class = styles_dir / "landcover_4class.qml"
    qml_hotspot = styles_dir / "gi_star_hotspots.qml"
    qml_class.write_text(QML_CLASS_STYLE, encoding="utf-8")
    qml_hotspot.write_text(QML_HOTSPOT_STYLE, encoding="utf-8")

    # Verify upstream manifests
    p3_eval = "data/interim/phase3/evaluate_final_81ce502b28159edf/manifest.json"
    p4_chg = "data/interim/phase4/change_35c398f9121d46fd/manifest.json"
    p5_manifests = {
        "gate": "data/interim/phase5/gate_f5ebbf33e596bc0e/manifest.json",
        "thermal": "data/interim/phase5/thermal_acquire_01d308affb555b33/manifest.json",
        "grid": "data/interim/phase5/grid_7a76ad91ed1f56a9/manifest.json",
        "associations": "data/interim/phase5/associations_1d97e14965745b42/manifest.json",
        "spatial_stats": "data/interim/phase5/spatial_stats_b5a7cb1f64f35002/manifest.json",
        "sensitivity": "data/interim/phase5/l9_sensitivity_67887af2df13671c/manifest.json",
        "figures": "data/interim/phase5/figures_cb48e91abe97af6d/manifest.json",
    }
    for rel in (p3_eval, p4_chg, *p5_manifests.values()):
        verify_manifest(settings, settings.local(rel))

    raster_specs = [
        (
            "ae_2019_class",
            "outputs/maps/phase3/maps_7b9e16d6c2916129/2019_alphaearth_class.tif",
            "class_code",
            "landcover_4class.qml",
        ),
        (
            "ae_2024_class",
            "outputs/maps/phase3/maps_7b9e16d6c2916129/2024_alphaearth_class.tif",
            "class_code",
            "landcover_4class.qml",
        ),
        (
            "s2_2019_class",
            "outputs/maps/phase3/maps_7b9e16d6c2916129/2019_sentinel_class.tif",
            "class_code",
            "landcover_4class.qml",
        ),
        (
            "s2_2024_class",
            "outputs/maps/phase3/maps_7b9e16d6c2916129/2024_sentinel_class.tif",
            "class_code",
            "landcover_4class.qml",
        ),
        (
            "ae_gain",
            "outputs/maps/phase4/change_35c398f9121d46fd/alphaearth_gain.tif",
            "binary_flag",
            None,
        ),
        (
            "s2_gain",
            "outputs/maps/phase4/change_35c398f9121d46fd/sentinel_gain.tif",
            "binary_flag",
            None,
        ),
        ("mask_C", "outputs/maps/phase4/change_35c398f9121d46fd/mask_C.tif", "binary_flag", None),
        ("lst_2019_l8_c", "outputs/maps/phase5/thermal_primary/lst_2019_l8_c.tif", "Celsius", None),
        ("lst_2024_l8_c", "outputs/maps/phase5/thermal_primary/lst_2024_l8_c.tif", "Celsius", None),
        (
            "anomaly_2019_l8_c",
            "outputs/maps/phase5/thermal_primary/anomaly_2019_l8_c.tif",
            "Celsius",
            None,
        ),
        (
            "anomaly_2024_l8_c",
            "outputs/maps/phase5/thermal_primary/anomaly_2024_l8_c.tif",
            "Celsius",
            None,
        ),
        (
            "raw_lst_diff_l8_c",
            "outputs/maps/phase5/thermal_primary/raw_lst_diff_l8_c.tif",
            "Celsius",
            None,
        ),
        (
            "anomaly_diff_l8_c",
            "outputs/maps/phase5/thermal_primary/anomaly_diff_l8_c.tif",
            "Celsius",
            None,
        ),
        (
            "obs_count_2019_l8",
            "outputs/maps/phase5/thermal_primary/obs_count_2019_l8.tif",
            "days",
            None,
        ),
        (
            "obs_count_2024_l8",
            "outputs/maps/phase5/thermal_primary/obs_count_2024_l8.tif",
            "days",
            None,
        ),
        (
            "common_valid_mask_l8",
            "outputs/maps/phase5/thermal_primary/common_valid_mask_l8.tif",
            "binary_flag",
            None,
        ),
        (
            "alphaearth_angle_rad",
            "outputs/maps/phase5/thermal_primary/alphaearth_angle_2019_2024_rad.tif",
            "radians",
            None,
        ),
        (
            "lst_2024_l9_c",
            "outputs/maps/phase5/thermal_sensitivity/lst_2024_l9_c.tif",
            "Celsius",
            None,
        ),
        (
            "lst_2024_pooled_c",
            "outputs/maps/phase5/thermal_sensitivity/lst_2024_pooled_c.tif",
            "Celsius",
            None,
        ),
    ]
    rasters = []
    for name, rel, units, qml in raster_specs:
        meta = _check_raster(settings.local(rel))
        rasters.append({"id": name, "path": rel, "units": units, "qml": qml, **meta})

    vector_specs = [
        (
            "grid_500m_thermal",
            "data/interim/phase5/grid_7a76ad91ed1f56a9/grid_500m_thermal.gpkg",
            "grid_500m_thermal",
            None,
        ),
        (
            "hotspots_gi_star_500m",
            "data/interim/phase5/spatial_stats_b5a7cb1f64f35002/hotspots_gi_star_500m.gpkg",
            "hotspots_gi_star_500m",
            "gi_star_hotspots.qml",
        ),
    ]
    vectors = []
    for name, rel, layer, qml in vector_specs:
        meta = _check_vector(settings.local(rel), layer)
        vectors.append({"id": name, "path": rel, "qml": qml, **meta})

    table_specs = [
        (
            "learning_curves",
            "data/interim/phase3/evaluate_final_81ce502b28159edf/learning_curves.csv",
        ),
        (
            "paired_block_bootstrap",
            "data/interim/phase3/evaluate_final_81ce502b28159edf/paired_block_bootstrap.csv",
        ),
        ("class_area", "data/interim/phase4/change_35c398f9121d46fd/class_area.csv"),
        ("built_up", "data/interim/phase4/change_35c398f9121d46fd/built_up.csv"),
        ("transitions", "data/interim/phase4/change_35c398f9121d46fd/transitions.csv"),
        (
            "grid_500m_thermal_csv",
            "data/interim/phase5/grid_7a76ad91ed1f56a9/grid_500m_thermal.csv",
        ),
        (
            "associations",
            "data/interim/phase5/associations_1d97e14965745b42/associations_primary_secondary.csv",
        ),
        (
            "associations_sensitivity",
            "data/interim/phase5/associations_1d97e14965745b42/associations_block_sensitivity.csv",
        ),
        (
            "global_morans_i",
            "data/interim/phase5/spatial_stats_b5a7cb1f64f35002/global_morans_i.csv",
        ),
        (
            "l9_sensitivity",
            "data/interim/phase5/l9_sensitivity_67887af2df13671c/landsat9_2024_sensitivity.csv",
        ),
        (
            "l9_associations",
            "data/interim/phase5/l9_sensitivity_67887af2df13671c/landsat9_2024_associations.csv",
        ),
    ]
    tables = [
        {"id": name, "path": rel, **_check_table(settings.local(rel))} for name, rel in table_specs
    ]

    fig_paths = sorted(settings.local("outputs/figures/phase5").glob("*.png"))
    figures = [
        {
            "id": p.stem,
            "path": p.resolve().relative_to(settings.root).as_posix(),
            "sha256": sha256_file(p),
            "bytes": p.stat().st_size,
        }
        for p in fig_paths
    ]

    bundle = {
        "schema_version": 1,
        "project_title": settings.values["project"]["title"],
        "years": list(settings.years),
        "study_area_km2": 711.5943,
        "boundary_sha256": sha256_file(settings.boundary),
        "independent_validation": "REFERENCE_GROUND_TRUTH_UNAVAILABLE",
        "manifests": {"phase3_eval": p3_eval, "phase4_change": p4_chg, **p5_manifests},
        "rasters": rasters,
        "vectors": vectors,
        "tables": tables,
        "figures": figures,
    }

    bundle_path = out_dir / "phase6_bundle_index.json"
    qgis_path = out_dir / "qgis_phase6_layer_index.json"
    write_json(bundle_path, bundle)
    write_json(
        qgis_path,
        {
            "crs": "EPSG:32643",
            "styles_dir": "outputs/maps/phase6/styles",
            "rasters": rasters,
            "vectors": vectors,
        },
    )
    validate_bundle_index(settings, bundle_path)
    return bundle_path
