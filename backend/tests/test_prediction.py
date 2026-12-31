from __future__ import annotations

import httpx
import pytest
from backend.app.main import app
from backend.app.predictions import PredictionRequest, router
from fastapi import FastAPI
from ml.preprocessing import SequenceBatch
from ml.runtime import LSTMRuntime

SAMPLE_REQUEST = {
    "age_at_baseline_years": 37,
    "sex": "Female",
    "visits": [
        {
            "visit_number": 1,
            "visit_date": "2021-01-01",
            "days_from_baseline": 0,
            "fatigue": "Unknown",
            "sensory_symptom": "No",
            "mri_lesion_count": 3,
            "ocb_status": "Not_tested",
            "edss": 1,
        },
        {
            "visit_number": 2,
            "visit_date": "2021-07-01",
            "days_from_baseline": 181,
            "fatigue": "Yes",
            "sensory_symptom": "No",
            "mri_lesion_count": 4,
            "new_mri_lesions": 1,
            "periventricular_lesion": "Yes",
            "ocb_status": "Positive",
            "edss": 1.5,
        },
    ],
}


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.mark.anyio
async def test_prediction_endpoint_returns_valid_class_probabilities() -> None:
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        response = await client.post("/api/v1/predictions/ms-classification", json=SAMPLE_REQUEST)

    assert response.status_code == 200
    result = response.json()
    assert result["predicted_class"] in {"MS", "Non_MS"}
    assert set(result["probabilities"]) == {"MS", "Non_MS"}
    assert sum(result["probabilities"].values()) == pytest.approx(1.0, abs=1e-5)
    assert "model_version" in result
    assert "not clinical" in result["intended_use"]
    assert "model_path" not in result


@pytest.mark.anyio
async def test_missing_required_visit_fields_return_422() -> None:
    request = {**SAMPLE_REQUEST, "visits": [dict(visit) for visit in SAMPLE_REQUEST["visits"]]}
    del request["visits"][0]["visit_date"]

    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        response = await client.post("/api/v1/predictions/ms-classification", json=request)

    assert response.status_code == 422
    assert "visit_date" in response.text


@pytest.mark.anyio
async def test_nonchronological_history_returns_422() -> None:
    request = {**SAMPLE_REQUEST, "visits": [dict(visit) for visit in SAMPLE_REQUEST["visits"]]}
    request["visits"][1]["visit_date"] = "2020-12-01"

    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        response = await client.post("/api/v1/predictions/ms-classification", json=request)

    assert response.status_code == 422


@pytest.mark.anyio
async def test_target_or_unrecognized_fields_are_rejected() -> None:
    request = {**SAMPLE_REQUEST, "MS_Class": "MS"}

    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        response = await client.post("/api/v1/predictions/ms-classification", json=request)

    assert response.status_code == 422


def test_reload_preserves_prediction_and_preprocessor_compatibility() -> None:
    runtime = LSTMRuntime.load()
    reloaded = LSTMRuntime.load()
    frame = runtime.prepare(PredictionRequest.model_validate(SAMPLE_REQUEST).to_visit_frame())

    metadata = runtime.metadata
    assert metadata["training"]["development_patient_count"] == 1600
    assert metadata["training"]["excluded_previously_evaluated_holdout_patient_count"] == 400
    assert metadata["training"]["holdout_used"] is False
    assert len(metadata["evaluation_metadata"]["all_seven_model_comparison_results"]) == 7
    assert metadata["training_dataset"]["development_records_sha256"]
    assert (
        "Not_tested"
        in metadata["preprocessing"]["categorical_encoder_categories"]["per_visit_sequence"][
            "OCB_Status"
        ]
    )
    assert (
        "Unknown"
        in metadata["preprocessing"]["categorical_encoder_categories"]["per_visit_sequence"][
            "OCB_Status"
        ]
    )

    first = runtime.model.predict_proba(frame)
    second = reloaded.model.predict_proba(frame)
    assert runtime.metadata["feature_names"] == reloaded.metadata["feature_names"]
    assert first == pytest.approx(second, abs=1e-7)
    changed_padding = frame.sequences.copy()
    changed_padding[~frame.mask] = 123.0
    padded_batch = SequenceBatch(
        frame.patient_ids,
        changed_padding,
        frame.mask,
        frame.static_features,
        frame.labels,
    )
    assert first == pytest.approx(runtime.model.predict_proba(padded_batch), abs=1e-7)


@pytest.mark.anyio
async def test_missing_model_returns_generic_unavailable_response() -> None:
    test_app = FastAPI()
    test_app.state.model_runtime = None
    test_app.include_router(router)
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=test_app), base_url="http://test"
    ) as client:
        response = await client.post("/api/v1/predictions/ms-classification", json=SAMPLE_REQUEST)

    assert response.status_code == 503
    assert response.json() == {"detail": "Demonstration model is unavailable."}
