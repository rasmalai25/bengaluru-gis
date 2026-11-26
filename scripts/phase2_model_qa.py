"""Write engineering smoke artifacts using only explicit synthetic fixtures."""

from pathlib import Path

import numpy as np
import pandas as pd

from bengaluru_gis.acquisition.grid import Grid, Tile
from bengaluru_gis.classification.inference import predict_export
from bengaluru_gis.classification.models import FAMILIES, MODELS, fit_model, load_model, save_model
from bengaluru_gis.config import load_settings
from bengaluru_gis.provenance import make_manifest, write_json


def main():
    settings = load_settings(Path.cwd())
    destination = settings.local("tmp/phase2_synthetic_model_qa")
    destination.mkdir(parents=True, exist_ok=True)
    grid = Grid("EPSG:32643", 10, 0, 0)
    tile = Tile(780000, 1435000, 80)
    rng = np.random.default_rng(703)
    labels = np.repeat([1, 2, 3, 4], 8)
    outputs, results = [], {}
    for family, schema in FAMILIES.items():
        values = rng.normal(0, 0.001, size=(len(labels), len(schema)))
        values[np.arange(len(labels)), labels - 1] += 1
        if family == "alphaearth":
            values /= np.linalg.norm(values, axis=1)[:, None]
        table = pd.DataFrame(
            {
                "pixel_id": [f"synthetic_{i}" for i in range(len(labels))],
                "year": 2019,
                "label": labels,
                "split": "train",
                "label_source": "SYNTHETIC_TEST",
            }
        ).join(pd.DataFrame(values, columns=schema))
        fixture = destination / f"{family}_synthetic_inputs.parquet"
        table.to_parquet(fixture, index=False)
        outputs.append(fixture)
        for name in MODELS:
            model, meta = fit_model(
                table, family, name, 11, expected_budget=8, data_status="synthetic_test"
            )
            directory = destination / family / name
            files = save_model(directory, model, meta, [fixture])
            outputs.extend(files)
            model, info = load_model(directory)
            by_class = values[::8]

            def reader(window, _child, bands=schema, prototypes=by_class):
                class_index = int(window.row_off) // 4 * 2 + int(window.col_off) // 4
                data = np.broadcast_to(
                    prototypes[class_index, :, None, None], (len(bands), 4, 4)
                ).copy()
                if class_index == 0:
                    data[:, 0, 0] = -9999
                return data, np.ones((4, 4), dtype=bool)

            args = {"source_id": "synthetic_fixture", "window_size": 4}
            record = predict_export(model, info, tile, grid, reader, directory, **args)
            recovered = predict_export(model, info, tile, grid, reader, directory, **args)
            if record != recovered or record["qa"]["class_counts"] != {
                "1": 15,
                "2": 16,
                "3": 16,
                "4": 16,
            }:
                raise ValueError("Synthetic prediction QA failed")
            outputs.extend([directory / file for file in record["files"]])
            outputs.append(directory / f"{tile.id}.json")
            results[f"{family}/{name}"] = {
                "status": "PASSED",
                "predicted_fixture_pixels": 63,
                "cached_resume_verified": True,
            }
    path = settings.output("provenance", "phase2_model_synthetic_qa.json")
    write_json(
        path,
        make_manifest(
            settings,
            stage="phase2.model_engineering_qa",
            status="PASSED",
            data_status="synthetic_test",
            inputs=[],
            outputs=outputs,
            details={"combinations": results, "research_models_trained": 0},
        ),
    )
    print(f"Synthetic-only engineering checks: {len(results)} model-family pairs. {path}")


if __name__ == "__main__":
    main()
