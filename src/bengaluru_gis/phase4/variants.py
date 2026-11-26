"""Reapply archived RF variants at fixed, common, geographically distributed centers."""

from concurrent.futures import ThreadPoolExecutor
from functools import partial
from pathlib import Path

import numpy as np
import pandas as pd
import rasterio
from rasterio.transform import rowcol

from ..acquisition.grid import ee_geometry
from ..acquisition.workflow import _connect
from ..classification.models import load_model
from ..phase3.matching import BATCH, KEYS, _cached, _read_local
from ..preprocessing.embeddings import embeddings
from ..provenance import sha256_file
from ..recovery.common import Study
from ..sampling.inputs import read_json
from .common import CAVEAT, FAMILIES, YEARS, finish, linked, run_dir, verify
from .core import CODES, _source_files, settings_config
from .integrity import ARCHIVE, IDS, validate_source


def choose_points(study, raster, n, seed):
    rng = np.random.default_rng(seed)
    data = raster.read(1)
    rows = []
    for key, block in sorted(study.blocks.items()):
        w, s, e, nrt = block.bounds
        r0, c0 = rowcol(raster.transform, w + 5, nrt - 5)
        r1, c1 = rowcol(raster.transform, e - 5, s + 5)
        r0, c0 = max(0, r0), max(0, c0)
        r, c = np.where(data[r0 : r1 + 1, c0 : c1 + 1] == 1)
        pick = rng.choice(len(r), min(len(r), n), replace=False)
        for i in sorted(pick):
            rr, cc = r0 + int(r[i]), c0 + int(c[i])
            x, y = raster.xy(rr, cc)
            west, south = int(x // 5000) * 5000, int(y // 5000) * 5000
            tile = f"e{west}_n{south}_m5000"
            if tile not in study.phase1.tiles or (int(x // 2000), int(y // 2000)) != key:
                raise ValueError("Block sample departed from the frozen grid")
            rows.append(
                {
                    "pixel_id": f"p{rr}_{cc}",
                    "x": x,
                    "y": y,
                    "tile_id": tile,
                    "row": rr,
                    "col": cc,
                    "block_id": block.identifier,
                }
            )
    return pd.DataFrame(rows)


def sample_features(settings, study, points, root):
    ee = _connect(settings, 240)
    g = study.grid
    p = g.projection(ee)
    aoi = ee_geometry(ee, study.polygon, g)
    sources = read_json(study.phase1.sources_path)["details"]["years"]
    source_sha = sha256_file(study.phase1.sources_path)
    batch_root = root / "batches"
    batch_root.mkdir(exist_ok=True)
    remote, proof = [], []
    with ThreadPoolExecutor(max_workers=4) as pool:
        for year, frame in points.groupby("year", sort=True):
            stack = embeddings(ee, sources[str(year)]["alphaearth"]["assets"], p)[0].clip(aoi)
            request = partial(_cached, ee, stack, g, p, batch_root, source_sha=source_sha)
            for data, journal in pool.map(
                request,
                [
                    frame.iloc[i : i + BATCH].reset_index(drop=True)
                    for i in range(0, len(frame), BATCH)
                ],
            ):
                remote.append(pd.read_parquet(data))
                proof.extend((data, journal))
    local = _read_local(study, points)
    result = local.merge(pd.concat(remote, ignore_index=True), on=KEYS, validate="one_to_one")
    if len(result) != len(points):
        raise ValueError("Alternate model sample lost a requested pixel")
    return points.merge(result, on=KEYS, validate="one_to_one"), proof


def agreement_rows(family, method, seed, baseline, other, model_ids):
    # Geographic sensitivity uses the union of baseline and alternate bare/open transitions.
    bare = (baseline // 10 == 4) | (baseline % 10 == 4) | (other // 10 == 4) | (other % 10 == 4)
    rows = []
    for group, use in (
        ("all", np.ones(len(baseline), bool)),
        ("either_bare", bare),
        ("neither_bare", ~bare),
    ):
        a, b = baseline[use], other[use]
        a_gain = (a % 10 == 1) & (a // 10 != 1)
        b_gain = (b % 10 == 1) & (b // 10 != 1)
        a_loss = (a // 10 == 1) & (a % 10 != 1)
        b_loss = (b // 10 == 1) & (b % 10 != 1)
        rows.append(
            {
                "family": family,
                "strategy": method,
                "seed": seed,
                "group": group,
                "model_2019": model_ids[0],
                "model_2024": model_ids[1],
                "sites": len(a),
                "exact_transition_differences": int((a != b).sum()),
                "stable_vs_change_differences": int(
                    ((a // 10 != a % 10) != (b // 10 != b % 10)).sum()
                ),
                "baseline_gain": int(a_gain.sum()),
                "variant_gain": int(b_gain.sum()),
                "baseline_loss": int(a_loss.sum()),
                "variant_loss": int(b_loss.sum()),
                "baseline_net": int(a_gain.sum() - a_loss.sum()),
                "variant_net": int(b_gain.sum() - b_loss.sum()),
            }
        )
    return rows


def analyze(settings, integrity_path, change_path):
    gate = validate_source(settings, integrity_path)
    changes = verify(settings, change_path, "change")
    conf, cfg = settings_config(settings)
    models_path = settings.local(ARCHIVE["models"])
    manifest = read_json(models_path)
    index_path = linked(settings, manifest, "model_index.csv")
    index = pd.read_csv(index_path)
    primary = manifest["details"]["mapping_strategy"]
    variations = [(primary, s) for s in (11, *cfg["diagnostic_seeds"])] + [
        (m, 11) for m in cfg["diagnostic_strategies"]
    ]
    index = index[(index.budget == 100) & index.classifier.eq("rf") & index.status.eq("VERIFIED")]
    choices = {}
    dependencies = []
    for family in FAMILIES:
        for method, seed in variations:
            selected = index[
                index.method.eq(method) & index.seed.eq(seed) & index.family.eq(family)
            ]
            if len(selected) != 2 or sorted(selected.year) != list(YEARS):
                raise ValueError(f"Missing matching archived RF pair {family} {method} {seed}")
            for row in selected.itertuples():
                model, metadata = settings.local(row.model), settings.local(row.metadata)
                if (
                    sha256_file(model) != row.model_sha256
                    or sha256_file(metadata) != row.metadata_sha256
                ):
                    raise ValueError("Alternate model failed its recorded checksums")
                choices[family, method, seed, row.year] = metadata
                dependencies.extend((model, metadata))
    study = Study.load(settings, full_hash=False)
    inputs = [
        integrity_path,
        change_path,
        conf,
        models_path,
        index_path,
        *study.inputs,
        *dependencies,
    ]
    root = run_dir(settings, "variants", inputs, [Path(__file__)])
    if (root / "manifest.json").is_file():
        verify(settings, root / "manifest.json", "variants")
        return root / "manifest.json"
    root.mkdir(parents=True, exist_ok=True)
    with rasterio.open(linked(settings, changes, "mask_C.tif")) as mask:
        positions = choose_points(
            study, mask, cfg["sensitivity_sample_per_2km_block"], cfg["sensitivity_sample_seed"]
        )
    points = pd.concat([positions.assign(year=y) for y in YEARS], ignore_index=True)
    features, evidence = sample_features(settings, study, points, root)
    samples, counts, bench = [], [], []
    expected = {}
    for i, path in enumerate(_source_files(settings, gate)):
        with rasterio.open(path) as src:
            expected[FAMILIES[i // 2], YEARS[i % 2]] = np.array(
                [x[0] for x in src.sample(list(zip(positions.x, positions.y, strict=True)))]
            )
    for family in FAMILIES:
        actual = 10 * expected[family, 2019] + expected[family, 2024]
        for j, (strategy, seed) in enumerate(variations):
            prediction, ids = [], []
            for y in YEARS:
                frame = features[features.year.eq(y)]
                if frame.pixel_id.tolist() != positions.pixel_id.tolist():
                    raise ValueError("Sample coordinate order changed")
                model, meta = load_model(choices[family, strategy, seed, y].parent)
                out = model.predict(frame[meta["bands"]].to_numpy(dtype="float32")).astype("uint8")
                model_id = meta["model_id"]
                if j == 0 and (
                    model_id != IDS[y, family] or not np.array_equal(out, expected[family, y])
                ):
                    mismatched = int((out != expected[family, y]).sum())
                    raise ValueError(
                        f"Sampled baseline failed raster reproduction for {family} {y}: {mismatched}"
                    )
                ids.append(model_id)
                prediction.append(out)
            alternate = 10 * prediction[0] + prediction[1]
            samples.append(
                positions.assign(
                    family=family,
                    strategy=strategy,
                    seed=seed,
                    primary_transition=actual,
                    variant_transition=alternate,
                )
            )
            bench.extend(agreement_rows(family, strategy, seed, actual, alternate, ids))
            counts.extend(
                {
                    "family": family,
                    "strategy": strategy,
                    "seed": seed,
                    "transition": code,
                    "pixels": int((alternate == code).sum()),
                }
                for code in CODES
            )
    for filename, table in (
        ("variant_samples.parquet", pd.concat(samples, ignore_index=True)),
        ("variant_metrics.csv", pd.DataFrame(bench)),
        ("variant_transitions.csv", pd.DataFrame(counts)),
    ):
        p = root / filename
        if p.suffix == ".parquet":
            table.to_parquet(p, index=False)
        else:
            table.assign(scientific_wording=CAVEAT).to_csv(p, index=False)
        evidence.append(p)
    return finish(
        settings,
        root,
        "variants",
        inputs,
        evidence,
        {
            "sites": len(positions),
            "blocks": positions.block_id.nunique(),
            "frozen_blocks": len(study.blocks),
            "baseline_verified_pixel_endpoints": 4 * len(positions),
            "archive_pairs": 2 * len(variations),
            "sampling": "up to 20 reproducible centers from every spatial block with common support, unweighted",
            "authenticated_alphaearth_vectors": len(features),
            "independent_reference_observations": 0,
        },
    )
