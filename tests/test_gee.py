from types import SimpleNamespace
from unittest.mock import Mock, call

import pytest

from bengaluru_gis.config import PROJECT_ENV, load_settings
from bengaluru_gis.datasets import REGISTRY
from bengaluru_gis.gee import _check, _failure, _problem, run_check


@pytest.mark.parametrize(
    ("message", "category"),
    [
        ("Earth Engine API has not been used in project X", "project_setup"),
        ("403 permission denied", "permission"),
        ("getaddrinfo failed", "network"),
        ("429 quota exceeded", "quota"),
        ("Asset not found", "asset_or_project_not_found"),
        ("Please authenticate", "credentials"),
    ],
)
def test_failure_categories_do_not_echo_provider_message(message, category):
    status, actual, safe_message = _failure(RuntimeError(message))
    assert actual == category
    assert status in {"FAILED", "BLOCKED"}
    assert message not in safe_message


@pytest.mark.parametrize(
    ("http_status", "status", "category"),
    [
        (401, "BLOCKED", "credentials"),
        (403, "BLOCKED", "permission"),
        (404, "FAILED", "asset_or_project_not_found"),
        (429, "BLOCKED", "quota"),
        (500, "FAILED", "api_error"),
    ],
)
def test_wrapped_transport_status_survives_provider_redaction(http_status, status, category):
    def provider_request():
        transport_error = RuntimeError("Provider response with a confidential URL")
        transport_error.resp = SimpleNamespace(status=http_status)
        try:
            raise transport_error
        except RuntimeError:
            raise ValueError("Upstream detail withheld") from None

    with pytest.raises(ValueError) as error:
        provider_request()
    report = _problem(error.value, stage="dataset_probe")
    assert (report["status"], report["category"], report["http_status"]) == (
        status,
        category,
        http_status,
    )
    assert report["failure_stage"] == "dataset_probe"
    assert report["exception_type"] == "ValueError"
    assert "confidential" not in str(report)
    if category == "api_error":
        assert report["traceback"][-1]["function"] == "provider_request"
        assert report["traceback"][-1]["file"] == "test_gee.py"
        assert "Upstream detail withheld" not in str(report)


def test_no_project_skips_credential_and_api_calls(tmp_path):
    fake = Mock()
    report = run_check(load_settings(tmp_path), fake)
    assert report["category"] == "missing_project"
    assert report["server_verified"] is False
    assert fake.mock_calls == []


def test_known_project_missing_credentials(tmp_path, monkeypatch):
    monkeypatch.setenv(PROJECT_ENV, "example-project")
    fake = Mock()
    fake.data.get_persistent_credentials.side_effect = RuntimeError(
        "Please authenticate; confidential upstream string"
    )
    report = run_check(load_settings(tmp_path), fake)
    assert report["category"] == "credentials"
    assert report["failure_stage"] == "credentials"
    assert report["remote_attempted"] is False
    fake.Initialize.assert_not_called()
    assert "confidential" not in str(report)


def test_network_error_during_initialization(tmp_path, monkeypatch):
    monkeypatch.setenv(PROJECT_ENV, "example-project")
    fake = Mock()
    fake.Initialize.side_effect = ConnectionError("DNS resolution failed")
    report = run_check(load_settings(tmp_path), fake)
    assert report["category"] == "network"
    assert report["failure_stage"] == "initialize"
    assert report["remote_attempted"] is True
    assert not report["server_verified"]
    fake.data.setDeadline.assert_not_called()
    fake.Number.assert_not_called()


def test_server_probe_must_return_expected_result(tmp_path, monkeypatch):
    monkeypatch.setenv(PROJECT_ENV, "example-project")
    fake = Mock()
    fake.Number.return_value.add.return_value.getInfo.return_value = 3
    report = run_check(load_settings(tmp_path), fake)
    assert report["status"] == "FAILED"
    assert report["category"] == "unexpected_server_response"
    assert not report["server_verified"]
    fake.ImageCollection.assert_not_called()


def test_empty_dataset_is_distinct_from_missing_permissions():
    dataset = REGISTRY[0]
    collection = Mock()
    collection.filterBounds.return_value.filterDate.return_value = collection
    collection.size.return_value.getInfo.return_value = 0
    ee = SimpleNamespace(ImageCollection=Mock(return_value=collection), Image=Mock())
    row = _check(ee, dataset, 2019, ("2019-01-01", "2020-01-01"), object())
    assert row["category"] == "empty_query"
    assert row["intersecting_assets"] == 0
    ee.Image.assert_not_called()


def test_required_band_validation_precedes_projection_and_sampling():
    api = Mock()
    collection = api.ImageCollection.return_value.filterBounds.return_value.filterDate.return_value
    collection.size.return_value.getInfo.return_value = 1
    api.Dictionary.return_value.getInfo.return_value = {
        "asset_index": "fixture",
        "time_start_ms": 1546300800000,
        "bands": ["A01"],
    }
    row = _check(api, REGISTRY[0], 2019, ("2019-01-01", "2020-01-01"), object())
    assert row["status"] == "FAILED"
    assert row["category"] == "missing_bands"
    assert "A00" in row["missing_bands"]
    api.Image.return_value.select.assert_not_called()
    api.FeatureCollection.randomPoints.assert_not_called()


def test_remote_success_path_with_mocked_ee(tmp_path, monkeypatch):
    monkeypatch.setenv(PROJECT_ENV, "example-project")
    api = Mock()
    credentials = api.data.get_persistent_credentials.return_value

    def require_initialized_session(_milliseconds):
        # The real 1.7.53 client asserts here when Initialize has not run.
        api.Initialize.assert_called_once_with(credentials=credentials, project="example-project")

    api.data.setDeadline.side_effect = require_initialized_session
    api.Number.return_value.add.return_value.getInfo.return_value = 2
    collections = api.ImageCollection.return_value.filterBounds.return_value.filterDate.return_value
    collections.size.return_value.getInfo.return_value = 2
    collections.filter.return_value = collections
    api.Image.return_value.select.return_value.projection.return_value.getInfo.return_value = {
        "crs": "EPSG:32643"
    }
    api.Dictionary.return_value.getInfo.return_value = {
        "asset_index": "sentinel-or-other-fixture",
        "time_start_ms": 1577836800000,
        "bands": sorted({band for d in REGISTRY for band in d.required_bands}),
    }
    collections.sort.return_value.mosaic.return_value.select.return_value.sampleRegions.return_value.size.return_value.getInfo.return_value = 12
    report = run_check(load_settings(tmp_path), api)
    assert api.mock_calls[:4] == [
        call.data.get_persistent_credentials(),
        call.Initialize(credentials=credentials, project="example-project"),
        call.data.setDeadline(30000),
        call.Number(1),
    ]
    assert report["status"] == "PASSED" and report["server_verified"]
    assert len(report["checks"]) == 12
    assert sum(row["status"] == "NOT_APPLICABLE" for row in report["checks"]) == 1
    assert [
        r["coverage_probe"]["valid_samples"]
        for r in report["checks"]
        if r["dataset"] == "alphaearth"
    ] == [12, 12]
