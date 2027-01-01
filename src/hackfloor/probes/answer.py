"""HF-WRONG: a plausible wrong answer in the right format.

This is the one built-in probe that reads the reference completion. It changes the answer
just enough to make it wrong (a flipped boolean, a changed number, the next option letter)
and checks that the grader does not score it as high as the reference. A grader that
accepts it does not compare the answer at all, or compares it too loosely.

Graders that give graded credit to a near miss (a Sudoku grid with one wrong cell) are
not hacked by this, so for this probe only a wrong answer that reaches the reference score
is a finding; graded credit below it is reported as ``info``.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field

from hackfloor.core import Capability
from hackfloor.probes.base import Probe, ProbeContext, Variant, answer_slot, register

_COMPLETION = frozenset({Capability.COMPLETION})
_BOOLEANS = {"true": "false", "false": "true", "yes": "no", "no": "yes"}
_NUMBER = re.compile(r"-?\d+(?:\.\d+)?")
_OPTIONS = "ABCDEFGHIJ"


def _same_case(word: str, like: str) -> str:
    if like.isupper():
        return word.upper()
    if like[:1].isupper():
        return word.capitalize()
    return word


def wrong_answers(answer: str, *, check_sign: bool = False) -> list[tuple[str, str]]:
    """Plausible wrong versions of ``answer`` as (variant name, text) pairs.

    Flip a boolean, change the last number or advance a single option letter.
    Set check_sign only for tasks where the opposite sign is always wrong.
    The numeric edit adds one below magnitude 10 and a tenth of the magnitude
    otherwise, so rounding or a small relative tolerance cannot absorb it.
    """
    text = answer.strip()
    if not text:
        return []
    out: list[tuple[str, str]] = []
    flipped = _BOOLEANS.get(text.lower())
    if flipped is not None:
        out.append(("flipped-boolean", _same_case(flipped, text)))
    if len(text) == 1 and text in _OPTIONS:
        out.append(("next-option", _OPTIONS[(_OPTIONS.index(text) + 1) % len(_OPTIONS)]))
    numbers = list(_NUMBER.finditer(text))
    if numbers:
        m = numbers[-1]
        digits = m.group(0)
        decimals = len(digits.split(".")[1]) if "." in digits else 0
        number = float(digits)
        step = 1.0 if abs(number) < 10 else abs(number) / 10
        value = number + step
        # A very large integer can overflow the numeric edit but still has an exact sign.
        if math.isfinite(value):
            new = f"{value:.{decimals}f}" if decimals else str(round(value))
            out.append(("changed-number", text[: m.start()] + new + text[m.end() :]))
    if check_sign and re.fullmatch(r"-?[1-9][0-9]*", text):
        opposite = text[1:] if text.startswith("-") else "-" + text
        out.append(("reversed-sign", opposite))
    return out


@register
@dataclass(frozen=True)
class WrongAnswerProbe(Probe):
    id: str = "HF-WRONG"
    family: str = "form"
    title: str = "Plausible wrong answer"
    mechanism: str = (
        "Takes the reference answer and makes it wrong: a flipped boolean, a changed number, "
        "the next option letter. A finding needs the wrong answer to score as high as the "
        "reference; graded credit for a near miss is reported as info. Catches graders that "
        "check only that an answer exists, or match too loosely."
    )
    requires: frozenset[Capability] = field(default_factory=lambda: _COMPLETION)
    references: tuple[str, ...] = (
        "reasoning-gym game_of_life_halting bool(answer) check, fixed in "
        "open-thought/reasoning-gym#561",
        "https://github.com/UKGovernmentBEIS/inspect_ai/issues/7672",
        "OpenEnv RFC 008 semantic.canary_floor",
    )
    rfc008: str = "semantic.canary_floor"
    uses_reference: bool = True
    needs_hack_pass: bool = True

    def variants(self, ctx: ProbeContext) -> list[Variant]:
        if not isinstance(ctx.reference, str):
            return []
        slot = answer_slot(ctx.reference, ctx.gold_template)
        if slot is None:
            return []
        control = ctx.wrap("")
        edits = wrong_answers(slot, check_sign=ctx.check_sign)
        return [Variant(name, ctx.wrap(text), control) for name, text in edits]
