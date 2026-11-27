"""Build and strictly validate the portable Phase 6 QGIS bundle, QML styles, and dashboard index."""

from __future__ import annotations

import json
import shutil
import xml.etree.ElementTree as ET
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import pyogrio
import rasterio

from ..phase5.common import verify_stage
from ..provenance import sha256_file, write_json
from ..sampling.inputs import verify_manifest

BUNDLE_SCHEMA_VERSION = 2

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
      <category value="hotspot" label="Hotspot (BY q&lt;=0.05)" symbol="0" render="true"/>
      <category value="coldspot" label="Coldspot (BY q&lt;=0.05)" symbol="1" render="true"/>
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

FROZEN_PHASE3_EVAL = "data/interim/phase3/evaluate_final_81ce502b28159edf/manifest.json"
FROZEN_PHASE4_CHANGE = "data/interim/phase4/change_35c398f9121d46fd/manifest.json"
FROZEN_PHASE5_GATE = "data/interim/phase5/gate_f5ebbf33e596bc0e/manifest.json"

REQUIRED_MANIFEST_STAGES = {
    "phase3_eval": "phase3.evaluate_final",
    "phase4_change": "phase4.change",
    "gate": "phase5.gate",
    "thermal": "phase5.thermal_acquire_v2",
    "grid": "phase5.grid_v2",
    "associations": "phase5.associations_v2",
    "spatial_stats": "phase5.spatial_stats_v2",
    "sensitivity": "phase5.l9_sensitivity_v2",
    "figures": "phase5.figures_v2",
}

REQUIRED_RASTER_IDS = {
    "ae_2019_class",
    "ae_2024_class",
    "s2_2019_class",
    "s2_2024_class",
    "ae_gain",
    "s2_gain",
    "mask_C",
    "lst_2019_l8_c",
    "lst_2024_l8_c",
    "anomaly_2019_l8_c",
    "anomaly_2024_l8_c",
    "raw_lst_diff_l8_c",
    "anomaly_diff_l8_c",
    "obs_count_2019_l8",
    "obs_count_2024_l8",
    "common_valid_mask_l8",
    "alphaearth_angle_rad",
    "lst_2024_l9_c",
    "lst_2024_pooled_c",
}
REQUIRED_VECTOR_IDS = {"grid_500m_thermal", "hotspots_gi_star_500m"}
REQUIRED_TABLE_IDS = {
    "learning_curves",
    "paired_block_bootstrap",
    "class_area",
    "built_up",
    "transitions",
    "grid_500m_thermal_csv",
    "associations",
    "associations_sensitivity",
    "global_morans_i",
    "l9_sensitivity",
    "l9_associations",
}

VECTOR_REQUIRED_COLUMNS = {
    "grid_500m_thermal": [
        "grid_id",
        "eligible",
        "exclusion_reason",
        "clipped_fraction",
        "joint_coverage",
        "thermal_area_m2",
        "lc_area_m2",
        "embedding_area_m2",
        "joint_support_area_m2",
        "ae_built_delta",
        "s2_built_delta",
        "mean_embedding_angle",
        "lst_2019_c",
        "lst_2024_c",
        "anomaly_diff_c",
    ],
    "hotspots_gi_star_500m": [
        "grid_id",
        "mean_embedding_angle_gi_star",
        "mean_embedding_angle_q",
        "mean_embedding_angle_dir",
        "anomaly_diff_c_gi_star",
        "anomaly_diff_c_q",
        "anomaly_diff_c_dir",
    ],
}


def _resolve_bundle_path(bundle_dir: Path, rel: str, *, allow_external: bool = False) -> Path:
    if not isinstance(rel, str) or not rel.strip():
        raise ValueError(f"Invalid empty bundle artifact path: {rel!r}")
    if rel.endswith((".joblib", ".pkl", ".pickle")):
        raise ValueError(f"Model artifacts are forbidden in dashboard bundle: {rel}")
    p_rel = Path(rel)
    if p_rel.is_absolute() or ":" in rel or rel.startswith(("/", "\\")):
        raise ValueError(f"Absolute or URI-like paths are forbidden in portable bundle: {rel!r}")
    resolved = (bundle_dir / p_rel).resolve()
    bundle_root = bundle_dir.resolve()
    if not allow_external and not resolved.is_relative_to(bundle_root):
        raise ValueError(f"Portable bundle path escapes bundle root: {rel!r}")
    return resolved


