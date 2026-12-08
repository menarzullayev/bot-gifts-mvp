"""Dashboard operator endpoints: /health, /ready, /metrics and label saving (0008.22)."""

import json
from pathlib import Path

import pytest
from flask.testing import FlaskClient

from gifts_mvp.modules.moderation.application import mod_dashboard


@pytest.fixture
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[FlaskClient, Path]:
    results = tmp_path / "all_results.json"
    labels = tmp_path / "human_labels.json"
    monkeypatch.setattr(mod_dashboard, "RESULTS", str(results))
    monkeypatch.setattr(mod_dashboard, "LABELS_PATH", str(labels))
    return mod_dashboard.app.test_client(), results


def test_health_is_ok(client: tuple[FlaskClient, Path]) -> None:
    http, _ = client
    resp = http.get("/health")
    assert resp.status_code == 200
    assert resp.get_json() == {"status": "ok"}


def test_ready_is_503_without_results(client: tuple[FlaskClient, Path]) -> None:
    http, _ = client
    assert http.get("/ready").status_code == 503


def test_ready_is_503_for_corrupt_results(client: tuple[FlaskClient, Path]) -> None:
    http, results = client
    results.write_text("{not json", encoding="utf-8")
    assert http.get("/ready").status_code == 503


def test_ready_is_200_when_results_are_readable(client: tuple[FlaskClient, Path]) -> None:
    http, results = client
    results.write_text(json.dumps({"thr": 0.5, "folders": {}}), encoding="utf-8")
    resp = http.get("/ready")
    assert resp.status_code == 200
    assert resp.get_json() == {"ready": True}


def test_metrics_exposes_the_label_counter(client: tuple[FlaskClient, Path]) -> None:
    http, _ = client
    resp = http.get("/metrics")
    assert resp.status_code == 200
    assert b"dashboard_label_saves_total" in resp.data


def test_label_is_saved(client: tuple[FlaskClient, Path], tmp_path: Path) -> None:
    http, _ = client
    resp = http.post("/label", json={"folder": "f", "file": "a.jpg", "judgment": "nsfw"})
    assert resp.status_code == 200
    saved = json.loads((tmp_path / "human_labels.json").read_text(encoding="utf-8"))
    assert saved == {"f/a.jpg": "nsfw"}
