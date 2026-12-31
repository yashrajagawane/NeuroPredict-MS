"""Configurable traditional and recurrent model factories and common adapters."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Protocol, runtime_checkable

import joblib
import numpy as np
import tensorflow as tf
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

from ml.preprocessing import SequenceBatch

CLASS_ORDER = ("Non_MS", "MS")
TRADITIONAL_NAMES = (
    "logistic_regression",
    "random_forest",
    "hist_gradient_boosting",
    "rbf_svm",
)
NEURAL_NAMES = ("simple_rnn", "lstm", "hybrid_rnn_lstm")


@dataclass(frozen=True)
class TraditionalModelConfig:
    """Default hyperparameters; values may be overridden per factory call."""

    logistic_regression: dict[str, Any] = field(
        default_factory=lambda: {"C": 1.0, "max_iter": 1000, "solver": "lbfgs"}
    )
    random_forest: dict[str, Any] = field(
        default_factory=lambda: {
            "n_estimators": 300,
            "max_depth": None,
            "min_samples_leaf": 2,
            "class_weight": "balanced",
            "n_jobs": 1,
        }
    )
    hist_gradient_boosting: dict[str, Any] = field(
        default_factory=lambda: {
            "max_iter": 150,
            "learning_rate": 0.05,
            "max_leaf_nodes": 15,
            "l2_regularization": 1.0,
        }
    )
    rbf_svm: dict[str, Any] = field(
        default_factory=lambda: {"C": 1.0, "gamma": "scale", "probability": True}
    )


@dataclass(frozen=True)
class NeuralModelConfig:
    """Small regularized recurrent model defaults and reproducible fit settings."""

    rnn_units: int = 32
    lstm_units: int = 32
    dense_units: int = 16
    dropout_rate: float = 0.2
    l2_strength: float = 1e-4
    learning_rate: float = 1e-3
    max_epochs: int = 100
    batch_size: int = 32
    early_stopping_patience: int = 8
    seed: int = 42

    def __post_init__(self) -> None:
        if min(self.rnn_units, self.lstm_units, self.dense_units) < 1:
            raise ValueError("Neural layer widths must be positive")
        if not 0 <= self.dropout_rate < 1:
            raise ValueError("dropout_rate must be in [0, 1)")
        if self.l2_strength < 0 or self.learning_rate <= 0:
            raise ValueError("Regularization must be nonnegative and learning rate positive")
        if self.max_epochs < 1 or self.batch_size < 1 or self.early_stopping_patience < 1:
            raise ValueError("Epoch, batch, and patience settings must be positive")


@runtime_checkable
class BinaryProbabilityModel(Protocol):
    """Common fit/inference surface used by later fold runners."""

    def fit(self, inputs: Any, labels: Any = None, **kwargs: Any) -> BinaryProbabilityModel: ...

    def predict_proba(self, inputs: Any, **kwargs: Any) -> np.ndarray: ...

    def predict(self, inputs: Any, **kwargs: Any) -> np.ndarray: ...

    def save(self, path: Path) -> None: ...


def _merge_parameters(defaults: dict[str, Any], overrides: dict[str, Any] | None) -> dict[str, Any]:
    result = defaults.copy()
    if overrides:
        result.update(overrides)
    return result


def _traditional_estimator(
    model_name: str,
    *,
    seed: int,
    parameters: dict[str, Any] | None,
    config: TraditionalModelConfig,
) -> Any:
    name = model_name.casefold()
    options = asdict(config)
    if name == "logistic_regression":
        params = _merge_parameters(options[name], parameters)
        return Pipeline(
            [
                ("scale", StandardScaler()),
                ("classifier", LogisticRegression(random_state=seed, **params)),
            ]
        )
    if name == "random_forest":
        params = _merge_parameters(options[name], parameters)
        return RandomForestClassifier(random_state=seed, **params)
    if name == "hist_gradient_boosting":
        params = _merge_parameters(options[name], parameters)
        return HistGradientBoostingClassifier(random_state=seed, **params)
    if name == "rbf_svm":
        params = _merge_parameters(options[name], parameters)
        return Pipeline(
            [
                ("scale", StandardScaler()),
                ("classifier", SVC(kernel="rbf", random_state=seed, **params)),
            ]
        )
    raise ValueError(f"Unknown traditional model: {model_name}")


class TraditionalModelAdapter:
    """String-label classifier adapter returning probabilities in CLASS_ORDER."""

    def __init__(self, name: str, estimator: Any, seed: int) -> None:
        self.name = name
        self.estimator = estimator
        self.seed = seed

    def fit(self, inputs: np.ndarray, labels: Any = None, **kwargs: Any) -> TraditionalModelAdapter:
        del kwargs
        if labels is None:
            raise ValueError("Traditional models require labels")
        self.estimator.fit(_feature_matrix(inputs), np.asarray(labels, dtype=str))
        return self

    def predict_proba(self, inputs: np.ndarray, **kwargs: Any) -> np.ndarray:
        del kwargs
        probabilities = self.estimator.predict_proba(_feature_matrix(inputs))
        model_classes = tuple(str(value) for value in self.estimator.classes_)
        if set(model_classes) != set(CLASS_ORDER):
            raise ValueError(f"Fitted estimator classes differ from {CLASS_ORDER}")
        return probabilities[:, [model_classes.index(label) for label in CLASS_ORDER]]

    def predict(self, inputs: np.ndarray, **kwargs: Any) -> np.ndarray:
        probabilities = self.predict_proba(inputs, **kwargs)
        return np.asarray(CLASS_ORDER, dtype=object)[probabilities.argmax(axis=1)]

    def save(self, path: Path) -> None:
        destination = Path(path)
        destination.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(self, destination)

    @classmethod
    def load(cls, path: Path) -> TraditionalModelAdapter:
        model = joblib.load(path)
        if not isinstance(model, cls):
            raise TypeError("Serialized artifact is not a TraditionalModelAdapter")
        return model


def _feature_matrix(inputs: Any) -> np.ndarray:
    matrix = np.asarray(inputs, dtype=np.float64)
    if matrix.ndim != 2 or not matrix.shape[0] or not matrix.shape[1]:
        raise ValueError("Traditional model inputs must be a non-empty 2D feature matrix")
    if not np.isfinite(matrix).all():
        raise ValueError("Traditional model inputs must contain only finite values")
    return matrix


def build_traditional_model(
    model_name: str,
    *,
    seed: int = 42,
    parameters: dict[str, Any] | None = None,
    config: TraditionalModelConfig | None = None,
) -> TraditionalModelAdapter:
    """Build an unfitted traditional classifier with probability support."""

    name = model_name.casefold()
    if name not in TRADITIONAL_NAMES:
        raise ValueError(f"model_name must be one of {TRADITIONAL_NAMES}")
    estimator = _traditional_estimator(
        name,
        seed=seed,
        parameters=parameters,
        config=config or TraditionalModelConfig(),
    )
    return TraditionalModelAdapter(name, estimator, seed)


def _keras_inputs(
    sequence_feature_count: int,
    static_feature_count: int,
) -> tuple[tf.keras.layers.Input, tf.keras.layers.Input, tf.keras.layers.Input]:
    if sequence_feature_count < 1 or static_feature_count < 1:
        raise ValueError("Sequence and separate static feature counts must be positive")
    sequence = tf.keras.Input(
        shape=(None, sequence_feature_count), dtype="float32", name="sequence"
    )
    mask = tf.keras.Input(shape=(None,), dtype="bool", name="mask")
    static = tf.keras.Input(shape=(static_feature_count,), dtype="float32", name="static")
    return sequence, mask, static


def build_neural_network(
    model_name: str,
    *,
    sequence_feature_count: int,
    static_feature_count: int,
    config: NeuralModelConfig | None = None,
) -> tf.keras.Model:
    """Create and compile a masked RNN, LSTM, or SimpleRNN→LSTM network."""

    name = model_name.casefold()
    if name not in NEURAL_NAMES:
        raise ValueError(f"model_name must be one of {NEURAL_NAMES}")
    settings = config or NeuralModelConfig()
    tf.keras.utils.set_random_seed(settings.seed)
    tf.config.experimental.enable_op_determinism()
    sequence, mask, static = _keras_inputs(sequence_feature_count, static_feature_count)
    regularizer = tf.keras.regularizers.l2(settings.l2_strength)
    if name == "simple_rnn":
        encoded = tf.keras.layers.SimpleRNN(
            settings.rnn_units,
            kernel_regularizer=regularizer,
            recurrent_regularizer=regularizer,
            name="simple_rnn",
        )(sequence, mask=mask)
    elif name == "lstm":
        encoded = tf.keras.layers.LSTM(
            settings.lstm_units,
            kernel_regularizer=regularizer,
            recurrent_regularizer=regularizer,
            name="lstm",
        )(sequence, mask=mask)
    else:
        encoded = tf.keras.layers.SimpleRNN(
            settings.rnn_units,
            return_sequences=True,
            kernel_regularizer=regularizer,
            recurrent_regularizer=regularizer,
            name="simple_rnn",
        )(sequence, mask=mask)
        encoded = tf.keras.layers.LSTM(
            settings.lstm_units,
            kernel_regularizer=regularizer,
            recurrent_regularizer=regularizer,
            name="lstm",
        )(encoded, mask=mask)
    if settings.dropout_rate:
        encoded = tf.keras.layers.Dropout(settings.dropout_rate, name="dropout")(encoded)
    combined = tf.keras.layers.Concatenate(name="join_static_features")([encoded, static])
    hidden = tf.keras.layers.Dense(
        settings.dense_units,
        activation="relu",
        kernel_regularizer=regularizer,
        name="dense_hidden",
    )(combined)
    output = tf.keras.layers.Dense(1, activation="sigmoid", name="ms_probability")(hidden)
    model = tf.keras.Model(
        inputs={"sequence": sequence, "mask": mask, "static": static}, outputs=output
    )
    model.compile(
        optimizer=tf.keras.optimizers.Adam(learning_rate=settings.learning_rate),
        loss="binary_crossentropy",
        metrics=[
            tf.keras.metrics.BinaryAccuracy(name="binary_accuracy"),
            tf.keras.metrics.AUC(name="auc"),
        ],
    )
    return model


def make_early_stopping(config: NeuralModelConfig) -> tf.keras.callbacks.EarlyStopping:
    """Create the configured validation-loss early-stopping callback."""

    return tf.keras.callbacks.EarlyStopping(
        monitor="val_loss",
        patience=config.early_stopping_patience,
        mode="min",
        restore_best_weights=True,
    )


class NeuralModelAdapter:
    """Sequence-model adapter returning probabilities in CLASS_ORDER."""

    def __init__(
        self,
        name: str,
        model: tf.keras.Model,
        config: NeuralModelConfig,
    ) -> None:
        self.name = name
        self.model = model
        self.config = config

    def fit(
        self,
        inputs: SequenceBatch | dict[str, np.ndarray],
        labels: Any = None,
        *,
        validation_data: tuple[SequenceBatch | dict[str, np.ndarray], Any] | None = None,
        epochs: int | None = None,
        **kwargs: Any,
    ) -> tf.keras.callbacks.History:
        if epochs is not None and epochs < 1:
            raise ValueError("epochs must be positive")
        if validation_data is None and epochs is None:
            raise ValueError("Fixed-epoch neural fitting requires an explicit epoch count")
        y = _binary_labels(labels if labels is not None else _batch_labels(inputs))
        fit_kwargs: dict[str, Any] = {}
        callbacks: list[tf.keras.callbacks.Callback] = []
        if validation_data is not None:
            valid_inputs, valid_labels = validation_data
            validation_y = _binary_labels(
                valid_labels if valid_labels is not None else _batch_labels(valid_inputs)
            )
            fit_kwargs["validation_data"] = (_sequence_inputs(valid_inputs), validation_y)
            callbacks.append(make_early_stopping(self.config))
        return self.model.fit(
            _sequence_inputs(inputs),
            y,
            epochs=epochs or self.config.max_epochs,
            batch_size=self.config.batch_size,
            callbacks=callbacks,
            verbose=0,
            **fit_kwargs,
            **kwargs,
        )

    def predict_proba(
        self,
        inputs: SequenceBatch | dict[str, np.ndarray],
        **kwargs: Any,
    ) -> np.ndarray:
        probabilities = np.asarray(
            self.model.predict(_sequence_inputs(inputs), verbose=0, **kwargs), dtype=np.float64
        ).reshape(-1)
        return np.column_stack((1.0 - probabilities, probabilities))

    def predict(
        self,
        inputs: SequenceBatch | dict[str, np.ndarray],
        **kwargs: Any,
    ) -> np.ndarray:
        probabilities = self.predict_proba(inputs, **kwargs)
        return np.asarray(CLASS_ORDER, dtype=object)[probabilities.argmax(axis=1)]

    def save(self, path: Path) -> None:
        destination = Path(path)
        if destination.suffix != ".keras":
            raise ValueError("Neural model artifacts must use the .keras extension")
        destination.parent.mkdir(parents=True, exist_ok=True)
        self.model.save(destination)

    @classmethod
    def load(
        cls,
        path: Path,
        *,
        name: str,
        config: NeuralModelConfig | None = None,
    ) -> NeuralModelAdapter:
        model = tf.keras.models.load_model(path, compile=False)
        return cls(name, model, config or NeuralModelConfig())


def _batch_labels(inputs: SequenceBatch | dict[str, np.ndarray]) -> np.ndarray:
    if isinstance(inputs, SequenceBatch):
        if inputs.labels is None:
            raise ValueError("SequenceBatch has no labels; pass labels explicitly to fit")
        return inputs.labels
    if "labels" not in inputs:
        raise ValueError("Labels must be supplied separately when inputs are not a SequenceBatch")
    return np.asarray(inputs["labels"])


def _binary_labels(labels: Any) -> np.ndarray:
    values = np.asarray(labels).reshape(-1)
    if values.size == 0 or not set(str(value) for value in values) <= set(CLASS_ORDER):
        raise ValueError(f"Labels must use only {CLASS_ORDER}")
    return np.asarray([str(value) == "MS" for value in values], dtype=np.float32)


def _sequence_inputs(
    inputs: SequenceBatch | dict[str, np.ndarray],
) -> dict[str, np.ndarray]:
    if isinstance(inputs, SequenceBatch):
        values = {
            "sequence": inputs.sequences,
            "mask": inputs.mask,
            "static": inputs.static_features,
        }
    else:
        values = {key: np.asarray(inputs[key]) for key in ("sequence", "mask", "static")}
    sequence = np.asarray(values["sequence"], dtype=np.float32)
    mask = np.asarray(values["mask"], dtype=bool)
    static = np.asarray(values["static"], dtype=np.float32)
    if sequence.ndim != 3 or mask.shape != sequence.shape[:2] or static.ndim != 2:
        raise ValueError(
            "Expected sequence [patients, visits, features], mask [patients, visits], static [patients, features]"
        )
    if sequence.shape[0] != static.shape[0] or not mask.any(axis=1).all():
        raise ValueError("Sequence, mask, and static rows must align and contain a real visit")
    return {"sequence": sequence, "mask": mask, "static": static}


def build_neural_model(
    model_name: str,
    *,
    sequence_feature_count: int,
    static_feature_count: int,
    config: NeuralModelConfig | None = None,
) -> NeuralModelAdapter:
    """Build an unfitted neural adapter and compiled recurrent network."""

    settings = config or NeuralModelConfig()
    model = build_neural_network(
        model_name,
        sequence_feature_count=sequence_feature_count,
        static_feature_count=static_feature_count,
        config=settings,
    )
    return NeuralModelAdapter(model_name.casefold(), model, settings)
