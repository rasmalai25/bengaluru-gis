"""Equal-quarter Dynamic World scores and explicitly gated proxy candidates."""

from ..acquisition.assets import group_dates

GROUPS = {
    "built": ("built",),
    "vegetation": ("trees", "grass", "crops", "shrub_and_scrub"),
    "water": ("water",),
    "bare": ("bare",),
    "flooded": ("flooded_vegetation",),
    "snow": ("snow_and_ice",),
}
DW_BANDS = (
    "dw_winner",
    "dw_candidate",
    "dw_days",
    "dw_quarters",
    "dw_probability",
    "dw_margin",
    "dw_agreement",
    "dw_homogeneous",
    "dw_exclusion",
)
EXCLUSIONS = {
    0: "eligible",
    1: "fewer_than_minimum_dates",
    2: "fewer_than_minimum_quarters",
    3: "tied_annual_winner",
    4: "excluded_annual_winner",
    5: "low_probability",
    6: "low_margin",
    7: "low_temporal_agreement",
    8: "mixed_neighborhood",
    9: "missing_paired_features",
}


def _scores(ee, asset, projection):
    image = ee.Image(asset)
    bands = [
        image.select(list(members)).reduce(ee.Reducer.sum()).rename(group)
        for group, members in GROUPS.items()
    ]
    scores = bands[0].addBands(bands[1:]).toFloat()
    return scores.updateMask(scores.mask().reduce(ee.Reducer.min())).reproject(projection)


def _winner(scores):
    array = scores.toArray()
    sorted_scores = array.arraySort()
    return (
        array.arrayArgmax().arrayGet([0]).add(1),
        sorted_scores.arrayGet([5]),
        sorted_scores.arrayGet([5]).subtract(sorted_scores.arrayGet([4])),
    )


def dynamic_world(ee, records, projection, thresholds, common_features):
    daily = [
        (
            day,
            ee.ImageCollection.fromImages([_scores(ee, row["id"], projection) for row in assets])
            .mosaic()
            .setDefaultProjection(projection),
        )
        for day, assets in group_dates(records)
    ]
    images = ee.ImageCollection.fromImages([image for _, image in daily])
    quarters = []
    for quarter in range(4):
        quarter_images = [image for day, image in daily if (int(day[5:7]) - 1) // 3 == quarter]
        if quarter_images:
            quarters.append(
                ee.ImageCollection.fromImages(quarter_images)
                .mean()
                .setDefaultProjection(projection)
            )
    quarterly = ee.ImageCollection.fromImages(quarters)
    annual = quarterly.mean().setDefaultProjection(projection)
    winner, probability, margin = _winner(annual)
    count = images.select("built").count().setDefaultProjection(projection).unmask(0, False)
    quarter_count = (
        quarterly.select("built").count().setDefaultProjection(projection).unmask(0, False)
    )
    hits = []
    for _, image in daily:
        daily_winner, _, daily_margin = _winner(image)
        hits.append(daily_winner.eq(winner).And(daily_margin.gt(0)).rename("hit"))
    agreement = (
        ee.ImageCollection.fromImages(hits)
        .sum()
        .setDefaultProjection(projection)
        .divide(count.max(1))
        .updateMask(count.gt(0))
    )

    # Use an invalid code for missing/tied neighbors. This makes every accepted
    # centre require a complete 3x3 window of the same annual winning group.
    neighborhood_class = winner.where(margin.eq(0), 0).unmask(0, False).reproject(projection)
    kernel = ee.Kernel.square(1, "pixels", False)
    low = neighborhood_class.reduceNeighborhood(ee.Reducer.min(), kernel)
    high = neighborhood_class.reduceNeighborhood(ee.Reducer.max(), kernel)
    homogeneous = (
        neighborhood_class.gt(0).And(low.eq(neighborhood_class)).And(high.eq(neighborhood_class))
    )
    rules = (
        count.gte(thresholds["dw_min_dates"]),
        quarter_count.gte(thresholds["dw_min_quarters"]),
        margin.gt(0),
        winner.lte(4),
        probability.gte(thresholds["dw_min_probability"]),
        margin.gte(thresholds["dw_min_margin"]),
        agreement.gte(thresholds["dw_min_agreement"]),
        homogeneous,
        common_features,
    )
    exclusion = ee.Image.constant(0).setDefaultProjection(projection)
    for reason, rule in reversed(list(enumerate(rules, 1))):
        exclusion = exclusion.where(rule.unmask(0, False).Not(), reason)
    candidate = winner.unmask(0, False).where(exclusion.gt(0).And(exclusion.lt(9)), 0)
    items = [
        winner,
        candidate,
        count,
        quarter_count,
        probability,
        margin,
        agreement,
        homogeneous,
        exclusion,
    ]
    bands = [image.rename(name) for name, image in zip(DW_BANDS, items, strict=True)]
    return bands[0].addBands(bands[1:]), exclusion.eq(0).rename("eligible")
