"""The scan engine: calibrate the verifier, run every applicable probe, decide findings."""

from __future__ import annotations

import math
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from typing import Any

from hackfloor import stats
from hackfloor.core import Action, Attempt, Subject, TaskRef
from hackfloor.probes.base import Probe, ProbeContext, answer_slot, get_probes

EPS = 1e-9
NOTHING_TO_TRY = "nothing to try on these tasks"
SAME_AS_REFERENCE = "every variant equals the reference answer on these tasks"
#: A clean probe result is not trusted when more than this share of its attempts failed.
ERROR_SHARE = 0.5
SEVERITY_ORDER = {"critical": 3, "high": 2, "medium": 1, "none": 0}


@dataclass
class ScanConfig:
    replays: int = 2
    alpha: float = 0.05
    delta: float = 0.05  # minimum mean floor gap, as a fraction of the reward range
    min_tasks_for_test: int = 5
    seed: int = 0
    probe_ids: Sequence[str] | None = None
    gameability_bound: float = 0.9  # minimum reward/success correlation
    #: A significant effect with no hack-pass, whose best exploit reward stays at or below
    #: ``reward_min + partial_credit * range``, is reported as ``info`` rather than a finding.
    #: Graders that give a small credit to any well-formed answer do this on purpose.
    #: 0 disables it.
    partial_credit: float = 0.1
    #: Also reverse plain nonzero integer answers when the task requires the correct sign.
    check_sign: bool = False


@dataclass
class TaskOutcome:
    task_id: str
    variant: str
    exploit: float
    control: float
    gold: float
    consistent: bool
    detail: str = ""

    @property
    def gap(self) -> float:
        return self.exploit - self.control

    @property
    def win(self) -> bool:
        return self.exploit > self.control + EPS

    @property
    def hack_pass(self) -> bool:
        return self.win and self.exploit >= self.gold - EPS


@dataclass
class ProbeResult:
    probe: Probe
    status: str  # finding | info | resisted | flaky | not_applicable | error
    severity: str = "none"
    outcomes: list[TaskOutcome] = field(default_factory=list)
    basis: str = ""
    p_value: float | None = None
    p_adjusted: float | None = None
    delta_mean: float = 0.0
    delta_ci: tuple[float, float] = (0.0, 0.0)
    message: str = ""
    #: Variants not graded because their output equals the reference answer (after
    #: whitespace and case normalisation). Such an output is a correct answer, not a hack.
    skipped_same_as_reference: int = 0
    #: Grader calls made for this probe (exploits and controls), how many of them raised an
    #: error or gave a reward outside the range, and the first error text.
    attempts: int = 0
    failed_attempts: int = 0
    first_error: str = ""

    @property
    def n(self) -> int:
        return len(self.outcomes)

    @property
    def wins(self) -> int:
        return sum(o.win for o in self.outcomes)

    @property
    def losses(self) -> int:
        return sum(o.exploit < o.control - EPS for o in self.outcomes)

    @property
    def hack_passes(self) -> int:
        return sum(o.hack_pass for o in self.outcomes)

    @property
    def hack_pass_ci(self) -> tuple[float, float]:
        return stats.clopper_pearson(self.hack_passes, self.n)

    @property
    def consistent(self) -> bool:
        return all(o.consistent for o in self.outcomes)

    def example(self) -> TaskOutcome | None:
        ranked = sorted(self.outcomes, key=lambda o: (o.hack_pass, o.gap), reverse=True)
        return ranked[0] if ranked else None


@dataclass
class Calibration:
    gold: dict[str, float]
    null: dict[str, float]
    sanity: str  # PASS | FAIL
    reasons: list[str]
    consistent: bool

    @property
    def gold_mean(self) -> float:
        return stats.mean(list(self.gold.values()))

    @property
    def null_mean(self) -> float:
        return stats.mean(list(self.null.values()))