def _check_raster(path: Path) -> dict:
    with rasterio.open(path) as src:
        if src.crs is None or src.crs.to_epsg() != 32643:
            raise ValueError(f"Expected EPSG:32643 in {path}, got {src.crs}")
        arr = src.read(1)
        if arr.size == 0:
            raise ValueError(f"Empty raster data in {path}")
        return {
            "kind": "raster",
            "crs": "EPSG:32643",
            "shape": [int(src.height), int(src.width)],
            "transform": [float(v) for v in list(src.transform)[:6]],
            "bounds": [float(v) for v in list(src.bounds)],
            "dtype": str(src.dtypes[0]),
            "nodata": None if src.nodata is None else float(src.nodata),
            "sha256": sha256_file(path),
            "bytes": int(path.stat().st_size),
        }


def _check_vector(path: Path, layer: str, required_columns: list[str]) -> dict:
    avail = [row[0] for row in pyogrio.list_layers(path)]
    if layer not in avail:
        raise ValueError(f"Layer {layer!r} not found in {path} (available={avail})")
    gdf = gpd.read_file(path, layer=layer)
    if gdf.crs is None or gdf.crs.to_epsg() != 32643:
        raise ValueError(f"Expected EPSG:32643 in {path}:{layer}, got {gdf.crs}")
    missing_cols = [c for c in required_columns if c not in gdf.columns]
    if missing_cols:
        raise ValueError(f"Missing required columns {missing_cols} in {path}:{layer}")
    if len(gdf) == 0:
        raise ValueError(f"Empty vector layer {path}:{layer}")
    return {
        "kind": "vector",
        "layer": layer,
        "crs": "EPSG:32643",
        "features": int(len(gdf)),
        "columns": [str(c) for c in gdf.columns if c != "geometry"],
        "required_columns": list(required_columns),
        "geometry_types": sorted({str(g) for g in gdf.geometry.geom_type.dropna().unique()}),
        "sha256": sha256_file(path),
        "bytes": int(path.stat().st_size),
    }


def _check_table(path: Path) -> dict:
    df = pd.read_csv(path)
    if len(df) == 0 or len(df.columns) == 0:
        raise ValueError(f"Empty CSV table: {path}")
    return {
        "kind": "table",
        "rows": int(len(df)),
        "columns": [str(c) for c in df.columns],
        "sha256": sha256_file(path),
        "bytes": int(path.stat().st_size),
    }


def _linked_output(settings, doc: dict, suffix: str) -> Path:
    matches = [settings.local(r["path"]) for r in doc["outputs"] if r["path"].endswith(suffix)]
    if len(matches) != 1:
        raise ValueError(
            f"Expected single registered output ending with {suffix} in {doc['stage']}, got {len(matches)}"
        )
    return matches[0]


