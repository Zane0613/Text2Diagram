"""Tests for agentic_system.styling_workflow.prompts.api."""

from agentic_system.styling_workflow.prompts import api


def test_api_reference_prompt_is_available() -> None:
    """Prompt constant should import cleanly and include key sections."""
    prompt = api.API_REFERENCE_PROMPT

    assert isinstance(prompt, str), "Prompt must be a string"
    assert prompt.strip(), "Prompt should not be empty"

    # Spot-check important anchors so refactors keep the schema intact.
    expected_snippets = [
        "TLDraw Core Data Schema",
        "type TLColorType",
        "GeoShape",
        "Anti-Patterns & Auto-Correction Table",
        "Coordinate System Context",
    ]

    missing = [snippet for snippet in expected_snippets if snippet not in prompt]
    assert not missing, f"Prompt missing expected sections: {missing}"
