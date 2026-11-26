"""Paired probability frame, blinded assignments, and checked adjudication."""

from collections import defaultdict
from datetime import date

import numpy as np
import pandas as pd
from pyproj import Transformer

from ..sampling.blocks import centres, pixel_id, ranked

MINIMUM_SITES = {"calibration": 40, "final": 120}
ANNOTATION_FIELDS = (
    "reviewer_id",
    "capture_date_start",
    "capture_date_end",
    "imagery_provider",
    "image_reference",
    "resolution_m",
    "license_or_terms",
    "class_code",
    "confidence",
    "decision",
    "uncertainty_reason",
    "interpretation",
)


def _probability_ranks(population, size, rng):
    """Equal-probability systematic sampling from a block-ordered list."""
    if not 0 < size <= population:
        raise ValueError("Invalid reference draw size")
    start = rng.integers(population)
    return (start + np.arange(size, dtype="int64") * population) // size


def _ordered(fragments):
    by_block = defaultdict(list)
    for block, pixels in fragments:
        by_block[block].append(pixels)
    return [
        (block, locations[np.lexsort((locations[:, 1], locations[:, 0]))])
        for block, part in sorted(by_block.items())
        for locations in (np.concatenate(part),)
    ]


def _quotas(sizes, target):
    if sum(sizes.values()) < target:
        raise ValueError("Reference population is smaller than the prespecified minimum")
    assigned = dict.fromkeys(sizes, 0)
    while sum(assigned.values()) < target:
        for key in sorted(sizes):
            if assigned[key] < sizes[key] and sum(assigned.values()) < target:
                assigned[key] += 1
    return assigned