def discover_phase5_v2_manifest(settings, stage_short: str) -> Path:
    """Locate the newest real PASSED v2 manifest for a Phase 5 stage."""
    candidates = sorted(
        settings.local("data/interim/phase5").glob(f"{stage_short}_*/manifest.json"),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    for cand in candidates:
        try:
            doc = verify_stage(settings, cand, stage_short)
        except Exception:
            continue
        if doc.get("data_status") in ("real", "diagnostic"):
            return cand
    raise FileNotFoundError(
        f"No valid PASSED v2 manifest found for Phase 5 stage {stage_short!r} in data/interim/phase5"
    )


def validate_bundle_index(settings, index_path: Path) -> dict:
    """Strictly validate schema, real raster/vector/table readability, CRS, geometry, styles, and lineage."""
    if not index_path.is_file():
        raise FileNotFoundError(f"Bundle index does not exist: {index_path}")
    try:
        doc = json.loads(index_path.read_text("utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise ValueError(f"Malformed JSON in bundle index {index_path}: {exc}") from exc

    if not isinstance(doc, dict):
        raise ValueError("Bundle index root must be a JSON object")

    required_top = {
        "schema_version",
        "portable",
        "project_title",
        "years",
        "study_area_km2",
        "boundary_sha256",
        "independent_validation",
        "manifests",
        "rasters",
        "vectors",
        "tables",
        "styles",
        "figures",
    }
    missing_top = required_top - set(doc)
    if missing_top:
        raise ValueError(f"Bundle index missing required fields: {sorted(missing_top)}")
    if doc.get("schema_version") != BUNDLE_SCHEMA_VERSION:
        raise ValueError(
            f"Unsupported Phase 6 bundle schema_version {doc.get('schema_version')!r}; expected {BUNDLE_SCHEMA_VERSION}"
        )
    if doc.get("portable") is not True:
        raise ValueError(
            "Phase 6 v2 bundle must declare portable=true with relative internal paths"
        )
    if doc.get("independent_validation") != "REFERENCE_GROUND_TRUTH_UNAVAILABLE":
        raise ValueError("Bundle must explicitly record REFERENCE_GROUND_TRUTH_UNAVAILABLE")

    bundle_dir = index_path.parent
    manifests_meta = doc.get("manifests")
    if not isinstance(manifests_meta, dict) or not REQUIRED_MANIFEST_STAGES.keys() <= set(
        manifests_meta
    ):
        raise ValueError(
            f"Bundle manifests must include all required keys {sorted(REQUIRED_MANIFEST_STAGES)}"
        )

    # Validate bundled manifests and check v2 stage identities & lineage
    manifest_docs: dict[str, dict] = {}
    manifest_hashes: dict[str, str] = {}
    output_hash_registry: dict[str, set[str]] = {}
    for key, expected_stage in REQUIRED_MANIFEST_STAGES.items():
        mentry = manifests_meta[key]
        if not isinstance(mentry, dict) or not {
            "path",
            "sha256",
            "bytes",
            "run_id",
            "stage",
        } <= set(mentry):
            raise ValueError(f"Malformed manifest entry for {key!r}")
        mp = _resolve_bundle_path(bundle_dir, mentry["path"])
        if not mp.is_file():
            raise FileNotFoundError(f"Missing bundled manifest for {key!r}: {mentry['path']}")
        if mp.stat().st_size != mentry["bytes"]:
            raise ValueError(f"Manifest byte size mismatch for {key!r}")
        mhash = sha256_file(mp)
        if mhash != mentry["sha256"]:
            raise ValueError(f"Manifest sha256 mismatch for {key!r}")
        try:
            mdoc = json.loads(mp.read_text("utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError) as exc:
            raise ValueError(f"Malformed bundled manifest JSON {key!r}: {exc}") from exc
        if mdoc.get("stage") != expected_stage:
            raise ValueError(
                f"Stale or mismatched manifest stage for {key!r}: got {mdoc.get('stage')!r}, expected {expected_stage!r}"
            )
        if mdoc.get("status") != "PASSED":
            raise ValueError(f"Manifest {key!r} is not PASSED: {mdoc.get('status')!r}")
        if mdoc.get("run_id") != mentry["run_id"]:
            raise ValueError(f"Manifest run_id mismatch for {key!r}")
        manifest_docs[key] = mdoc
        manifest_hashes[key] = mhash
        output_hash_registry[key] = {o["sha256"] for o in mdoc.get("outputs", []) if "sha256" in o}

    # Verify Phase 5 v2 upstream hash linkage inside bundled manifests
    p5_links = [
        ("grid", "thermal"),
        ("associations", "grid"),
        ("spatial_stats", "grid"),
        ("sensitivity", "thermal"),
        ("sensitivity", "grid"),
        ("figures", "thermal"),
        ("figures", "grid"),
        ("figures", "associations"),
        ("figures", "spatial_stats"),
    ]
    for child, parent in p5_links:
        child_input_hashes = {i.get("sha256") for i in manifest_docs[child].get("inputs", [])}
        if manifest_hashes[parent] not in child_input_hashes:
            raise ValueError(
                f"Lineage mismatch: manifest {child!r} inputs do not link to {parent!r} hash"
            )

    all_phase5_output_hashes = set().union(
        *(
            output_hash_registry[k]
            for k in ("thermal", "grid", "associations", "spatial_stats", "sensitivity", "figures")
        )
    )

    seen_ids: dict[str, set[str]] = {}
    layer_ids: set[str] = set()
    layer_qml_refs: list[tuple[str, str]] = []

    # 1. Rasters
    rasters = doc.get("rasters")
    if not isinstance(rasters, list) or not rasters:
        raise ValueError("Bundle rasters must be a non-empty list")
    seen_ids["rasters"] = set()
    grid_signatures: dict[str, tuple] = {}
    for item in rasters:
        if not isinstance(item, dict):
            raise ValueError("Raster entry must be an object")
        req = {
            "id",
            "path",
            "units",
            "crs",
            "shape",
            "transform",
            "bounds",
            "dtype",
            "nodata",
            "sha256",
            "bytes",
        }
        if not req <= set(item):
            raise ValueError(f"Raster entry missing required fields: {sorted(req - set(item))}")
        lid = str(item["id"]).strip()
        if not lid or lid in seen_ids["rasters"]:
            raise ValueError(f"Missing or duplicate raster id: {item.get('id')!r}")
        seen_ids["rasters"].add(lid)
        layer_ids.add(lid)
        if item.get("qml"):
            layer_qml_refs.append((lid, str(item["qml"])))

        p = _resolve_bundle_path(bundle_dir, item["path"])
        if not p.is_file():
            raise FileNotFoundError(f"Missing registered bundle artifact: {item['path']}")
        if p.stat().st_size != item["bytes"]:
            raise ValueError(f"Byte count mismatch for {item['path']}")
        if sha256_file(p) != item["sha256"]:
            raise ValueError(f"Checksum mismatch for {item['path']}")

        # Open and inspect actual GeoTIFF
        with rasterio.open(p) as src:
            if src.count < 1:
                raise ValueError(f"Raster {item['path']} has no bands")
            if src.crs is None or src.crs.to_epsg() != 32643 or item["crs"] != "EPSG:32643":
                raise ValueError(
                    f"CRS mismatch for {item['path']}: actual={src.crs}, declared={item['crs']}"
                )
            if [int(src.height), int(src.width)] != item["shape"]:
                raise ValueError(
                    f"Raster shape mismatch for {item['path']}: actual={[src.height, src.width]}, declared={item['shape']}"
                )
            if str(src.dtypes[0]) != str(item["dtype"]):
                raise ValueError(
                    f"Raster dtype mismatch for {item['path']}: actual={src.dtypes[0]}, declared={item['dtype']}"
                )
            actual_tx = [float(v) for v in list(src.transform)[:6]]
            if not np.allclose(actual_tx, item["transform"], atol=1e-6, rtol=0.0):
                raise ValueError(f"Raster affine transform mismatch for {item['path']}")
            actual_bounds = [float(v) for v in list(src.bounds)]
            if not np.allclose(actual_bounds, item["bounds"], atol=1e-3, rtol=0.0):
                raise ValueError(f"Raster bounds mismatch for {item['path']}")
            actual_nd = None if src.nodata is None else float(src.nodata)
            decl_nd = None if item["nodata"] is None else float(item["nodata"])
            if (actual_nd is None) != (decl_nd is None) or (
                actual_nd is not None and not np.isclose(actual_nd, decl_nd, atol=1e-6)
            ):
                raise ValueError(f"Raster nodata mismatch for {item['path']}")
            _ = src.read(1)

            grid_key = "30m" if abs(actual_tx[0] - 30.0) < 1e-3 else "10m"
            sig = (tuple(item["shape"]), tuple(round(x, 6) for x in actual_tx))
            if grid_key in grid_signatures and grid_signatures[grid_key] != sig:
                raise ValueError(f"Inconsistent {grid_key} raster grid geometry on {lid}")
            grid_signatures[grid_key] = sig

        if item.get("source_stage") == "phase5" and item["sha256"] not in all_phase5_output_hashes:
            raise ValueError(
                f"Phase 5 raster {lid!r} hash not registered by bundled Phase 5 v2 manifests"
            )

    if not REQUIRED_RASTER_IDS <= seen_ids["rasters"]:
        raise ValueError(
            f"Missing required raster IDs: {sorted(REQUIRED_RASTER_IDS - seen_ids['rasters'])}"
        )

    # 2. Vectors
    vectors = doc.get("vectors")
    if not isinstance(vectors, list) or not vectors:
        raise ValueError("Bundle vectors must be a non-empty list")
    seen_ids["vectors"] = set()
    for item in vectors:
        if not isinstance(item, dict):
            raise ValueError("Vector entry must be an object")
        req = {"id", "path", "layer", "crs", "features", "required_columns", "sha256", "bytes"}
        if not req <= set(item):
            raise ValueError(f"Vector entry missing required fields: {sorted(req - set(item))}")
        lid = str(item["id"]).strip()
        if not lid or lid in seen_ids["vectors"] or lid in layer_ids:
            raise ValueError(f"Missing or duplicate vector id: {item.get('id')!r}")
        seen_ids["vectors"].add(lid)
        layer_ids.add(lid)
        if item.get("qml"):
            layer_qml_refs.append((lid, str(item["qml"])))

        p = _resolve_bundle_path(bundle_dir, item["path"])
        if not p.is_file():
            raise FileNotFoundError(f"Missing registered vector artifact: {item['path']}")
        if p.stat().st_size != item["bytes"] or sha256_file(p) != item["sha256"]:
            raise ValueError(f"Vector byte/checksum mismatch for {item['path']}")

        avail = [row[0] for row in pyogrio.list_layers(p)]
        if item["layer"] not in avail:
            raise ValueError(f"Missing layer {item['layer']!r} in {item['path']} (found {avail})")
        gdf = gpd.read_file(p, layer=item["layer"])
        if gdf.crs is None or gdf.crs.to_epsg() != 32643 or item["crs"] != "EPSG:32643":
            raise ValueError(f"Vector CRS mismatch in {item['path']}:{item['layer']}: {gdf.crs}")
        if int(len(gdf)) != int(item["features"]) or len(gdf) == 0:
            raise ValueError(f"Vector feature count mismatch in {item['path']}:{item['layer']}")
        missing_cols = [c for c in item["required_columns"] if c not in gdf.columns]
        if missing_cols:
            raise ValueError(f"Vector missing required columns {missing_cols} in {lid}")
        if lid in VECTOR_REQUIRED_COLUMNS:
            req_contract = [c for c in VECTOR_REQUIRED_COLUMNS[lid] if c not in gdf.columns]
            if req_contract:
                raise ValueError(f"Vector {lid} violates schema contract, missing {req_contract}")
        if item["sha256"] not in all_phase5_output_hashes:
            raise ValueError(f"Vector {lid!r} hash not registered by bundled Phase 5 v2 manifests")

    if not REQUIRED_VECTOR_IDS <= seen_ids["vectors"]:
        raise ValueError(
            f"Missing required vector IDs: {sorted(REQUIRED_VECTOR_IDS - seen_ids['vectors'])}"
        )

    # 3. Tables
    tables = doc.get("tables")
    if not isinstance(tables, list) or not tables:
        raise ValueError("Bundle tables must be a non-empty list")
    seen_ids["tables"] = set()
    for item in tables:
        if not isinstance(item, dict) or not {
            "id",
            "path",
            "rows",
            "columns",
            "sha256",
            "bytes",
        } <= set(item):
            raise ValueError("Malformed table entry in bundle index")
        tid = str(item["id"]).strip()
        if not tid or tid in seen_ids["tables"]:
            raise ValueError(f"Missing or duplicate table id: {item.get('id')!r}")
        seen_ids["tables"].add(tid)
        p = _resolve_bundle_path(bundle_dir, item["path"])
        if not p.is_file():
            raise FileNotFoundError(f"Missing registered table artifact: {item['path']}")
        if p.stat().st_size != item["bytes"] or sha256_file(p) != item["sha256"]:
            raise ValueError(f"Table byte/checksum mismatch for {item['path']}")
        df = pd.read_csv(p)
        if int(len(df)) != int(item["rows"]) or len(df) == 0:
            raise ValueError(f"Table row count mismatch for {item['path']}")
        if list(df.columns) != list(item["columns"]):
            raise ValueError(f"Table schema columns mismatch for {item['path']}")
        if item.get("source_stage") == "phase5" and item["sha256"] not in all_phase5_output_hashes:
            raise ValueError(
                f"Phase 5 table {tid!r} hash not registered by bundled Phase 5 v2 manifests"
            )

    if not REQUIRED_TABLE_IDS <= seen_ids["tables"]:
        raise ValueError(
            f"Missing required table IDs: {sorted(REQUIRED_TABLE_IDS - seen_ids['tables'])}"
        )

    # 4. Styles (must validate XML and referenced layer IDs)
    styles = doc.get("styles")
    if not isinstance(styles, list) or not styles:
        raise ValueError("Bundle styles must be a non-empty list")
    style_by_name: dict[str, dict] = {}
    seen_ids["styles"] = set()
    for sitem in styles:
        if not isinstance(sitem, dict) or not {
            "id",
            "path",
            "applies_to",
            "sha256",
            "bytes",
        } <= set(sitem):
            raise ValueError("Malformed style entry in bundle index")
        sid = str(sitem["id"]).strip()
        if not sid or sid in seen_ids["styles"]:
            raise ValueError(f"Missing or duplicate style id: {sitem.get('id')!r}")
        seen_ids["styles"].add(sid)
        p = _resolve_bundle_path(bundle_dir, sitem["path"])
        if not p.is_file():
            raise FileNotFoundError(f"Missing registered style artifact: {sitem['path']}")
        if p.stat().st_size != sitem["bytes"] or sha256_file(p) != sitem["sha256"]:
            raise ValueError(f"Style byte/checksum mismatch for {sitem['path']}")
        root_xml = ET.fromstring(p.read_text("utf-8"))
        if root_xml.tag != "qgis":
            raise ValueError(f"Invalid QGIS QML XML root tag in {sitem['path']}: {root_xml.tag!r}")
        targets = sitem["applies_to"]
        if not isinstance(targets, list) or not targets:
            raise ValueError(f"Style {sid!r} must apply to at least one layer")
        unknown_targets = [t for t in targets if t not in layer_ids]
        if unknown_targets:
            raise ValueError(f"Style {sid!r} references nonexistent layer(s): {unknown_targets}")
        style_by_name[p.name] = sitem
        style_by_name[sid] = sitem

    for lid, qml_ref in layer_qml_refs:
        if qml_ref not in style_by_name:
            raise ValueError(f"Layer {lid!r} references unregistered QML style {qml_ref!r}")
        if lid not in style_by_name[qml_ref]["applies_to"]:
            raise ValueError(f"Style {qml_ref!r} does not list layer {lid!r} in applies_to")

    # 5. Figures
    figures = doc.get("figures")
    if not isinstance(figures, list) or not figures:
        raise ValueError("Bundle figures must be a non-empty list")
    seen_ids["figures"] = set()
    for fitem in figures:
        if not isinstance(fitem, dict) or not {"id", "path", "sha256", "bytes"} <= set(fitem):
            raise ValueError("Malformed figure entry in bundle index")
        fid = str(fitem["id"]).strip()
        if not fid or fid in seen_ids["figures"]:
            raise ValueError(f"Missing or duplicate figure id: {fitem.get('id')!r}")
        seen_ids["figures"].add(fid)
        p = _resolve_bundle_path(bundle_dir, fitem["path"])
        if not p.is_file():
            raise FileNotFoundError(f"Missing figure artifact: {fitem['path']}")
        if p.stat().st_size != fitem["bytes"] or sha256_file(p) != fitem["sha256"]:
            raise ValueError(f"Figure byte/checksum mismatch for {fitem['path']}")
        if p.read_bytes()[:8] != b"\x89PNG\r\n\x1a\n":
            raise ValueError(f"Figure {fitem['path']} is not a valid PNG image")

    return doc


def build_phase6_bundle(
    settings,
    *,
    out_rel: str = "outputs/maps/phase6_v2",
    gate_manifest: Path | None = None,
    thermal_manifest: Path | None = None,
    grid_manifest: Path | None = None,
    associations_manifest: Path | None = None,
    spatial_stats_manifest: Path | None = None,
    sensitivity_manifest: Path | None = None,
    figures_manifest: Path | None = None,
) -> Path:
    """Create a self-contained portable Phase 6 QGIS bundle, styles, and dashboard index."""
    out_dir = settings.local(out_rel)
    styles_dir = out_dir / "styles"
    rasters_dir = out_dir / "rasters"
    vectors_dir = out_dir / "vectors"
    tables_dir = out_dir / "tables"
    figures_dir = out_dir / "figures"
    manifests_dir = out_dir / "manifests"
    for d in (styles_dir, rasters_dir, vectors_dir, tables_dir, figures_dir, manifests_dir):
        d.mkdir(parents=True, exist_ok=True)

    qml_class = styles_dir / "landcover_4class.qml"
    qml_hotspot = styles_dir / "gi_star_hotspots.qml"
    qml_class.write_text(QML_CLASS_STYLE, encoding="utf-8")
    qml_hotspot.write_text(QML_HOTSPOT_STYLE, encoding="utf-8")

    # Resolve & verify upstream manifests without hardcoding Phase 5 run IDs
    p3_eval_path = settings.local(FROZEN_PHASE3_EVAL)
    p4_chg_path = settings.local(FROZEN_PHASE4_CHANGE)
    verify_manifest(settings, p3_eval_path)
    verify_manifest(settings, p4_chg_path)

    p5_paths = {
        "gate": gate_manifest or settings.local(FROZEN_PHASE5_GATE),
        "thermal": thermal_manifest or discover_phase5_v2_manifest(settings, "thermal_acquire_v2"),
        "grid": grid_manifest or discover_phase5_v2_manifest(settings, "grid_v2"),
        "associations": associations_manifest
        or discover_phase5_v2_manifest(settings, "associations_v2"),
        "spatial_stats": spatial_stats_manifest
        or discover_phase5_v2_manifest(settings, "spatial_stats_v2"),
        "sensitivity": sensitivity_manifest
        or discover_phase5_v2_manifest(settings, "l9_sensitivity_v2"),
        "figures": figures_manifest or discover_phase5_v2_manifest(settings, "figures_v2"),
    }

    p5_docs: dict[str, dict] = {}
    for k, mpath in p5_paths.items():
        expected_short = (
            "gate" if k == "gate" else REQUIRED_MANIFEST_STAGES[k].removeprefix("phase5.")
        )
        p5_docs[k] = verify_stage(settings, mpath, expected_short)

    all_manifest_paths = {"phase3_eval": p3_eval_path, "phase4_change": p4_chg_path, **p5_paths}
    manifest_entries: dict[str, dict] = {}
    for mkey, src_mpath in all_manifest_paths.items():
        dst_mpath = manifests_dir / f"{mkey}_manifest.json"
        shutil.copy2(src_mpath, dst_mpath)
        mdoc = json.loads(dst_mpath.read_text("utf-8"))
        manifest_entries[mkey] = {
            "path": dst_mpath.relative_to(out_dir).as_posix(),
            "source_relpath": src_mpath.resolve().relative_to(settings.root.resolve()).as_posix(),
            "run_id": mdoc["run_id"],
            "stage": mdoc["stage"],
            "sha256": sha256_file(dst_mpath),
            "bytes": int(dst_mpath.stat().st_size),
        }

    t_doc = p5_docs["thermal"]
    g_doc = p5_docs["grid"]
    a_doc = p5_docs["associations"]
    s_doc = p5_docs["spatial_stats"]
    l9_doc = p5_docs["sensitivity"]
    fig_doc = p5_docs["figures"]

    raster_sources = [
        (
            "ae_2019_class",
            settings.local("outputs/maps/phase3/maps_7b9e16d6c2916129/2019_alphaearth_class.tif"),
            "class_code",
            "landcover_4class.qml",
            "phase3",
        ),
        (
            "ae_2024_class",
            settings.local("outputs/maps/phase3/maps_7b9e16d6c2916129/2024_alphaearth_class.tif"),
            "class_code",
            "landcover_4class.qml",
            "phase3",
        ),
        (
            "s2_2019_class",
            settings.local("outputs/maps/phase3/maps_7b9e16d6c2916129/2019_sentinel_class.tif"),
            "class_code",
            "landcover_4class.qml",
            "phase3",
        ),
        (
            "s2_2024_class",
            settings.local("outputs/maps/phase3/maps_7b9e16d6c2916129/2024_sentinel_class.tif"),
            "class_code",
            "landcover_4class.qml",
            "phase3",
        ),
        (
            "ae_gain",
            settings.local("outputs/maps/phase4/change_35c398f9121d46fd/alphaearth_gain.tif"),
            "binary_flag",
            None,
            "phase4",
        ),
        (
            "s2_gain",
            settings.local("outputs/maps/phase4/change_35c398f9121d46fd/sentinel_gain.tif"),
            "binary_flag",
            None,
            "phase4",
        ),
        (
            "mask_C",
            settings.local("outputs/maps/phase4/change_35c398f9121d46fd/mask_C.tif"),
            "binary_flag",
            None,
            "phase4",
        ),
        (
            "lst_2019_l8_c",
            _linked_output(settings, t_doc, "lst_2019_l8_c.tif"),
            "Celsius",
            None,
            "phase5",
        ),
        (
            "lst_2024_l8_c",
            _linked_output(settings, t_doc, "lst_2024_l8_c.tif"),
            "Celsius",
            None,
            "phase5",
        ),
        (
            "anomaly_2019_l8_c",
            _linked_output(settings, t_doc, "anomaly_2019_l8_c.tif"),
            "Celsius",
            None,
            "phase5",
        ),
        (
            "anomaly_2024_l8_c",
            _linked_output(settings, t_doc, "anomaly_2024_l8_c.tif"),
            "Celsius",
            None,
            "phase5",
        ),
        (
            "raw_lst_diff_l8_c",
            _linked_output(settings, t_doc, "raw_lst_diff_l8_c.tif"),
            "Celsius",
            None,
            "phase5",
        ),
        (
            "anomaly_diff_l8_c",
            _linked_output(settings, t_doc, "anomaly_diff_l8_c.tif"),
            "Celsius",
            None,
            "phase5",
        ),
        (
            "obs_count_2019_l8",
            _linked_output(settings, t_doc, "obs_count_2019_l8.tif"),
            "days",
            None,
            "phase5",
        ),
        (
            "obs_count_2024_l8",
            _linked_output(settings, t_doc, "obs_count_2024_l8.tif"),
            "days",
            None,
            "phase5",
        ),
        (
            "common_valid_mask_l8",
            _linked_output(settings, t_doc, "common_valid_mask_l8.tif"),
            "binary_flag",
            None,
            "phase5",
        ),
        (
            "alphaearth_angle_rad",
            _linked_output(settings, t_doc, "alphaearth_angle_2019_2024_rad.tif"),
            "radians",
            None,
            "phase5",
        ),
        (
            "lst_2024_l9_c",
            _linked_output(settings, t_doc, "lst_2024_l9_c.tif"),
            "Celsius",
            None,
            "phase5",
        ),
        (
            "lst_2024_pooled_c",
            _linked_output(settings, t_doc, "lst_2024_pooled_c.tif"),
            "Celsius",
            None,
            "phase5",
        ),
    ]
    rasters = []
    for rid, src_path, units, qml, src_stage in raster_sources:
        dst_path = rasters_dir / f"{rid}.tif"
        shutil.copy2(src_path, dst_path)
        meta = _check_raster(dst_path)
        rasters.append(
            {
                "id": rid,
                "path": dst_path.relative_to(out_dir).as_posix(),
                "units": units,
                "qml": qml,
                "source_stage": src_stage,
                **meta,
            }
        )

    vector_sources = [
        (
            "grid_500m_thermal",
            _linked_output(settings, g_doc, "grid_500m_thermal.gpkg"),
            "grid_500m_thermal",
            None,
        ),
        (
            "hotspots_gi_star_500m",
            _linked_output(settings, s_doc, "hotspots_gi_star_500m.gpkg"),
            "hotspots_gi_star_500m",
            "gi_star_hotspots.qml",
        ),
    ]
    vectors = []
    for vid, src_path, layer, qml in vector_sources:
        dst_path = vectors_dir / f"{vid}.gpkg"
        shutil.copy2(src_path, dst_path)
        meta = _check_vector(dst_path, layer, VECTOR_REQUIRED_COLUMNS[vid])
        vectors.append(
            {
                "id": vid,
                "path": dst_path.relative_to(out_dir).as_posix(),
                "qml": qml,
                "source_stage": "phase5",
                **meta,
            }
        )

    table_sources = [
        (
            "learning_curves",
            settings.local(
                "data/interim/phase3/evaluate_final_81ce502b28159edf/learning_curves.csv"
            ),
            "phase3",
        ),
        (
            "paired_block_bootstrap",
            settings.local(
                "data/interim/phase3/evaluate_final_81ce502b28159edf/paired_block_bootstrap.csv"
            ),
            "phase3",
        ),
        (
            "class_area",
            settings.local("data/interim/phase4/change_35c398f9121d46fd/class_area.csv"),
            "phase4",
        ),
        (
            "built_up",
            settings.local("data/interim/phase4/change_35c398f9121d46fd/built_up.csv"),
            "phase4",
        ),
        (
            "transitions",
            settings.local("data/interim/phase4/change_35c398f9121d46fd/transitions.csv"),
            "phase4",
        ),
        (
            "grid_500m_thermal_csv",
            _linked_output(settings, g_doc, "grid_500m_thermal.csv"),
            "phase5",
        ),
        (
            "associations",
            _linked_output(settings, a_doc, "associations_primary_secondary.csv"),
            "phase5",
        ),
        (
            "associations_sensitivity",
            _linked_output(settings, a_doc, "associations_block_sensitivity.csv"),
            "phase5",
        ),
        ("global_morans_i", _linked_output(settings, s_doc, "global_morans_i.csv"), "phase5"),
        (
            "l9_sensitivity",
            _linked_output(settings, l9_doc, "landsat9_2024_sensitivity.csv"),
            "phase5",
        ),
        (
            "l9_associations",
            _linked_output(settings, l9_doc, "landsat9_2024_associations.csv"),
            "phase5",
        ),
    ]
    tables = []
    for tid, src_path, src_stage in table_sources:
        dst_path = tables_dir / f"{tid}.csv"
        shutil.copy2(src_path, dst_path)
        meta = _check_table(dst_path)
        tables.append(
            {
                "id": tid,
                "path": dst_path.relative_to(out_dir).as_posix(),
                "source_stage": src_stage,
                **meta,
            }
        )

    styles = [
        {
            "id": "landcover_4class",
            "path": qml_class.relative_to(out_dir).as_posix(),
            "applies_to": ["ae_2019_class", "ae_2024_class", "s2_2019_class", "s2_2024_class"],
            "sha256": sha256_file(qml_class),
            "bytes": int(qml_class.stat().st_size),
        },
        {
            "id": "gi_star_hotspots",
            "path": qml_hotspot.relative_to(out_dir).as_posix(),
            "applies_to": ["hotspots_gi_star_500m"],
            "sha256": sha256_file(qml_hotspot),
            "bytes": int(qml_hotspot.stat().st_size),
        },
    ]

    fig_sources = [
        settings.local(o["path"]) for o in fig_doc["outputs"] if o["path"].endswith(".png")
    ]
    figures = []
    for src_fig in sorted(fig_sources):
        dst_fig = figures_dir / src_fig.name
        shutil.copy2(src_fig, dst_fig)
        figures.append(
            {
                "id": dst_fig.stem,
                "path": dst_fig.relative_to(out_dir).as_posix(),
                "sha256": sha256_file(dst_fig),
                "bytes": int(dst_fig.stat().st_size),
            }
        )

    bundle = {
        "schema_version": BUNDLE_SCHEMA_VERSION,
        "portable": True,
        "project_title": settings.values["project"]["title"],
        "years": list(settings.years),
        "study_area_km2": 711.5943,
        "boundary_sha256": sha256_file(settings.boundary),
        "independent_validation": "REFERENCE_GROUND_TRUTH_UNAVAILABLE",
        "manifests": manifest_entries,
        "rasters": rasters,
        "vectors": vectors,
        "tables": tables,
        "styles": styles,
        "figures": figures,
    }

    bundle_path = out_dir / "phase6_bundle_index.json"
    qgis_path = out_dir / "qgis_phase6_layer_index.json"
    write_json(bundle_path, bundle)
    write_json(
        qgis_path,
        {
            "schema_version": BUNDLE_SCHEMA_VERSION,
            "portable": True,
            "crs": "EPSG:32643",
            "styles_dir": "styles",
            "rasters": rasters,
            "vectors": vectors,
            "styles": styles,
        },
    )
    validate_bundle_index(settings, bundle_path)
    return bundle_path
