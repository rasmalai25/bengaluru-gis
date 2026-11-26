"""Annual full-vector alignment and tile overlap diagnostics."""

from ..datasets import EMBEDDING_BANDS


def embeddings(ee, records: list[dict], projection):
    bands = list(EMBEDDING_BANDS)

    def aligned(row):
        image = ee.Image(row["id"]).select(bands)
        full_vector = image.mask().reduce(ee.Reducer.min())
        return image.updateMask(full_vector).reproject(projection)

    images = [aligned(row) for row in sorted(records, key=lambda row: row["index"])]
    collection = ee.ImageCollection.fromImages(images)
    feature_stack = collection.mosaic().setDefaultProjection(projection).toFloat()
    tile_count = collection.select(bands[0]).count().setDefaultProjection(projection)
    tile_count = tile_count.unmask(0, False).rename("alpha_tile_count")
    return feature_stack, tile_count
