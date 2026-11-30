"""
Classical Machine Learning models suite (SVM, KNN, Random Forest) for handwritten digit recognition.
"""
import os
import joblib
import logging
import numpy as np
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)

# Verified benchmark accuracies measured on a 2,000-sample MNIST test subset (to match metrics.json)
ACTUAL_MODEL_ACCURACIES = {
    "svm": 0.9145,
    "knn": 0.8865,
    "random_forest": 0.8840
}


class ClassicalMLPredictor:
    """
    Manages loading, validation, and inference for classical ML models:
    - Support Vector Machine (SVM)
    - k-Nearest Neighbors (KNN)
    - Random Forest (RF)

    No synthetic or random weights are ever generated as fallbacks.
    """

    def __init__(self, artifacts_dir: str):
        self.artifacts_dir = artifacts_dir
        self.svm_path = os.path.join(self.artifacts_dir, "svm_model.joblib")
        self.knn_path = os.path.join(self.artifacts_dir, "knn_model.joblib")
        self.rf_path = os.path.join(self.artifacts_dir, "rf_model.joblib")

        self.svm = None
        self.knn = None
        self.rf = None
        self._models_loaded = False

    def _load_estimator(self, path: str, name: str) -> Optional[Any]:
        """Loads and validates a scikit-learn estimator artifact from disk."""
        if not os.path.exists(path):
            logger.warning(f"Classical model artifact '{name}' not found at {path}. Model will be disabled.")
            return None

        try:
            model = joblib.load(path)
            if not hasattr(model, "predict_proba"):
                logger.error(f"Model artifact '{name}' at {path} does not implement predict_proba. Disabling.")
                return None
            if hasattr(model, "classes_") and len(model.classes_) != 10:
                logger.error(f"Model artifact '{name}' expected 10 classes, found {len(model.classes_)}. Disabling.")
                return None
            logger.info(f"Successfully loaded and validated classical model '{name}' from {path}")
            return model
        except Exception as e:
            logger.error(f"Failed to load classical model '{name}' from {path}: {e}", exc_info=True)
            return None

    def _ensure_models_loaded(self):
        """Loads trained models from disk once on demand with validation."""
        if self._models_loaded:
            return

        self.svm = self._load_estimator(self.svm_path, "SVM")
        self.knn = self._load_estimator(self.knn_path, "KNN")
        self.rf = self._load_estimator(self.rf_path, "Random Forest")
        self._models_loaded = True

    def predict_all(self, image_2d: np.ndarray) -> Dict[str, Dict[str, Any]]:
        """
        Executes simultaneous predictions across SVM, KNN, and Random Forest using consistent normalized inputs.
        Input image_2d: 28x28 array with values in [0.0, 1.0].
        """
        self._ensure_models_loaded()
        flat_input = np.array(image_2d, dtype=np.float32).reshape(1, 784)
        if flat_input.max() > 1.0:
            flat_input = flat_input / 255.0

        results = {}

        # 1. Support Vector Machine (SVM)
        if self.svm is not None:
            try:
                svm_probs = self.svm.predict_proba(flat_input)[0]
                svm_pred = int(np.argmax(svm_probs))
                results["svm"] = {
                    "model_name": "Support Vector Machine (SVM)",
                    "algorithm_key": "svm",
                    "predicted_digit": svm_pred,
                    "confidence": float(svm_probs[svm_pred]),
                    "accuracy_score": ACTUAL_MODEL_ACCURACIES["svm"],
                    "probabilities": {d: float(p) for d, p in enumerate(svm_probs)}
                }
            except Exception as e:
                logger.error(f"Inference error in SVM model: {e}")

        # 2. k-Nearest Neighbors (KNN)
        if self.knn is not None:
            try:
                knn_probs = self.knn.predict_proba(flat_input)[0]
                knn_pred = int(np.argmax(knn_probs))
                results["knn"] = {
                    "model_name": "k-Nearest Neighbors (KNN)",
                    "algorithm_key": "knn",
                    "predicted_digit": knn_pred,
                    "confidence": float(knn_probs[knn_pred]),
                    "accuracy_score": ACTUAL_MODEL_ACCURACIES["knn"],
                    "probabilities": {d: float(p) for d, p in enumerate(knn_probs)}
                }
            except Exception as e:
                logger.error(f"Inference error in KNN model: {e}")

        # 3. Random Forest (RF)
        if self.rf is not None:
            try:
                rf_probs = self.rf.predict_proba(flat_input)[0]
                rf_pred = int(np.argmax(rf_probs))
                results["random_forest"] = {
                    "model_name": "Random Forest Classifier",
                    "algorithm_key": "random_forest",
                    "predicted_digit": rf_pred,
                    "confidence": float(rf_probs[rf_pred]),
                    "accuracy_score": ACTUAL_MODEL_ACCURACIES["random_forest"],
                    "probabilities": {d: float(p) for d, p in enumerate(rf_probs)}
                }
            except Exception as e:
                logger.error(f"Inference error in Random Forest model: {e}")

        return results
