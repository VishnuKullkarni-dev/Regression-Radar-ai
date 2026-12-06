"""Tests for optional AI fallback and the structured-data egress boundary."""

from __future__ import annotations

import sys
from types import ModuleType

from regression_radar.git_history import DataQuality
from regression_radar.llm_explain import generate_ai_explanation
from regression_radar.models import (
    AnalysisResult,
    RecommendedActions,
    RiskCategory,
    SignalResult,
)


def _result() -> AnalysisResult:
    return AnalysisResult(
        overall_score=72.0,
        risk_category=RiskCategory.HIGH,
        data_quality=DataQuality.HIGH,
        base_ref="main",
        head_ref="feature",
        total_files_changed=1,
        additions=2,
        deletions=1,
        signals={
            "test_gap": SignalResult(
                name="test_gap",
                score=72.0,
                explanation="The changed module has no matching tests.",
                data_quality=DataQuality.HIGH,
                is_available=True,
                evidence={"untrusted_source_excerpt": "SECRET_SOURCE_SNIPPET"},
            )
        },
        weights={"test_gap": 1.0},
        why_flagged=["The changed module has no matching tests."],
        recommended_actions=RecommendedActions(
            tests_to_run=["Add tests for payment.py"],
            suggested_reviewers=["Reviewer One"],
            summary="Review the changed module.",
        ),
    )


def _install_fake_genai(
    monkeypatch,
    *,
    response_text: str | None = "An improved summary.",
    error=None,
):
    prompts: list[str] = []
    configured_keys: list[str] = []

    class FakeModel:
        def generate_content(self, prompt: str):
            prompts.append(prompt)
            if error:
                raise error
            return type("Response", (), {"text": response_text})()

    fake_genai = ModuleType("google.generativeai")
    fake_genai.configure = lambda *, api_key: configured_keys.append(api_key)
    fake_genai.GenerativeModel = lambda _name: FakeModel()
    fake_google = ModuleType("google")
    fake_google.generativeai = fake_genai
    monkeypatch.setitem(sys.modules, "google", fake_google)
    monkeypatch.setitem(sys.modules, "google.generativeai", fake_genai)
    return prompts, configured_keys


def test_missing_key_returns_deterministic_recommendations(monkeypatch) -> None:
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    result = _result()

    assert generate_ai_explanation(result) is result.recommended_actions


def test_provider_receives_only_structured_findings_and_preserves_actions(monkeypatch) -> None:
    prompts, keys = _install_fake_genai(monkeypatch)
    result = _result()

    enhanced = generate_ai_explanation(result, api_key="test-key")

    assert keys == ["test-key"]
    assert len(prompts) == 1
    assert "72.0" in prompts[0]
    assert "The changed module has no matching tests." in prompts[0]
    assert "SECRET_SOURCE_SNIPPET" not in prompts[0]
    assert enhanced.summary == "An improved summary."
    assert enhanced.tests_to_run == result.recommended_actions.tests_to_run
    assert enhanced.suggested_reviewers == result.recommended_actions.suggested_reviewers
    assert result.overall_score == 72.0
    assert result.risk_category == RiskCategory.HIGH


def test_empty_provider_response_uses_deterministic_fallback(monkeypatch) -> None:
    _install_fake_genai(monkeypatch, response_text="  ")
    result = _result()

    assert generate_ai_explanation(result, api_key="test-key") is result.recommended_actions


def test_provider_error_uses_deterministic_fallback(monkeypatch) -> None:
    _install_fake_genai(monkeypatch, error=RuntimeError("provider unavailable"))
    result = _result()

    assert generate_ai_explanation(result, api_key="test-key") is result.recommended_actions