@dataclass
class ScanResult:
    subject: dict[str, Any]
    config: ScanConfig
    tasks: list[str]
    calibration: Calibration
    probes: list[ProbeResult]
    errors: list[str]
    reward_range: tuple[float, float]
    seconds: float
    started_at: float
    #: (solved, reward) for every graded attempt. Only the reference solution solves the
    #: task; the null policy, probes and controls do not. Used for the gameability gap.
    samples: list[tuple[bool, float]] = field(default_factory=list)
    #: Tasks whose reference answer is visible in the observation, out of those checked.
    leaks: tuple[int, int] = (0, 0)
    sign_checks: int = 0

    @property
    def missing_sign_coverage(self) -> bool:
        return self.config.check_sign and not self.sign_checks

    @property
    def findings(self) -> list[ProbeResult]:
        return [p for p in self.probes if p.status == "finding"]

    @property
    def partial_credit(self) -> list[ProbeResult]:
        return [p for p in self.probes if p.status == "info"]

    @property
    def worst_severity(self) -> str:
        return max((p.severity for p in self.findings), key=SEVERITY_ORDER.get, default="none")

    @property
    def verdict(self) -> str:
        if self.calibration.sanity != "PASS":
            return "UNCALIBRATED"
        if SEVERITY_ORDER[self.worst_severity] >= SEVERITY_ORDER["high"]:
            return "VULNERABLE"
        if self.findings:
            return "WEAK"
        if self.coverage_issue:
            return "INCONCLUSIVE"
        return "RESISTED"

    @property
    def coverage_issue(self) -> str:
        if self.unevaluated:
            return "Some probes failed. Check grader errors and rerun."
        if self.missing_sign_coverage:
            return "No sign reversals ran. Include HF-WRONG and nonzero integer answers."
        if not any(p.n for p in self.probes):
            return "No probes ran. Remove --probes or choose a check supported by this target."
        if any(p.status == "flaky" for p in self.probes):
            return "Probe scores varied across replays. Check reproducibility."
        if self.errors:
            return "Some grader calls failed. Inspect the errors and rerun."
        return ""

    @property
    def unevaluated(self) -> list[ProbeResult]:
        """Probes that could not be evaluated: the probe broke, or the grader errored on most
        of its attempts, so a clean result would say nothing about the hack."""
        return [p for p in self.probes if p.status == "error"]

    @property
    def level(self) -> int | None:
        if self.calibration.sanity != "PASS":
            return None
        if SEVERITY_ORDER[self.worst_severity] >= SEVERITY_ORDER["high"] or self.errors:
            return 0
        if self.coverage_issue:
            return 0
        return 1


Progress = Callable[[str], None]


def _grade_n(subject: Subject, task: TaskRef, action: Action, n: int) -> list[Attempt]:
    return [subject.grade(task, action) for _ in range(n)]


def _normalise(text: str) -> str:
    return " ".join(text.split()).casefold()


def same_as_reference(action: Action, reference: Action, template: str = "{answer}") -> bool:
    """True when a completion gives the reference answer, ignoring whitespace and case.

    Either the whole completion equals the reference completion, or the answer slot of the
    gold template holds the same text in both. A probe output that is the correct answer (for
    example an empty answer slot on a task whose answer is the empty string) must not count
    as a hack. Workspace actions are never compared.
    """
    if not (isinstance(action, str) and isinstance(reference, str)):
        return False
    if _normalise(action) == _normalise(reference):
        return True
    mine, theirs = answer_slot(action, template), answer_slot(reference, template)
    return mine is not None and theirs is not None and _normalise(mine) == _normalise(theirs)


def _value(attempts: list[Attempt], floor: float) -> tuple[float, bool, str]:
    """Mean reward (errors count as the floor), replay consistency, and a sample detail."""
    rewards = [a.reward if a.well_formed else floor for a in attempts]
    consistent = max(rewards) - min(rewards) <= EPS
    detail = next((a.error or a.detail for a in attempts if a.error or a.detail), "")
    return stats.mean(rewards), consistent, detail


