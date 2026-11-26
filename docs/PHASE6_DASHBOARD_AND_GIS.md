# Phase 6 — Dashboard and Portable GIS Bundle

**Status:** `PHASE6_COMPLETE` (with `REFERENCE_GROUND_TRUTH_UNAVAILABLE` preserved across all views)

## Deliverables

- **Bundle & QGIS Index Builder:** [gis_bundle.py](../src/bengaluru_gis/reporting/gis_bundle.py)
- **QGIS Layer Index:** `outputs/maps/phase6/qgis_phase6_layer_index.json` (`19` GeoTIFFs, `2` GeoPackages in `EPSG:32643`, plus `.qml` styles in `outputs/maps/phase6/styles/`)
- **Dashboard Manifest Index:** `outputs/maps/phase6/phase6_bundle_index.json` (verifies schema, SHA-256 checksums, CRS, and excludes `.joblib` model files)
- **Streamlit Dashboard:** [app.py](../src/bengaluru_gis/dashboard/app.py) and [data.py](../src/bengaluru_gis/dashboard/data.py) (6 views: Overview, Land-cover explorer, Representation comparison, Urban change, Thermal analysis, Research methods)
- **Visualization Helpers:** [layers.py](../src/bengaluru_gis/visualization/layers.py) and [charts.py](../src/bengaluru_gis/visualization/charts.py)
- **Tests:** [test_phase6.py](../tests/test_phase6.py)

## Launch & Verification Commands

```powershell
# Rebuild and validate the Phase 6 bundle
.\.venv\Scripts\python.exe scripts\phase6.py bundle
.\.venv\Scripts\python.exe scripts\phase6.py validate

# Launch the interactive Streamlit dashboard
.\.venv\Scripts\streamlit.exe run src\bengaluru_gis\dashboard\app.py
```

Verified: `pytest -q` (**139 passed**), `ruff check src tests scripts` (passed).
