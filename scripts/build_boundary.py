"""Reproduce the historical BBMP footprint from the archived DataMeet ward file."""

import argparse
from pathlib import Path

import geopandas as gpd
from shapely.geometry import mapping

from bengaluru_gis.config import load_settings
from bengaluru_gis.provenance import make_manifest, sha256_file, write_json

SOURCE_HASH = "06263e1a1e72fc58844a635c0b95e490962321e8489b476f2379771ce5128633"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    args = parser.parse_args()
    settings = load_settings(args.root)
    source = settings.local("data/boundaries/source/BBMP_oldWards.geojson")
    target = settings.local("data/boundaries/bbmp_2012.geojson")
    if sha256_file(source) != SOURCE_HASH:
        parser.error("Source checksum differs from the archived DataMeet snapshot")
    wards = gpd.read_file(source)
    ward_ids = set(wards["WARD_NO"].astype(int))
    if (
        len(wards) != 198
        or ward_ids != set(range(1, 199))
        or wards.crs.to_epsg() != 4326
        or not wards.is_valid.all()
        or wards.is_empty.any()
    ):
        parser.error("Expected the 198 unique valid BBMP wards in EPSG:4326")
    output = wards.geometry.union_all()
    if not output.is_valid or output.geom_type != "Polygon" or output.is_empty:
        parser.error("Invalid dissolved geometry")
    projected = wards.to_crs(settings.values["spatial"]["crs"])
    geometry = gpd.GeoSeries([output], crs=wards.crs).to_crs(projected.crs).iloc[0]
    if not geometry.is_valid:
        parser.error("Invalid projected geometry")
    area_m2 = geometry.area
    overlap_m2 = projected.area.sum() - area_m2
    if not 650e6 < area_m2 < 760e6 or abs(overlap_m2) > 1:
        parser.error("Footprint area or overlap differs from the audited range")
    properties = {
        "boundary_id": "bbmp_2012_datameet",
        "name": settings.values["boundary"]["name"],
        "source": "DataMeet Municipal Spatial Data, Bangalore Ward Maps 2012",
        "license": "CC BY-SA 2.5 India",
        "vintage": 2012,
        "area_m2_utm43n": area_m2,
    }
    write_json(target, {"type": "Feature", "properties": properties, "geometry": mapping(output)})
    details = {
        **properties,
        "ward_count": len(wards),
        "input_crs": "EPSG:4326",
        "area_crs": "EPSG:32643",
        "output_crs": "EPSG:4326",
        "holes_retained": len(geometry.interiors),
        "invalid_wards": 0,
        "overlap_m2_using_projected_area": overlap_m2,
        "bbox_wsen": list(output.bounds),
        "source_url": "https://raw.githubusercontent.com/datameet/Municipal_Spatial_Data/"
        "master/Bangalore/BBMP_oldWards.geojson",
    }
    manifest = make_manifest(
        settings,
        stage="boundary.dissolve",
        status="PASSED",
        data_status="real",
        inputs=[source],
        outputs=[target],
        details=details,
    )
    write_json(settings.output("provenance", "phase0_boundary.json"), manifest)


if __name__ == "__main__":
    main()
