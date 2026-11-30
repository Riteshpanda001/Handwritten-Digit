"""
Handwriting Quality Evaluator analyzing stroke structure, centering, density, and classifier consensus.
"""
import numpy as np
from typing import Dict, Any, List


class HandwritingQualityEvaluator:
    """
    Evaluates how correctly and clearly a digit is written ("Handwriting Quality / Correctness Rating").
    Calculates a Quality Score (0 - 100%) and feedback based on:
    1. Multi-Algorithm Consensus (CNN, SVM, KNN, Random Forest agreement)
    2. Confidence Aggregate across classifiers
    3. Image stroke structure, stroke density, and center-of-mass alignment
    4. Structural similarity to canonical reference digit prototypes
    """

    @staticmethod
    def evaluate(
        input_2d: np.ndarray,
        cnn_pred: int,
        cnn_confidence: float,
        classical_predictions: Dict[str, Dict[str, Any]],
        similarity_score: float
    ) -> Dict[str, Any]:
        """
        Computes handwriting quality score, quality tier level, and textual evaluation summary.
        Works consistently with input_2d normalized in the range [0.0, 1.0].
        """
        img = np.array(input_2d, dtype=np.float32).reshape(28, 28)
        if img.max() > 1.0:
            img = img / 255.0

        # Collect predictions from all available algorithms
        all_preds = [cnn_pred]
        all_confidences = [cnn_confidence]

        for key, res in classical_predictions.items():
            if "predicted_digit" in res:
                all_preds.append(res["predicted_digit"])
            if "confidence" in res:
                all_confidences.append(res["confidence"])

        # 1. Multi-Algorithm Consensus Ratio (weight: 35%)
        most_common_digit = max(set(all_preds), key=all_preds.count)
        consensus_count = all_preds.count(most_common_digit)
        consensus_ratio = consensus_count / len(all_preds) if all_preds else 1.0

        # 2. Confidence Mean (weight: 30%)
        mean_confidence = float(np.mean(all_confidences)) if all_confidences else cnn_confidence
        mean_confidence = float(np.clip(mean_confidence, 0.0, 1.0))

        # 3. Image Stroke Quality, Density & Centering (weight: 25%)
        # Pixel values in [0.0, 1.0]; threshold at 0.15 for active ink
        stroke_mask = img > 0.15
        non_zeros = int(np.count_nonzero(stroke_mask))
        total_pixels = 28 * 28
        fill_ratio = non_zeros / float(total_pixels)

        # Stroke density factor (ideal fill ratio for handwritten digits is ~8% to 28% of canvas)
        if 0.08 <= fill_ratio <= 0.28:
            density_score = 1.0
        elif 0.04 <= fill_ratio < 0.08 or 0.28 < fill_ratio <= 0.38:
            density_score = 0.75
        elif fill_ratio < 0.04:
            density_score = 0.35
        else:
            density_score = 0.45

        # Centering analysis via Center of Mass
        y_indices, x_indices = np.where(stroke_mask)
        if len(x_indices) > 0:
            center_x = float(np.mean(x_indices))
            center_y = float(np.mean(y_indices))
            # Distance from image geometric center (13.5, 13.5)
            center_dist = float(np.sqrt((center_x - 13.5) ** 2 + (center_y - 13.5) ** 2))
            centering_score = float(np.clip(1.0 - (center_dist / 14.0), 0.0, 1.0))
        else:
            centering_score = 0.0

        stroke_score = 0.6 * density_score + 0.4 * centering_score

        # 4. Template Similarity score (weight: 10%)
        sim_score = float(np.clip(similarity_score, 0.0, 1.0))

        # Composite Quality Score calculation (0.0 to 100.0)
        raw_quality = (
            (consensus_ratio * 35.0) +
            (mean_confidence * 30.0) +
            (stroke_score * 25.0) +
            (sim_score * 10.0)
        )

        quality_score = round(float(np.clip(raw_quality, 0.0, 100.0)), 1)

        # Determine Quality Level Tier & Feedback
        if quality_score >= 85.0:
            quality_level = "Excellent"
            feedback = f"Exceptionally clear stroke geometry with {consensus_count}/{len(all_preds)} model consensus."
        elif quality_score >= 70.0:
            quality_level = "Good"
            feedback = f"Well-formed digit stroke with strong classification alignment ({consensus_count}/{len(all_preds)} models agree)."
        elif quality_score >= 50.0:
            quality_level = "Fair"
            feedback = "Recognizable digit shape, though stroke thickness or centering shows minor variance."
        else:
            quality_level = "Needs Improvement"
            feedback = "Faint, distorted, or off-center stroke. Try drawing thicker, centered strokes for clearer recognition."

        return {
            "quality_score": quality_score,
            "quality_level": quality_level,
            "feedback": feedback,
            "algorithm_consensus_ratio": round(consensus_ratio, 2),
            "consensus_count": consensus_count,
            "total_algorithms": len(all_preds),
            "mean_confidence": round(mean_confidence, 4),
            "stroke_clarity_score": round(stroke_score, 2),
            "centering_score": round(centering_score, 2),
            "stroke_density": round(fill_ratio, 3)
        }
