"""Pluggable LLM summarization service (OpenAI, Gemini, and deterministic local fallback)."""

from __future__ import annotations

import json
import logging
import re
from dataclasses import dataclass, field
from typing import Any

import httpx

from app.core.config import Settings
from app.services.pdf_extractor import ExtractedReport

logger = logging.getLogger(__name__)

_FAILURE_MODE_KEYWORDS: dict[str, tuple[str, ...]] = {
    "bearing_wear": ("bearing", "vibration", "spalling", "raceway", "shaft play", "lubrication"),
    "seal_leak": ("seal", "leak", "leakage", "gasket", "drip", "seepage", "o-ring", "packing"),
    "overheating": ("overheat", "temperature", "thermal", "hot", "cooling", "heat exchanger"),
    "electrical_fault": (
        "electrical",
        "voltage",
        "breaker",
        "relay",
        "sensor",
        "short",
        "insulation",
        "vfd",
        "wiring",
    ),
    "pressure_drop": ("pressure", "cavitation", "suction", "discharge", "valve", "clog", "filter"),
    "belt_alignment": ("belt", "misalignment", "coupling", "tension", "pulley", "sheave"),
    "corrosion": ("corrosion", "rust", "pitting", "erosion", "oxidation", "scale"),
    "hydraulic_failure": ("hydraulic", "actuator", "cylinder", "hose", "fluid", "accumulator"),
}


@dataclass(slots=True)
class SummarizedIssue:
    equipment_id: str
    equipment_name: str
    component: str | None
    issue_title: str
    description: str
    root_cause: str | None
    action_taken: str | None
    failure_mode: str
    severity: str
    downtime_hours: float


@dataclass(slots=True)
class SummaryResult:
    summary: str
    recommended_actions: list[str] = field(default_factory=list)
    overall_severity: str = "medium"
    provider_used: str = "local_fallback"
    issues: list[SummarizedIssue] = field(default_factory=list)


_SEVERITY_RANK = {"low": 1, "medium": 2, "high": 3, "critical": 4}


def classify_failure_mode(text: str) -> str:
    """Classify an issue description into a standardized maintenance failure mode."""
    lowered = text.lower()
    best_mode = "general_wear"
    best_hits = 0
    for mode, keywords in _FAILURE_MODE_KEYWORDS.items():
        hits = sum(1 for kw in keywords if kw in lowered)
        if hits > best_hits:
            best_hits = hits
            best_mode = mode
    return best_mode


def _highest_severity(severities: list[str]) -> str:
    if not severities:
        return "medium"
    return max(severities, key=lambda s: _SEVERITY_RANK.get(s.lower(), 2))


def _extract_json_object(raw_text: str) -> dict[str, Any]:
    """Safely parse JSON from LLM output, stripping markdown code fences if present."""
    cleaned = raw_text.strip()
    fence_match = re.search(r"```(?:json)?\s*(\{.*\})\s*```", cleaned, re.DOTALL)
    if fence_match:
        cleaned = fence_match.group(1)
    return json.loads(cleaned)  # type: ignore[no-any-return]


