from __future__ import annotations

import gc
from pathlib import Path

import numpy as np
import pytest
import tensorflow as tf
from ml.models import (
    CLASS_ORDER,
    NEURAL_NAMES,
    TRADITIONAL_NAMES,
    NeuralModelConfig,
    TraditionalModelConfig,
    build_neural_model,
    build_traditional_model,
    make_early_stopping,
)
from ml.preprocessing import SequenceBatch


def dummy_sequence_batch() -> SequenceBatch:
    generator = np.random.default_rng(11)
    sequences = generator.normal(size=(12, 5, 7)).astype(np.float32)
    lengths = np.asarray([2, 3, 4, 5] * 3)
    mask = np.arange(5)[None, :] < lengths[:, None]
    sequences[~mask] = 0.0
    static = generator.normal(size=(12, 3)).astype(np.float32)
    labels = np.asarray(["Non_MS", "MS"] * 6, dtype=object)
    return SequenceBatch(tuple(f"P{i}" for i in range(12)), sequences, mask, static, labels)


@pytest.mark.parametrize("name", TRADITIONAL_NAMES)
def test_traditional_model_factories_fit_predict_and_serialize(name: str, tmp_path: Path) -> None:
    config = TraditionalModelConfig(
        random_forest={"n_estimators": 8, "min_samples_leaf": 1, "n_jobs": 1},
        hist_gradient_boosting={"max_iter": 12, "max_leaf_nodes": 4},
    )
    model = build_traditional_model(name, seed=9, config=config)
    generator = np.random.default_rng(3)
    features = generator.normal(size=(20, 6))
    labels = np.asarray(["Non_MS", "MS"] * 10)
    model.fit(features, labels)

    probabilities = model.predict_proba(features)
    assert probabilities.shape == (20, 2)
    assert np.isfinite(probabilities).all()
    np.testing.assert_allclose(probabilities.sum(axis=1), 1.0, atol=1e-6)
    assert set(model.predict(features)) <= set(CLASS_ORDER)

    artifact = tmp_path / f"{name}.joblib"
    model.save(artifact)
    restored = type(model).load(artifact)
    np.testing.assert_allclose(restored.predict_proba(features), probabilities)


@pytest.mark.parametrize("name", NEURAL_NAMES)
def test_neural_models_accept_masked_inputs_and_serialize(name: str, tmp_path: Path) -> None:
    tf.keras.backend.clear_session()
    batch = dummy_sequence_batch()
    config = NeuralModelConfig(
        rnn_units=5,
        lstm_units=4,
        dense_units=3,
        dropout_rate=0.1,
        seed=17,
        max_epochs=2,
        early_stopping_patience=1,
    )
    model = build_neural_model(
        name,
        sequence_feature_count=batch.sequences.shape[-1],
        static_feature_count=batch.static_features.shape[-1],
        config=config,
    )

    assert model.model.output_shape == (None, 1)
    input_shapes = {tensor.name.split(":")[0]: tuple(tensor.shape) for tensor in model.model.inputs}
    assert input_shapes["sequence"] == (None, None, 7)
    assert input_shapes["mask"] == (None, None)
    assert input_shapes["static"] == (None, 3)
    probabilities = model.predict_proba(batch)
    assert probabilities.shape == (12, 2)
    assert np.isfinite(probabilities).all()
    np.testing.assert_allclose(probabilities.sum(axis=1), 1.0, atol=1e-6)
    assert set(model.predict(batch)) <= set(CLASS_ORDER)
    changed_padding = batch.sequences.copy()
    changed_padding[~batch.mask] = 99.0
    padded_batch = SequenceBatch(
        batch.patient_ids, changed_padding, batch.mask, batch.static_features, batch.labels
    )
    np.testing.assert_allclose(model.predict_proba(padded_batch), probabilities, atol=1e-6)

    artifact = tmp_path / f"{name}.keras"
    model.save(artifact)
    restored = type(model).load(artifact, name=name, config=config)
    np.testing.assert_allclose(restored.predict_proba(batch), probabilities, atol=1e-6)
    del model, restored
    tf.keras.backend.clear_session()
    gc.collect()


def test_hybrid_uses_simple_rnn_sequences_then_lstm() -> None:
    tf.keras.backend.clear_session()
    model = build_neural_model(
        "hybrid_rnn_lstm", sequence_feature_count=7, static_feature_count=3
    ).model
    rnn = model.get_layer("simple_rnn")
    lstm = model.get_layer("lstm")

    assert rnn.return_sequences is True
    assert lstm.return_sequences is False
    assert [layer.name for layer in model.layers].index("simple_rnn") < [
        layer.name for layer in model.layers
    ].index("lstm")
    assert "dropout" in {layer.name for layer in model.layers}


def test_early_stopping_restores_best_validation_weights() -> None:
    callback = make_early_stopping(NeuralModelConfig(early_stopping_patience=3))

    assert callback.monitor == "val_loss"
    assert callback.patience == 3
    assert callback.restore_best_weights is True


def test_neural_adapter_fit_uses_fold_local_validation_data() -> None:
    tf.keras.backend.clear_session()
    batch = dummy_sequence_batch()
    config = NeuralModelConfig(
        rnn_units=3,
        lstm_units=3,
        dense_units=2,
        max_epochs=1,
        batch_size=4,
        early_stopping_patience=1,
    )
    model = build_neural_model(
        "simple_rnn",
        sequence_feature_count=7,
        static_feature_count=3,
        config=config,
    )
    with pytest.raises(ValueError, match="epoch count"):
        model.fit(batch)

    history = model.fit(batch, validation_data=(batch, None))
    assert "val_loss" in history.history
    assert model.predict_proba(batch).shape == (12, 2)
    tf.keras.backend.clear_session()


def test_model_factories_reject_bad_names_and_input_dimensions() -> None:
    with pytest.raises(ValueError, match="model_name"):
        build_traditional_model("xgboost")
    with pytest.raises(ValueError, match="model_name"):
        build_neural_model("gru", sequence_feature_count=4, static_feature_count=2)
    with pytest.raises(ValueError, match="feature counts"):
        build_neural_model("lstm", sequence_feature_count=0, static_feature_count=2)