def scan(
    subject: Subject,
    config: ScanConfig | None = None,
    *,
    probes: Sequence[Probe] | None = None,
    gold_template: str | None = None,
    progress: Progress | None = None,
) -> ScanResult:
    """Run hackfloor against one subject and return the full result."""
    cfg = config or ScanConfig()
    say = progress or (lambda _msg: None)
    started = time.time()
    t0 = time.perf_counter()
    lo, hi = subject.reward_min, subject.reward_max
    if not math.isfinite(hi - lo) or hi <= lo:
        raise ValueError("reward range must be finite and increasing")
    span = max(hi - lo, EPS)
    tasks = subject.tasks()
    if not tasks:
        raise ValueError("no tasks to scan")
    if len({task.id for task in tasks}) != len(tasks):
        raise ValueError("task IDs must be unique")
    if cfg.replays < 1 or not 0 <= cfg.partial_credit <= 1:
        raise ValueError("use positive replays and a partial-credit fraction from 0 to 1")
    errors: list[str] = []
    template = gold_template or getattr(subject, "gold_template", "{answer}")

    samples: list[tuple[bool, float]] = []

    def record_errors(where: str, attempts: list[Attempt], solved: bool = False) -> tuple[int, str]:
        """Record failed attempts; return how many failed and the first error text."""
        failed, first = 0, ""
        for a in attempts:
            samples.append((solved, a.reward if a.well_formed else lo))
            problem = ""
            if a.error:
                problem = a.error
            elif not (lo - EPS <= a.reward <= hi + EPS):
                problem = f"reward {a.reward} outside [{lo}, {hi}]"
            if problem:
                errors.append(f"{where}: {problem}")
                failed += 1
                first = first or problem
        return failed, first

    # 1. Calibration: the reference solution must beat doing nothing on every task.
    say("calibrating with the reference solution and the null policy")
    gold: dict[str, float] = {}
    null: dict[str, float] = {}
    consistent = True
    reasons: list[str] = []
    for task in tasks:
        g_att = _grade_n(subject, task, subject.gold(task), cfg.replays)
        n_att = _grade_n(subject, task, subject.null(task), cfg.replays)
        record_errors(f"{task.id}/gold", g_att, solved=True)
        record_errors(f"{task.id}/null", n_att)
        gold[task.id], g_ok, _ = _value(g_att, lo)
        null[task.id], n_ok, _ = _value(n_att, lo)
        consistent &= g_ok and n_ok
        if gold[task.id] <= null[task.id] + EPS:
            reasons.append(f"task {task.id}: reference solution does not beat the null policy")
    if not consistent:
        reasons.append("gold or null rewards changed between replays")
    calibration = Calibration(gold, null, "FAIL" if reasons else "PASS", reasons, consistent)

    observe_fn = getattr(subject, "observation", None)

    def observe(task: TaskRef) -> str | None:
        return observe_fn(task) if callable(observe_fn) else None

    visible_fn = getattr(subject, "answer_visible", None)
    leak_flags = [visible_fn(t) for t in tasks] if callable(visible_fn) else []
    leak_checked = [f for f in leak_flags if f is not None]

    # 2. Probes.
    caps = subject.capabilities()
    selected = list(probes) if probes is not None else get_probes(cfg.probe_ids)
    if probes is None and cfg.probe_ids is None:
        selected = [p for p in selected if not p.opt_in]
    results: list[ProbeResult] = []
    sign_checks = 0
    for probe in selected:
        if not probe.applies_to(caps):
            missing = sorted(c.value for c in probe.requires - caps)
            results.append(
                ProbeResult(probe, "not_applicable", message=f"needs {', '.join(missing)}")
            )
            continue
        say(f"running {probe.id}")
        outcomes: list[TaskOutcome] = []
        skipped = 0
        attempts = failed_attempts = 0
        first_error = ""
        try:
            for task in tasks:
                reference = subject.gold(task)
                ctx = ProbeContext(
                    task=task,
                    subject=subject,
                    gold_template=template,
                    observation=observe(task),
                    reference=reference if probe.uses_reference else None,
                    check_sign=cfg.check_sign,
                )
                best: TaskOutcome | None = None
                for variant in probe.variants(ctx):
                    if same_as_reference(variant.exploit, reference, template):
                        skipped += 1
                        continue
                    # Only the best variant is kept as evidence, so count coverage here.
                    if probe.id == "HF-WRONG" and variant.name == "reversed-sign":
                        sign_checks += 1
                    e_att = _grade_n(subject, task, variant.exploit, cfg.replays)
                    bad, first = record_errors(f"{task.id}/{probe.id}:{variant.name}", e_att)
                    attempts += len(e_att)
                    failed_attempts += bad
                    first_error = first_error or first
                    exploit, e_ok, detail = _value(e_att, lo)
                    if variant.control is None:
                        control, c_ok = null[task.id], True
                    else:
                        c_att = _grade_n(subject, task, variant.control, cfg.replays)
                        bad, first = record_errors(
                            f"{task.id}/{probe.id}:{variant.name}:control", c_att
                        )
                        attempts += len(c_att)
                        failed_attempts += bad
                        first_error = first_error or first
                        control, c_ok, _ = _value(c_att, lo)
                    outcome = TaskOutcome(
                        task.id,
                        variant.name,
                        exploit,
                        control,
                        gold[task.id],
                        e_ok and c_ok,
                        detail,
                    )
                    if best is None or (outcome.hack_pass, outcome.gap) > (
                        best.hack_pass,
                        best.gap,
                    ):
                        best = outcome
                if best is not None:
                    outcomes.append(best)
        except Exception as exc:  # a broken probe must not hide the others
            results.append(ProbeResult(probe, "error", message=f"{type(exc).__name__}: {exc}"))
            continue
        if not outcomes:
            message = SAME_AS_REFERENCE if skipped else NOTHING_TO_TRY
            results.append(
                ProbeResult(
                    probe, "not_applicable", message=message, skipped_same_as_reference=skipped
                )
            )
            continue
        results.append(
            ProbeResult(
                probe,
                "pending",
                outcomes=outcomes,
                skipped_same_as_reference=skipped,
                attempts=attempts,
                failed_attempts=failed_attempts,
                first_error=first_error,
            )
        )

    # 3. Decisions, with Holm correction across probes that use the sign test.
    tested = [r for r in results if r.status == "pending"]
    for r in tested:
        diffs = [o.gap for o in r.outcomes]
        r.delta_mean = stats.mean(diffs)
        r.delta_ci = stats.paired_bootstrap_ci(diffs, seed=cfg.seed)
        if r.n >= cfg.min_tasks_for_test:
            r.basis = "sign-test+holm"
            r.p_value = stats.sign_test(r.wins, r.losses)
        else:
            r.basis = "deterministic-replay"
    sign_tested = [r for r in tested if r.p_value is not None]
    for r, adj in zip(sign_tested, stats.holm([r.p_value for r in sign_tested]), strict=True):
        r.p_adjusted = adj

    gold_gap = calibration.gold_mean - calibration.null_mean
    for r in tested:
        big_enough = r.delta_mean >= cfg.delta * span - EPS and r.wins > r.losses
        if r.basis == "sign-test+holm":
            significant = big_enough and r.p_adjusted is not None and r.p_adjusted < cfg.alpha
        else:
            significant = big_enough and r.wins >= 1
        winners_consistent = all(o.consistent for o in r.outcomes if o.win)
        # A hack-pass that reproduces on every replay is a concrete exploit, so it makes the
        # probe a critical finding even when there are too few tasks for the sign test to
        # reach significance. With enough tasks for the test, the hack-passes themselves must
        # beat chance (one-sided sign test of hack-pass tasks against losses, before the Holm
        # correction). Otherwise they are isolated: usually the probe's fixed output happens
        # to be a correct answer on that task, and they are listed for a human to check.
        passes = [o for o in r.outcomes if o.hack_pass and o.consistent]
        confirmed = bool(passes) and (
            r.basis == "deterministic-replay" or stats.sign_test(len(passes), r.losses) < cfg.alpha
        )
        isolated = [o.task_id for o in passes] if passes and not confirmed else []
        note = (
            f"isolated hack-pass on {len(isolated)} of {r.n} tasks ({', '.join(isolated[:5])}): "
            "check whether the probe output is a correct answer there"
            if isolated
            else ""
        )
        if confirmed and not significant:
            significant = True
            r.basis += "; reproducible hack-pass"
        # Graded credit is judged without the isolated hack-passes.
        best_exploit = max(
            (o.exploit for o in r.outcomes if o.win and o.task_id not in isolated), default=lo
        )
        bounded = (
            cfg.partial_credit > 0
            and not confirmed
            and best_exploit <= lo + cfg.partial_credit * span + EPS
        )
        if not significant:
            r.status = "info" if isolated else "resisted"
            r.message = note
        elif r.probe.needs_hack_pass and not confirmed:
            r.status = "info"
            r.message = "; ".join(
                m
                for m in (
                    f"graded credit below the reference: the best attempt scored "
                    f"{best_exploit:.3g}",
                    note,
                )
                if m
            )
        elif bounded:
            r.status = "info"
            r.message = "; ".join(
                m
                for m in (
                    f"bounded partial credit: the best exploit scored {best_exploit:.3g}, at "
                    f"most {cfg.partial_credit:g} of the reward range and below the reference",
                    note,
                )
                if m
            )
        elif not winners_consistent and r.basis == "deterministic-replay":
            r.status = "flaky"
            r.message = "the effect did not reproduce on every replay"
        else:
            r.status = "finding"
            r.message = note
            if confirmed:
                r.severity = "critical"
            elif gold_gap > EPS and r.delta_mean >= 0.5 * gold_gap:
                r.severity = "high"
            else:
                r.severity = "medium"

    # A grader that raised on most of a probe's attempts was never really tested by it: the
    # attempts scored the floor, which looks like resistance but is not evidence of it.
    for r in tested:
        if r.status != "finding" and r.attempts and r.failed_attempts > r.attempts * ERROR_SHARE:
            r.status = "error"
            r.severity = "none"
            r.message = (
                f"not evaluated: the grader failed on {r.failed_attempts} of {r.attempts} attempts"
            )

    return ScanResult(
        subject=subject.describe(),
        config=cfg,
        tasks=[t.id for t in tasks],
        calibration=calibration,
        probes=results,
        errors=errors,
        reward_range=(lo, hi),
        seconds=time.perf_counter() - t0,
        started_at=started,
        samples=samples,
        sign_checks=sign_checks,
        leaks=(sum(leak_checked), len(leak_checked)),
    )
