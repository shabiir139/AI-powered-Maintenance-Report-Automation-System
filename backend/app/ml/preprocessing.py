"""Text preprocessing helpers tailored to industrial maintenance logs."""

from __future__ import annotations

import re

_STOP_WORDS = frozenset(
    {
        "the",
        "and",
        "for",
        "with",
        "from",
        "that",
        "this",
        "was",
        "were",
        "are",
        "have",
        "has",
        "had",
        "been",
        "during",
        "after",
        "before",
        "found",
        "noted",
        "observed",
        "unit",
        "asset",
        "equipment",
        "machine",
        "issue",
        "report",
        "maintenance",
        "replaced",
        "checked",
        "inspected",
        "normal",
        "hours",
        "hour",
        "minutes",
        "days",
    }
)


def normalize_maintenance_text(text: str) -> str:
    """Lowercase, strip equipment serial codes, remove punctuation, and drop domain stopwords."""
    cleaned = text.lower()
    # Replace specific asset tags (e.g. pmp-101) so identical faults across units cluster together
    cleaned = re.sub(r"\b[a-z]{2,5}-\d{2,4}[a-z]?\b", " ", cleaned)
    cleaned = re.sub(r"[^a-z0-9\s]", " ", cleaned)
    tokens = [
        tok
        for tok in cleaned.split()
        if len(tok) > 2 and tok not in _STOP_WORDS and not tok.isdigit()
    ]
    return " ".join(tokens)


def build_issue_document(
    *,
    issue_title: str,
    description: str,
    component: str | None,
    root_cause: str | None,
    failure_mode: str,
) -> str:
    """Combine structured issue fields into a weighted text document for vectorization."""
    mode_token = failure_mode.replace("_", " ")
    # Repeat title, component, and failure mode slightly to boost signal over verbose prose
    parts = [
        issue_title,
        issue_title,
        mode_token,
        mode_token,
        component or "",
        description,
        root_cause or "",
    ]
    return normalize_maintenance_text(" ".join(parts))
