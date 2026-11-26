"""Prioritize bare/open imagery interpretation without assigning any new labels."""

import numpy as np
import pandas as pd
from pyproj import Transformer
from shapely.geometry import box, mapping
from shapely.ops import transform

from ..evaluation.reference import ANNOTATION_FIELDS
from ..sampling.blocks import centres
from ..sampling.budgets import nested


def bare_queue(winners, grid, years, budgets, min_spacing, seed):
    transform_xy = Transformer.from_crs(grid.crs, 4326, always_xy=True).transform
    summary, queues = {}, []
    for year in years:
        annual = winners[winners.year == year].copy()
        train = annual[annual.split.eq("train") & annual.buffer_pass & annual.paired_features]
        ordered = train.sort_values(
            [
                "dw_probability",
                "dw_agreement",
                "dw_quarters",
                "dw_days",
                "dw_margin",
                "col",
                "north",
            ],
            ascending=[False] * 5 + [True, True],
        )
        pools = {
            block: part[["col", "north"]].to_numpy()
            for block, part in ordered.groupby("block_id", sort=True)
        }
        # Keep the frozen budget prefixes, then look beyond 500 for review losses.
        locations, capacities = nested(
            pools, [*budgets, 750, 1000], min_spacing, seed, priority=True
        )
        picks = pd.DataFrame(locations, columns=["block_id", "col", "north"])
        review = picks.merge(ordered, on=["block_id", "col", "north"], validate="one_to_one")
        review["review_rank"] = np.arange(1, len(review) + 1)
        review["review_id"] = [f"bare_{year}_{pixel}" for pixel in review.pixel_id]
        review["review_state"] = "PENDING_REVIEW"
        review[["x", "y"]] = centres(review[["col", "north"]], grid)
        review["lon"], review["lat"] = transform_xy(review.x.to_numpy(), review.y.to_numpy())
        review["pixel_side_m"] = grid.pixel_m
        queues.append(review)
        summary[str(year)] = {
            "annual_winners": len(annual),
            "winner_blocks": annual.block_id.nunique(),
            "train_buffered_paired_winners": len(train),
            "train_paired_blocks": train.block_id.nunique(),
            "review_candidates": len(review),
            "review_blocks": review.block_id.nunique(),
            "review_quadrants": {
                str(key): int(n) for key, n in review.quadrant.value_counts().items()
            },
            "observed_max_probability": float(annual.dw_probability.max()),
            "first_exclusion_counts": {
                str(int(code)): int(n) for code, n in annual.dw_exclusion.value_counts().items()
            },
            "annual_winner_quantiles": {
                field: {
                    str(q): float(value)
                    for q, value in annual[field].quantile([0, 0.25, 0.5, 0.75, 0.9, 1]).items()
                }
                for field in (
                    "dw_probability",
                    "dw_agreement",
                    "dw_margin",
                    "dw_days",
                    "dw_quarters",
                )
            },
            "spaced_review_queue_capacity": capacities,
            "verified_class4_training_labels": 0,
        }
    return pd.concat(queues, ignore_index=True), summary


def review_template(queue):
    columns = ["review_id", "year", "x", "y", "lon", "lat", "pixel_side_m"]
    result = queue[columns].merge(pd.DataFrame({"slot": ["R1", "R2"]}), how="cross")
    for key in ANNOTATION_FIELDS:
        result[key] = ""
    result["surface_subtype"] = ""
    return result


def footprint_geojson(queue, grid):
    project = Transformer.from_crs(grid.crs, 4326, always_xy=True).transform
    half = grid.pixel_m / 2
    return {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "geometry": mapping(
                    transform(project, box(row.x - half, row.y - half, row.x + half, row.y + half))
                ),
                "properties": {
                    "review_id": row.review_id,
                    "year": row.year,
                    "rank": row.review_rank,
                    "state": "PENDING_REVIEW",
                },
            }
            for row in queue.itertuples()
        ],
    }
