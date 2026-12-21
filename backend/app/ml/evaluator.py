"""Evaluation metrics and drift monitoring for the ML clustering pipeline."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np
from sklearn.metrics import silhouette_score

from app.ml.clustering import ClusteringArtifacts


@dataclass(slots=True)
class EvaluationReport:
    issue_count: int
    cluster_count: int
    recurring_cluster_count: int
    silhouette: float | None
    avg_intra_cluster_similarity: float
    singleton_ratio: float
    drift_detected: bool
    drift_reason: str | None
    vocabulary_size: int

    def to_dict(self) -> dict[str, Any]:
        return {
            "issue_count": self.issue_count,
            "cluster_count": self.cluster_count,
            "recurring_cluster_count": self.recurring_cluster_count,
            "silhouette_score": self.silhouette,
            "avg_intra_cluster_similarity": self.avg_intra_cluster_similarity,
            "singleton_ratio": self.singleton_ratio,
            "drift_detected": self.drift_detected,
            "drift_reason": self.drift_reason,
            "vocabulary_size": self.vocabulary_size,
        }


def evaluate_clustering(
    artifacts: ClusteringArtifacts,
    *,
    min_silhouette_threshold: float = 0.15,
    previous_vocabulary_size: int | None = None,
) -> EvaluationReport:
    """Compute cluster quality metrics and detect potential concept/data drift."""
    n_samples = len(artifacts.labels)
    unique_labels = {int(lbl) for lbl in artifacts.labels}
    n_clusters = len(unique_labels)
    recurring_count = sum(1 for c in artifacts.clusters if c.is_recurring)
    singleton_count = sum(1 for c in artifacts.clusters if len(c.issue_ids) == 1)
    singleton_ratio = round(singleton_count / n_clusters, 4) if n_clusters else 0.0

    silhouette: float | None = None
    if n_samples >= 4 and 2 <= n_clusters < n_samples:
        distance_matrix = np.clip(1.0 - artifacts.similarity_matrix, 0.0, 1.0)
        np.fill_diagonal(distance_matrix, 0.0)
        try:
            silhouette = round(
                float(silhouette_score(distance_matrix, artifacts.labels, metric="precomputed")),
                4,
            )
        except ValueError:
            silhouette = None

    recurring_sims = [c.avg_similarity for c in artifacts.clusters if c.is_recurring]
    avg_intra_sim = round(float(np.mean(recurring_sims)), 4) if recurring_sims else 0.0

    vocab_size = (
        len(artifacts.vectorizer.vocabulary_) if hasattr(artifacts.vectorizer, "vocabulary_") else 0
    )

    drift_reasons: list[str] = []
    if silhouette is not None and silhouette < min_silhouette_threshold:
        drift_reasons.append(
            f"Silhouette score ({silhouette:.3f}) dropped below threshold "
            f"({min_silhouette_threshold:.3f})."
        )
    if n_samples >= 8 and singleton_ratio > 0.75:
        drift_reasons.append(
            f"High singleton cluster ratio ({singleton_ratio:.0%}) indicates "
            "emerging novel fault types."
        )
    if (
        previous_vocabulary_size
        and previous_vocabulary_size > 20
        and vocab_size > previous_vocabulary_size * 1.6
    ):
        drift_reasons.append(
            f"Vocabulary expanded from {previous_vocabulary_size} to {vocab_size} terms "
            "(>60% shift)."
        )

    return EvaluationReport(
        issue_count=n_samples,
        cluster_count=n_clusters,
        recurring_cluster_count=recurring_count,
        silhouette=silhouette,
        avg_intra_cluster_similarity=avg_intra_sim,
        singleton_ratio=singleton_ratio,
        drift_detected=bool(drift_reasons),
        drift_reason=" ".join(drift_reasons) if drift_reasons else None,
        vocabulary_size=vocab_size,
    )
