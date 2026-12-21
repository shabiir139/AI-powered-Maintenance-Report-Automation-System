"""TF-IDF + Agglomerative clustering model for recurring maintenance issue detection."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import numpy as np
from sklearn.cluster import AgglomerativeClustering
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.ml.preprocessing import build_issue_document


@dataclass(slots=True)
class IssueRecordForML:
    id: int
    equipment_id: str
    component: str | None
    issue_title: str
    description: str
    root_cause: str | None
    failure_mode: str
    severity: str
    downtime_hours: float


@dataclass(slots=True)
class DiscoveredCluster:
    cluster_index: int
    issue_ids: list[int]
    top_keywords: list[str]
    dominant_failure_mode: str
    avg_similarity: float
    is_recurring: bool
    similarities_by_issue: dict[int, float] = field(default_factory=dict)


@dataclass(slots=True)
class ClusteringArtifacts:
    vectorizer: TfidfVectorizer
    similarity_matrix: np.ndarray[Any, Any]
    labels: np.ndarray[Any, Any]
    clusters: list[DiscoveredCluster]
    documents: list[str]


class RecurringIssueClusterer:
    """Clusters semantically similar maintenance issues using TF-IDF and cosine distance."""

    def __init__(self, similarity_threshold: float = 0.28, min_samples: int = 3) -> None:
        self.similarity_threshold = similarity_threshold
        self.min_samples = min_samples
        self.vectorizer = TfidfVectorizer(
            ngram_range=(1, 2),
            max_features=1200,
            sublinear_tf=True,
            min_df=1,
        )

    def fit_predict(self, records: list[IssueRecordForML]) -> ClusteringArtifacts:
        documents = [
            build_issue_document(
                issue_title=rec.issue_title,
                description=rec.description,
                component=rec.component,
                root_cause=rec.root_cause,
                failure_mode=rec.failure_mode,
            )
            for rec in records
        ]

        if not records:
            return ClusteringArtifacts(
                vectorizer=self.vectorizer,
                similarity_matrix=np.empty((0, 0)),
                labels=np.array([], dtype=int),
                clusters=[],
                documents=[],
            )

        # Guard against documents becoming completely empty after stopword filtering
        safe_docs = [
            doc if doc.strip() else rec.failure_mode.replace("_", " ")
            for doc, rec in zip(documents, records, strict=True)
        ]
        matrix = self.vectorizer.fit_transform(safe_docs)
        sim_matrix = cosine_similarity(matrix)

        if len(records) < 2:
            labels = np.array([0], dtype=int)
        else:
            distance_matrix = np.clip(1.0 - sim_matrix, 0.0, 1.0)
            np.fill_diagonal(distance_matrix, 0.0)
            distance_threshold = float(np.clip(1.0 - self.similarity_threshold, 0.15, 0.90))
            model = AgglomerativeClustering(
                n_clusters=None,
                metric="precomputed",
                linkage="average",
                distance_threshold=distance_threshold,
            )
            labels = model.fit_predict(distance_matrix)

        feature_names = np.array(self.vectorizer.get_feature_names_out())
        record_by_id = {rec.id: rec for rec in records}

        clusters: list[DiscoveredCluster] = []
        for cluster_label in sorted({int(lbl) for lbl in labels}):
            indices = [idx for idx, lbl in enumerate(labels) if int(lbl) == cluster_label]
            cluster_issue_ids = [records[idx].id for idx in indices]

            # Extract top TF-IDF terms across the cluster centroid
            sub_matrix = matrix[indices]
            mean_tfidf = np.asarray(sub_matrix.mean(axis=0)).ravel()
            top_indices = mean_tfidf.argsort()[::-1][:6]
            top_keywords = [str(feature_names[i]) for i in top_indices if mean_tfidf[i] > 0.0]

            # Compute intra-cluster similarity
            if len(indices) == 1:
                avg_sim = 1.0
                sims_by_issue = {cluster_issue_ids[0]: 1.0}
            else:
                sub_sim = sim_matrix[np.ix_(indices, indices)]
                triu_idx = np.triu_indices(len(indices), k=1)
                avg_sim = float(sub_sim[triu_idx].mean()) if len(triu_idx[0]) else 1.0
                sims_by_issue = {}
                for local_i, global_idx in enumerate(indices):
                    row = np.delete(sub_sim[local_i], local_i)
                    sims_by_issue[records[global_idx].id] = round(float(row.mean()), 4)

            mode_counts: dict[str, int] = {}
            for issue_id in cluster_issue_ids:
                mode = record_by_id[issue_id].failure_mode
                mode_counts[mode] = mode_counts.get(mode, 0) + 1
            dominant_mode = max(mode_counts.items(), key=lambda pair: pair[1])[0]

            clusters.append(
                DiscoveredCluster(
                    cluster_index=cluster_label,
                    issue_ids=cluster_issue_ids,
                    top_keywords=top_keywords,
                    dominant_failure_mode=dominant_mode,
                    avg_similarity=round(avg_sim, 4),
                    is_recurring=len(cluster_issue_ids) >= 2,
                    similarities_by_issue=sims_by_issue,
                )
            )

        clusters.sort(
            key=lambda c: (c.is_recurring, len(c.issue_ids), c.avg_similarity), reverse=True
        )
        return ClusteringArtifacts(
            vectorizer=self.vectorizer,
            similarity_matrix=sim_matrix,
            labels=labels,
            clusters=clusters,
            documents=safe_docs,
        )
