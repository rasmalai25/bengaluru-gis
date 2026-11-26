import random

import pytest

from bengaluru_gis.config import PROJECT_ENV, ConfigError, load_settings
from bengaluru_gis.datasets import DW_PROBABILITIES, DW_TO_STUDY_CLASS, REGISTRY


def test_defaults_and_registry(tmp_path):
    settings = load_settings(tmp_path)
    assert settings.years == (2019, 2024)
    assert settings.dates(2019, "sentinel") == ("2019-01-01", "2019-05-01")
    assert settings.dates(2024, "thermal") == ("2024-03-01", "2024-06-01")
    registry = {d.key: d for d in REGISTRY}
    assert set(registry) == set(settings.values["datasets"])
    assert len(set(registry["alphaearth"].required_bands)) == 64
    assert registry["alphaearth"].required_bands[-1] == "A63"
    assert not registry["landsat9"].applies(*settings.dates(2019, "thermal"))
    assert registry["landsat9"].applies(*settings.dates(2024, "thermal"))
    assert registry["landsat8"].processing_level == "L2SP"
    assert dict(zip(DW_PROBABILITIES, DW_TO_STUDY_CLASS, strict=True)) == {
        "water": 3,
        "trees": 2,
        "grass": 2,
        "flooded_vegetation": None,
        "crops": 2,
        "shrub_and_scrub": 2,
        "built": 1,
        "bare": 4,
        "snow_and_ice": None,
    }


@pytest.mark.parametrize(
    ("content", "message"),
    [
        ("[project]\nyears = [2019, 2023]", "Study years"),
        ('[windows]\nthermal = ["05-01", "02-30"]', "MM-DD"),
        ("[classes]\nbuilt_up = 2", "class codes"),
        ("[spatial]\ngrid_m = 499", "500 m"),
        ("[experiment]\nseeds = [11, 11]", "unique"),
        ("[experiment]\nbudgets = [50, true]", "positive integers"),
        ("[quality]\ndw_min_quarters = 5", "at most 4"),
        ('[paths]\noutputs = "../escape"', "under project root"),
        ('[not_a_table]\nvalue = "x"', "Unknown key"),
    ],
)
def test_invalid_overrides(tmp_path, content, message):
    path = tmp_path / "override.toml"
    path.write_text(content, encoding="utf-8")
    with pytest.raises(ConfigError, match=message):
        load_settings(tmp_path, path)


def test_precedence_and_paths(tmp_path, monkeypatch):
    (tmp_path / ".env").write_text(f"{PROJECT_ENV}=from-dotenv\n", encoding="utf-8")
    (tmp_path / "configs").mkdir()
    (tmp_path / "configs/local.toml").write_text(
        '[earth_engine]\nproject = "from-toml"\ntimeout_s = 12', encoding="utf-8"
    )
    assert load_settings(tmp_path).ee_project == "from-dotenv"
    monkeypatch.setenv(PROJECT_ENV, "from-env")
    settings = load_settings(tmp_path)
    assert settings.ee_project == "from-env"
    assert settings.values["earth_engine"]["timeout_s"] == 12
    settings.init_paths()
    settings.init_paths()
    assert settings.output("models").is_dir()
    assert settings.boundary.parent.is_dir()


def test_seed_sequence_repeats_across_loads(tmp_path):
    candidate_ids = list(range(500))
    first, second = (load_settings(tmp_path).values["experiment"]["seeds"] for _ in range(2))
    assert len(set(first)) == 10
    orders = [random.Random(seed).sample(candidate_ids, 50) for seed in first]
    assert orders == [random.Random(seed).sample(candidate_ids, 50) for seed in second]
    assert orders[0] != orders[1]
