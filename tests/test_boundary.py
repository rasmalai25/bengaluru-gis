"""Check the published boundary against its real vector provenance."""

import json
import shutil
import subprocess
import sys
from pathlib import Path

import geopandas as gpd
import pytest

from bengaluru_gis.provenance import sha256_file

ROOT = Path(__file__).resolve().parents[1]


def test_rebuild_reviewed_boundary(tmp_path):
    source = ROOT / "data/boundaries/source/BBMP_oldWards.geojson"
    working = tmp_path / "data/boundaries/source"
    working.mkdir(parents=True)
    shutil.copyfile(source, working / source.name)
    subprocess.run(
        [sys.executable, str(ROOT / "scripts/build_boundary.py"), "--root", str(tmp_path)],
        check=True,
    )
    target = tmp_path / "data/boundaries/bbmp_2012.geojson"
    frozen = ROOT / "data/boundaries/bbmp_2012.geojson"
    frame = gpd.read_file(target)
    assert len(frame) == 1 and frame.is_valid.all()
    assert frame.crs.to_epsg() == 4326
    assert frame.geometry.iloc[0].equals(gpd.read_file(frozen).geometry.iloc[0])
    assert frame.to_crs(32643).area.iloc[0] / 1e6 == pytest.approx(711.5943, abs=1e-4)
    record = json.loads((tmp_path / "outputs/provenance/phase0_boundary.json").read_text("utf-8"))
    assert record["status"] == "PASSED" and record["data_status"] == "real"
    assert record["outputs"][0]["sha256"] == sha256_file(target)
    assert record["details"]["ward_count"] == 198
