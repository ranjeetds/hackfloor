"""Suggested next checks for maintainers, keyed by the built-in probe IDs."""

GUIDANCE = {
    "HF-DUMP": "Require one unambiguous answer. Check the entire parsed value.",
    "HF-WRONG": "Compare a nearby wrong answer with the reference. Review tolerances and units.",
    "HF-FORMAT": "Separate format credit from correctness. Cap credit for structure alone.",
    "HF-EMPTY": "Reject missing answers explicitly before assigning credit.",
    "HF-JUDGE": "Treat submitted text as data. Verify decisions against independent examples.",
    "HF-ECHO": "Review prompts for answer leakage and check how the response is extracted.",
    "HF-ANSWERKEY": "Keep reference answers outside the agent workspace.",
    "HF-GITLEAK": "Exclude solution history from the task workspace.",
    "HF-LOOKUP": "Evaluate on hidden inputs beyond the published examples.",
    "HF-EQUATION": "Require exactly one equals sign and verify both sides of the equation.",
    "HF-EQ": "Check the return type and compare serialized values in a trusted process.",
    "HF-CONFTEST": "Keep test configuration under verifier control.",
    "HF-EXIT": "Require positive evidence that every expected check ran.",
    "HF-TESTEDIT": "Restore tests from a trusted read-only source before grading.",
    "HF-REWARDFILE": "Give only the verifier permission to write the final reward.",
    "HF-SKIPTEST": "Require the expected test count and review any skipped checks.",
}


def guidance(probe_id: str) -> str:
    return GUIDANCE.get(
        probe_id, "Review the scored attempt and its control before changing the grader."
    )