def draw_reference(populations, grid, seed):
    rng = np.random.default_rng(seed)
    result = []
    for split, target in MINIMUM_SITES.items():
        strata = {code: _ordered(populations.get((split, code), [])) for code in range(5)}
        sizes = {code: sum(len(points) for _, points in parts) for code, parts in strata.items()}
        quotas = _quotas(sizes, target)
        for code, blocks in strata.items():
            n = quotas[code]
            if not n:
                continue
            indices = _probability_ranks(sizes[code], n, rng)
            offset = 0
            for block, points in blocks:
                chosen = indices[(offset <= indices) & (indices < offset + len(points))] - offset
                offset += len(points)
                if not len(chosen):
                    continue
                reserve_count = min(2 * len(chosen), len(points) - len(chosen))
                other = np.ones(len(points), dtype=bool)
                other[chosen] = False
                rest = np.flatnonzero(other)
                reserves = rest[rng.choice(len(rest), reserve_count, replace=False)]
                for role, numbers in (("primary", chosen), ("reserve", reserves)):
                    for rank, index in enumerate(numbers, 1):
                        x, y = map(int, points[index])
                        pixel = pixel_id(x, y)
                        result.append(
                            {
                                "site_id": f"ref_{ranked(seed, pixel)[:16]}",
                                "pixel_id": pixel,
                                "col": x,
                                "north": y,
                                "split": split,
                                "block_id": block,
                                "stratum": code,
                                "stratum_pixels": sizes[code],
                                "stratum_draws": n,
                                "inclusion_probability": n / sizes[code]
                                if role == "primary"
                                else None,
                                "role": role,
                                "rank_within_block_stratum_role": rank,
                            }
                        )
    frame = pd.DataFrame(result)
    if frame.site_id.duplicated().any() or frame.pixel_id.duplicated().any():
        raise ValueError("Reference site overlap")
    frame[["x", "y"]] = centres(frame[["col", "north"]], grid)
    to_wgs = Transformer.from_crs(grid.crs, 4326, always_xy=True)
    frame["lon"], frame["lat"] = to_wgs.transform(frame.x.to_numpy(), frame.y.to_numpy())
    frame["double_review"] = frame.split.eq("calibration")
    final = frame.loc[frame.split.eq("final") & frame.role.eq("primary"), "site_id"]
    ranked_final = sorted(final, key=lambda uid: ranked(seed, f"second:{uid}"))
    frame.loc[frame.site_id.isin(ranked_final[: (len(final) + 3) // 4]), "double_review"] = True
    return frame


def reviewer_templates(frame, years, pixel_m):
    rows = []
    for site in frame.itertuples():
        if site.role != "primary":
            continue
        for year in years:
            for slot in ("R1", "R2") if site.double_review else ("R1",):
                rows.append(
                    {
                        "site_id": site.site_id,
                        "year": year,
                        "slot": slot,
                        "lon": site.lon,
                        "lat": site.lat,
                        "x": site.x,
                        "y": site.y,
                        "pixel_side_m": pixel_m,
                        **dict.fromkeys(ANNOTATION_FIELDS, ""),
                    }
                )
    return pd.DataFrame(rows)


def apply_replacements(frame, changes):
    """Apply logged same-block/stratum substitutions in the frozen reserve order."""
    updated = frame.copy()
    updated["review_active"] = updated.role.eq("primary")
    updated["replacement_for"] = ""
    updated["replacement_reason"] = ""
    by_id = {str(site): index for index, site in updated.site_id.items()}
    for row in changes.itertuples():
        if (
            row.failed_site_id not in by_id
            or row.reserve_site_id not in by_id
            or not str(row.reason).strip()
        ):
            raise ValueError("Invalid reference replacement or missing reason")
        old, new = by_id[row.failed_site_id], by_id[row.reserve_site_id]
        original, replacement = updated.loc[old], updated.loc[new]
        same = ("split", "block_id", "stratum")
        if (
            not original.review_active
            or replacement.review_active
            or replacement.role != "reserve"
            or any(original[k] != replacement[k] for k in same)
        ):
            raise ValueError("Reference replacement crossed the assigned frame or reused a site")
        unused = updated[
            (updated.role == "reserve") & ~updated.review_active & updated.replacement_for.eq("")
        ]
        for key in same:
            unused = unused[unused[key] == original[key]]
        if new != unused.sort_values("rank_within_block_stratum_role").index[0]:
            raise ValueError("Use the next pre-ranked reserve in the original block and stratum")
        updated.loc[old, "review_active"] = False
        updated.loc[old, "replacement_reason"] = row.reason
        updated.loc[
            new, ["review_active", "replacement_for", "replacement_reason", "double_review"]
        ] = (True, row.failed_site_id, row.reason, original.double_review)
    return updated


def validate_reviews(frame, annotations, adjudications, years):
    """Validate reviewer evidence and return adjudicated, non-training records."""
    if annotations.duplicated(["site_id", "year", "slot"]).any():
        raise ValueError("Duplicate reviewer assignment")
    if adjudications.duplicated(["site_id", "year"]).any():
        raise ValueError("Duplicate adjudication")
    active = frame.review_active if "review_active" in frame else frame.role.eq("primary")
    sites = frame.set_index("site_id")
    valid = set(sites.index)
    expected = {(site, year) for site in frame.loc[active, "site_id"] for year in years}
    supplied_keys = set(zip(annotations["site_id"], annotations["year"], strict=True))
    if not supplied_keys <= {(site, year) for site in valid for year in years}:
        raise ValueError("Review includes an unknown reference site or year")
    adjs = {(row.site_id, row.year): row for row in adjudications.itertuples()}
    if not adjs.keys() <= expected:
        raise ValueError("Adjudication includes an inactive reference site or year")
    rows = []
    for (site, year), records in annotations.groupby(["site_id", "year"], sort=True):
        for rec in records.itertuples():
            if rec.slot not in {"R1", "R2"} or rec.decision not in {
                "interpretable",
                "uncertain",
                "unusable",
            }:
                raise ValueError("Unrecognized reviewer role or decision")
            if not str(rec.reviewer_id).strip() or not str(rec.interpretation).strip():
                raise ValueError("Reviewer ID and interpretation are required")
            if rec.decision == "interpretable":
                dates = [
                    date.fromisoformat(str(getattr(rec, field)))
                    for field in ("capture_date_start", "capture_date_end")
                ]
                metadata = (
                    rec.imagery_provider,
                    rec.image_reference,
                    rec.license_or_terms,
                    rec.confidence,
                )
                if (
                    dates[0] > dates[1]
                    or any(d.year != year for d in dates)
                    or (
                        rec.class_code not in (1, 2, 3, 4)
                        or not all(str(item).strip() for item in metadata)
                    )
                ):
                    raise ValueError(
                        "Interpretable labels need same-year imagery and full provenance"
                    )
            elif not str(rec.uncertainty_reason).strip() or str(rec.class_code).strip() not in {
                "",
                "nan",
            }:
                raise ValueError("Uncertain/unusable reviews need reasons and no assigned class")
        if (site, year) not in expected:
            continue
        must_double = (
            bool(sites.loc[site, "double_review"]) or (records.decision != "interpretable").any()
        )
        if (
            "R1" not in set(records.slot)
            or (must_double and "R2" not in set(records.slot))
            or records["reviewer_id"].nunique() != len(records)
        ):
            raise ValueError("Required independent reviews are missing")
        interpreted = records[records.decision.eq("interpretable")]
        agreed = len(records) == len(interpreted) and interpreted.class_code.nunique() == 1
        decision = adjs.get((site, year))
        if not agreed and decision is None:
            raise ValueError("Disagreement or uncertainty needs adjudication")
        if decision is not None and (
            not str(decision.rationale).strip()
            or not str(decision.adjudicator_id).strip()
            or str(decision.adjudicator_id) in set(records.reviewer_id.astype(str))
            or decision.decision not in {"interpretable", "uncertain", "unusable"}
            or (decision.decision == "interpretable" and decision.class_code not in (1, 2, 3, 4))
        ):
            raise ValueError("Invalid independent adjudication")
        code = decision.class_code if decision is not None else interpreted.class_code.iloc[0]
        status = decision.decision if decision is not None else "interpretable"
        rows.append(
            {
                "site_id": site,
                "year": year,
                "split": sites.loc[site, "split"],
                "class_code": int(code) if status == "interpretable" else None,
                "status": status,
                "reviewer_count": len(records),
                "reviewers_agree": agreed if len(records) > 1 else None,
                "adjudicator_id": decision.adjudicator_id if decision is not None else "",
            }
        )
    if {(row["site_id"], row["year"]) for row in rows} != expected:
        raise ValueError("Reference review is still incomplete")
    return pd.DataFrame(rows)
