"""Reusable annual Earth Engine graphs and matched coordinate sampling."""

from dataclasses import dataclass

from ..datasets import EMBEDDING_BANDS
from ..features.spectral import S2_FEATURES
from ..labels.dynamic_world import DW_BANDS, dynamic_world
from ..preprocessing.embeddings import embeddings
from ..preprocessing.sentinel import S2_COUNT_BANDS, sentinel
from .grid import Grid

QA_BANDS = (
    "aoi",
    "alpha_tile_count",
    "alpha_valid",
    "s2_valid",
    "common_features",
    *S2_COUNT_BANDS,
    *DW_BANDS,
    "eligible",
)
PRODUCT_BANDS = {
    "alphaearth": EMBEDDING_BANDS,
    "sentinel": S2_FEATURES,
    "quality": QA_BANDS,
    "analysis": (*S2_FEATURES, *QA_BANDS),
}
NODATA = -9999.0


@dataclass(frozen=True)
class AnnualGraph:
    alphaearth: object
    sentinel: object
    quality: object
    projection: object
    aoi: object

    def product(self, name: str):
        if name == "analysis":
            return self.sentinel.addBands(self.quality).select(list(PRODUCT_BANDS[name]))
        return getattr(self, name).select(list(PRODUCT_BANDS[name]))

    def sample(self, coordinates, *, tile_scale: int = 4, copy_properties: list[str] | None = None):
        """Sample previously approved, uniquely identified coordinates on this exact grid."""
        eligibility = self.quality.select("eligible").eq(1)
        return (
            self.alphaearth.addBands(self.sentinel)
            .addBands(self.quality)
            .updateMask(eligibility)
            .sampleRegions(
                collection=coordinates,
                projection=self.projection,
                geometries=True,
                tileScale=tile_scale,
                properties=copy_properties,
            )
        )


def build_graph(ee, records, grid: Grid, aoi, thresholds, *, scl_only=False):
    projection = grid.projection(ee)

    def assets(key):
        return records[key]["assets"]

    alpha, tile_count = embeddings(ee, assets("alphaearth"), projection)
    sr, counts = sentinel(
        ee,
        assets("sentinel2"),
        assets("cloud_score"),
        projection,
        thresholds,
        use_cloud_score=not scl_only,
    )
    alpha_valid = tile_count.gt(0).rename("alpha_valid")
    s2_valid = sr.select("NDVI").mask().unmask(0, False).gt(0).rename("s2_valid")
    common = alpha_valid.And(s2_valid).rename("common_features")
    proxy, eligible = dynamic_world(ee, assets("dynamic_world"), projection, thresholds, common)
    inside = ee.Image.constant(1).rename("aoi").setDefaultProjection(projection)
    quality = inside.addBands([tile_count, alpha_valid, s2_valid, common, counts, proxy, eligible])
    return AnnualGraph(alpha.clip(aoi), sr.clip(aoi), quality.clip(aoi), projection, aoi)
