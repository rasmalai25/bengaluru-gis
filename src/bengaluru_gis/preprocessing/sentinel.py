"""Matched Cloud Score+, native-resolution masking, and daily Sentinel medians."""

from ..acquisition.assets import group_dates, link_cloud_score
from ..datasets import S2_BANDS
from ..features.spectral import REFLECTANCE_SCALE, S2_FEATURES, spectral_features

BANDS_10 = ("B2", "B3", "B4", "B8")
BANDS_20 = ("B5", "B6", "B7", "B8A", "B11", "B12")
S2_COUNT_BANDS = ("s2_native_days", "s2_matched_days", "s2_scl_days", "s2_clear_days")


def _scene(ee, source, qa, projection, threshold, target_m):
    raw10 = source.select(list(BANDS_10))
    raw20 = source.select(list(BANDS_20))
    native10 = raw10.select(0).projection()
    native20 = raw20.select(0).projection()
    scl = source.select("SCL")
    bad = scl.eq(3).Or(scl.eq(8)).Or(scl.eq(9)).Or(scl.eq(10))
    dilated = bad.focalMax(20, "circle", "meters").reproject(scl.projection())
    scl_clear = scl.gte(4).And(scl.lte(7)).And(dilated.Not()).reproject(native10)
    edge = source.select("B8A").mask().And(source.select("B9").mask()).reproject(native10)
    mask10 = raw10.mask().reduce(ee.Reducer.min())
    mask20 = raw20.mask().reduce(ee.Reducer.min())
    native_valid = mask10.And(mask20.reproject(native10)).And(edge)
    scl_valid = native_valid.And(scl_clear).rename("s2_scl_days")
    score_clear = ee.Image.constant(1) if qa is None else qa.select("cs_cdf").gte(threshold)
    clear10 = mask10.And(edge).And(scl_clear).And(score_clear.reproject(native10))
    clear20 = (
        clear10.unmask(0, False)
        .reduceResolution(ee.Reducer.min(), maxPixels=16)
        .reproject(native20)
        .And(mask20)
    )

    def resample(image, clear):
        # Regrid validity separately to suppress interpolation across masked pixels.
        support = clear.unmask(0, False).toFloat().resample("bilinear").reproject(projection)
        # For the 20 m sensitivity, report values at the 20 m grid centers
        # using the same native QA rule. Primary uses the configured 10 m grid.
        return (
            image.updateMask(clear)
            .toFloat()
            .multiply(REFLECTANCE_SCALE)
            .resample("bilinear")
            .reproject(projection)
            .updateMask(support.gte(0.999999))
        )

    image = resample(raw10, clear10).addBands(resample(raw20, clear20))
    image = image.select(list(S2_BANDS)).updateMask(image.mask().reduce(ee.Reducer.min()))
    return (
        image,
        native_valid.reproject(projection).selfMask().rename("s2_native_days"),
        scl_valid.reproject(projection).selfMask(),
    )


def _daily_stack(ee, images, days, name, projection):
    return ee.ImageCollection.fromImages(
        [
            ee.ImageCollection.fromImages([images[row["index"]].select(name) for row in records])
            .mosaic()
            .setDefaultProjection(projection)
            for _, records in days
        ]
    )


def sentinel(ee, records, quality, projection, thresholds, *, use_cloud_score=True):
    matched, _ = link_cloud_score(records, quality)
    qa_by_index = {scene["index"]: item for scene, item in matched}
    included = [
        record for record in records if record["index"] in qa_by_index or not use_cloud_score
    ]
    if not included:
        raise ValueError("No Sentinel-2 scenes with the required Cloud Score+ matches")
    outputs, raw_flags, scl_flags = {}, {}, {}
    for record in records:
        source = ee.Image(record["id"])
        index = record["index"]
        qa = (
            ee.Image(qa_by_index[index]["id"]) if use_cloud_score and index in qa_by_index else None
        )
        image, raw, scl = _scene(ee, source, qa, projection, thresholds["cloud_score_min"], 10)
        outputs[index] = image
        raw_flags[index] = raw
        scl_flags[index] = scl

    all_days = group_dates(records)
    included_days = group_dates(included)
    daily = _daily_stack(ee, outputs, included_days, list(S2_BANDS), projection)
    native_count = _daily_stack(ee, raw_flags, all_days, "s2_native_days", projection).count()
    matched_count = _daily_stack(ee, raw_flags, included_days, "s2_native_days", projection).count()
    scl_count = _daily_stack(ee, scl_flags, included_days, "s2_scl_days", projection).count()
    clear_count = daily.select(S2_BANDS[0]).count()

    def count_band(image, name):
        return image.setDefaultProjection(projection).unmask(0, False).rename(name)

    counts = count_band(native_count, S2_COUNT_BANDS[0]).addBands(
        [
            count_band(matched_count, S2_COUNT_BANDS[1]),
            count_band(scl_count, S2_COUNT_BANDS[2]),
            count_band(clear_count, S2_COUNT_BANDS[3]),
        ]
    )
    median = daily.median().setDefaultProjection(projection)
    median = median.updateMask(counts.select(S2_COUNT_BANDS[3]).gte(thresholds["s2_min_dates"]))
    features = spectral_features(median).select(list(S2_FEATURES))
    return features.updateMask(features.mask().reduce(ee.Reducer.min())), counts