class LLMSummarizer:
    """Summarizes extracted maintenance reports into structured, validated JSON."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    def _select_provider(self) -> str:
        choice = self._settings.llm_provider
        if choice == "openai" and self._settings.openai_api_key:
            return "openai"
        if choice == "gemini" and self._settings.gemini_api_key:
            return "gemini"
        if choice == "local_fallback":
            return "local_fallback"
        if choice == "auto":
            if self._settings.openai_api_key:
                return "openai"
            if self._settings.gemini_api_key:
                return "gemini"
        return "local_fallback"

    def summarize(self, extracted: ExtractedReport) -> SummaryResult:
        provider = self._select_provider()
        if provider == "openai":
            try:
                return self._summarize_with_openai(extracted)
            except Exception as exc:
                logger.warning("OpenAI summarization failed, using local fallback: %s", exc)
        elif provider == "gemini":
            try:
                return self._summarize_with_gemini(extracted)
            except Exception as exc:
                logger.warning("Gemini summarization failed, using local fallback: %s", exc)

        return self._summarize_locally(extracted)

    def _build_prompt(self, extracted: ExtractedReport) -> str:
        draft_lines = [
            {
                "equipment_id": issue.equipment_id,
                "equipment_name": issue.equipment_name,
                "component": issue.component,
                "issue_title": issue.issue_title,
                "description": issue.description,
                "root_cause": issue.root_cause,
                "action_taken": issue.action_taken,
                "severity": issue.severity,
                "downtime_hours": issue.downtime_hours,
            }
            for issue in extracted.issues
        ]
        allowed_modes = ", ".join([*list(_FAILURE_MODE_KEYWORDS.keys()), "general_wear"])
        return (
            "You are a senior reliability engineer analyzing an industrial maintenance PDF report."
            "\nReturn ONLY a valid JSON object matching this exact schema:\n"
            "{\n"
            '  "summary": "2-3 sentence executive summary of key equipment risks and downtime.",\n'
            '  "recommended_actions": ["concrete action 1", "concrete action 2"],\n'
            '  "overall_severity": "low|medium|high|critical",\n'
            '  "issues": [\n'
            "    {\n"
            '      "equipment_id": "string",\n'
            '      "equipment_name": "string",\n'
            '      "component": "string or null",\n'
            '      "issue_title": "concise title",\n'
            '      "description": "technical summary",\n'
            '      "root_cause": "string or null",\n'
            '      "action_taken": "string or null",\n'
            f'      "failure_mode": "one of: {allowed_modes}",\n'
            '      "severity": "low|medium|high|critical",\n'
            '      "downtime_hours": 0.0\n'
            "    }\n"
            "  ]\n"
            "}\n\n"
            f"Parsed Draft Issues:\n{json.dumps(draft_lines, indent=2)}\n\n"
            f"Report Excerpt:\n{extracted.raw_text[:8000]}"
        )

    def _parse_llm_payload(
        self, payload: dict[str, Any], provider_used: str, fallback_extracted: ExtractedReport
    ) -> SummaryResult:
        raw_issues = payload.get("issues") or []
        issues: list[SummarizedIssue] = []
        for item in raw_issues:
            description = str(item.get("description", "")).strip()
            title = str(item.get("issue_title", "")).strip() or "Equipment issue"
            mode = str(item.get("failure_mode", "")).strip() or classify_failure_mode(
                f"{title} {description}"
            )
            severity = str(item.get("severity", "medium")).strip().lower()
            if severity not in _SEVERITY_RANK:
                severity = "medium"
            issues.append(
                SummarizedIssue(
                    equipment_id=str(item.get("equipment_id", "GEN-001")).upper()[:80],
                    equipment_name=str(item.get("equipment_name", "Unknown Equipment"))[:160],
                    component=str(item["component"])[:120] if item.get("component") else None,
                    issue_title=title[:220],
                    description=description[:2000],
                    root_cause=str(item["root_cause"])[:1000] if item.get("root_cause") else None,
                    action_taken=(
                        str(item["action_taken"])[:1000] if item.get("action_taken") else None
                    ),
                    failure_mode=mode,
                    severity=severity,
                    downtime_hours=max(0.0, float(item.get("downtime_hours", 0.0) or 0.0)),
                )
            )

        if not issues:
            return self._summarize_locally(fallback_extracted)

        actions = [
            str(a).strip() for a in (payload.get("recommended_actions") or []) if str(a).strip()
        ]
        overall = str(payload.get("overall_severity", "")).lower()
        if overall not in _SEVERITY_RANK:
            overall = _highest_severity([i.severity for i in issues])

        return SummaryResult(
            summary=str(payload.get("summary", "")).strip()
            or self._summarize_locally(fallback_extracted).summary,
            recommended_actions=actions[:5],
            overall_severity=overall,
            provider_used=provider_used,
            issues=issues,
        )

    def _summarize_with_openai(self, extracted: ExtractedReport) -> SummaryResult:
        prompt = self._build_prompt(extracted)
        headers = {
            "Authorization": f"Bearer {self._settings.openai_api_key}",
            "Content-Type": "application/json",
        }
        body = {
            "model": self._settings.openai_model,
            "temperature": 0.1,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": "You return strictly valid JSON."},
                {"role": "user", "content": prompt},
            ],
        }
        with httpx.Client(timeout=self._settings.llm_timeout_seconds) as client:
            response = client.post(
                "https://api.openai.com/v1/chat/completions", headers=headers, json=body
            )
            response.raise_for_status()
            content = response.json()["choices"][0]["message"]["content"]
        return self._parse_llm_payload(_extract_json_object(content), "openai", extracted)

    def _summarize_with_gemini(self, extracted: ExtractedReport) -> SummaryResult:
        prompt = self._build_prompt(extracted)
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{self._settings.gemini_model}:generateContent"
        )
        body = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {
                "temperature": 0.1,
                "responseMimeType": "application/json",
            },
        }
        with httpx.Client(timeout=self._settings.llm_timeout_seconds) as client:
            response = client.post(url, params={"key": self._settings.gemini_api_key}, json=body)
            response.raise_for_status()
            content = response.json()["candidates"][0]["content"]["parts"][0]["text"]
        return self._parse_llm_payload(_extract_json_object(content), "gemini", extracted)

    def _summarize_locally(self, extracted: ExtractedReport) -> SummaryResult:
        """Deterministic domain-aware fallback so the system works cleanly without API keys."""
        summarized_issues: list[SummarizedIssue] = []
        mode_counts: dict[str, int] = {}
        total_downtime = 0.0

        for draft in extracted.issues:
            combined_text = " ".join(
                filter(
                    None, [draft.issue_title, draft.description, draft.root_cause, draft.component]
                )
            )
            mode = classify_failure_mode(combined_text)
            mode_counts[mode] = mode_counts.get(mode, 0) + 1
            total_downtime += draft.downtime_hours

            summarized_issues.append(
                SummarizedIssue(
                    equipment_id=draft.equipment_id,
                    equipment_name=draft.equipment_name,
                    component=draft.component,
                    issue_title=draft.issue_title,
                    description=draft.description,
                    root_cause=draft.root_cause,
                    action_taken=draft.action_taken,
                    failure_mode=mode,
                    severity=draft.severity,
                    downtime_hours=draft.downtime_hours,
                )
            )

        equipment_ids = sorted({issue.equipment_id for issue in summarized_issues})
        overall_sev = _highest_severity([issue.severity for issue in summarized_issues])
        top_modes = sorted(mode_counts.items(), key=lambda pair: pair[1], reverse=True)
        mode_summary = ", ".join(mode.replace("_", " ") for mode, _ in top_modes[:2])

        facility_phrase = f" at {extracted.facility}" if extracted.facility else ""
        summary = (
            f"Report covers {len(summarized_issues)} maintenance issue(s) across "
            f"{len(equipment_ids)} asset(s){facility_phrase} ({', '.join(equipment_ids[:4])}). "
            f"Primary failure mode(s): {mode_summary or 'general wear'}. "
            f"Total recorded downtime is {total_downtime:.1f} hour(s) with highest severity "
            f"rated {overall_sev.upper()}."
        )

        actions: list[str] = []
        for mode, count in top_modes[:3]:
            if mode == "bearing_wear":
                actions.append(
                    "Schedule vibration spectrum analysis and lubrication audit "
                    f"({count} finding(s))."
                )
            elif mode == "seal_leak":
                actions.append(
                    "Inspect mechanical seal alignment, flush lines, "
                    "and upgrade elastomer material."
                )
            elif mode == "overheating":
                actions.append(
                    "Verify cooling airflow, clean heat exchangers, and calibrate thermal cutouts."
                )
            elif mode == "electrical_fault":
                actions.append(
                    "Run thermography scan on switchgear/VFD terminals "
                    "and verify protection relays."
                )
            elif mode == "pressure_drop":
                actions.append(
                    "Replace clogged intake filters and inspect valves/"
                    "suction lines for cavitation."
                )
            elif mode == "belt_alignment":
                actions.append(
                    "Perform laser shaft/pulley alignment and verify belt tension specifications."
                )
            else:
                actions.append(
                    f"Review preventive maintenance interval for {mode.replace('_', ' ')} issues."
                )

        if overall_sev in {"high", "critical"}:
            actions.append(
                "Escalate high/critical assets to reliability review before next production run."
            )

        return SummaryResult(
            summary=summary,
            recommended_actions=actions[:5],
            overall_severity=overall_sev,
            provider_used="local_fallback",
            issues=summarized_issues,
        )
