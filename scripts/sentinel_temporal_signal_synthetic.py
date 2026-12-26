"""T1E: synthetic-only causal temporal evidence; no imagery or provider access."""
from dataclasses import dataclass
from math import isfinite, sin, tau
from random import Random
from statistics import median, mean

BASELINE = 8
MIN_BASELINE = 5
THRESHOLD = .045
WINDOW = 6
MIN_CONTROL = 3
METHODS = ("raw", "control", "stack")
SCENARIOS = ("clean", "common", "correlated", "missing", "differential",
             "contaminated", "transient", "declared_unsafe")
AMPLITUDES = (0., .025, .05, .10)


@dataclass(frozen=True)
class Epoch:
    day: int
    target: float | None
    controls: tuple[float | None, ...]
    controls_approved: bool = True


@dataclass(frozen=True)
class Decision:
    day: int
    state: str
    score: float | None = None
    support_days: tuple[int, ...] = ()


def finite(v):
    return v is not None and isfinite(v)


def measure(epoch, method):
    if not finite(epoch.target):
        return None
    if method == "raw":
        return epoch.target
    controls = tuple(v for v in epoch.controls if finite(v))
    if not epoch.controls_approved or len(controls) < MIN_CONTROL:
        return None
    return epoch.target - median(controls)


def replay(epochs, method):
    """Fixed initial baseline; each decision only uses present/past samples.

    Day is an integer synthetic observation slot, not acquisition timestamp.
    Positive score = decline. Non-detection is NOT proof of unchanged forest.
    """
    if method not in METHODS:
        raise ValueError("unknown method")
    baseline = []
    history = []
    result = []
    previous = -1
    for epoch in epochs:
        if not isinstance(epoch.day, int) or epoch.day <= previous:
            raise ValueError("days must be strictly increasing nonnegative integers")
        previous = epoch.day
        value = measure(epoch, method)
        if epoch.day < BASELINE:
            if value is not None:
                baseline.append(value)
            result.append(Decision(epoch.day, "baseline"))
            continue
        if method != "raw" and not epoch.controls_approved:
            history.clear()
        if value is None or len(baseline) < MIN_BASELINE:
            # Do not let a declared unsafe/missing epoch trigger a stale alert.
            result.append(Decision(epoch.day, "abstain"))
            continue
        drop = mean(baseline) - value
        history.append((epoch.day, drop))
        if method == "stack":
            history = [(day, v) for day, v in history if epoch.day - day < WINDOW]
            recent = history[-3:]
            if len(recent) < 3:
                result.append(Decision(epoch.day, "abstain"))
                continue
            score = mean(v for _, v in recent)
            support = tuple(day for day, v in recent if v >= THRESHOLD / 2)
            signal = score >= THRESHOLD and len(support) >= 2
        else:
            score = drop
            signal = score >= THRESHOLD
            support = (epoch.day,) if signal else ()
        result.append(Decision(epoch.day, "candidate" if signal else "below_gate",
                               score, support if signal else ()))
    return tuple(result)


def first_candidate(decisions):
    """Observational evidence dates, never a certified physical event interval."""
    for i, d in enumerate(decisions):
        if d.state == "candidate":
            first = min(d.support_days)
            prior = [p.day for p in decisions[:i]
                     if p.state == "below_gate" and p.day < first]
            return d.day, first, max(prior, default=None)
    return None


def fixture(seed, scenario, amplitude, repeat):
    if scenario not in SCENARIOS or amplitude not in AMPLITUDES:
        raise ValueError("unknown fixture")
    # Same latent draw stream across scenario/amplitude pairings.
    rng = Random(seed * 10000 + repeat)
    onset = 14 + 2 * (repeat % 3)
    ar = [0.] * 6
    observations = []
    for day in range(32):
        common = .055 * sin(tau * day / 24) + rng.gauss(0, .018)
        noise = [rng.gauss(0, .018) for _ in ar]
        masks = [rng.random() for _ in ar]
        ar = [.85 * old + .527 * new for old, new in zip(ar, noise)]
        e = ar if scenario == "correlated" else noise
        shared = common if scenario != "clean" else 0.
        drop = amplitude if day >= onset else 0.
        mismatch = .055 * sin(tau * day / 24) if scenario == "differential" else 0.
        # Temporary non-harvest decline, deliberately a negative confounder.
        pulse = .095 if scenario == "transient" and 10 <= day <= 11 else 0.
        target = .65 + shared + e[0] + mismatch - drop - pulse
        controls = tuple(.62 + .015 * i + shared + e[i + 1]
                         - (.075 if scenario in ("contaminated", "declared_unsafe")
                            and day >= onset and i < 3 else 0.)
                         for i in range(5))
        approved = not (scenario == "declared_unsafe" and day >= onset)
        if scenario == "missing":
            target = None if masks[0] < .40 or onset <= day < onset + 4 else target
            controls = tuple(None if masks[i + 1] < .35 else v
                             for i, v in enumerate(controls))
        observations.append(Epoch(day, target, controls, approved))
    return onset, tuple(observations)


def sweep(seed, repeats=40):
    """Summarize first candidates, including early false alarms and abstentions."""
    rows = []
    for scenario in SCENARIOS:
        for amp in AMPLITUDES:
            for repeat in range(repeats):
                onset, epochs = fixture(seed, scenario, amp, repeat)
                for method in METHODS:
                    decisions = replay(epochs, method)
                    hit = first_candidate(decisions)
                    false = hit is not None and (amp == 0 or hit[0] < onset)
                    recovered = amp > 0 and hit is not None and not false
                    rows.append(dict(scenario=scenario, amplitude=amp, method=method,
                                     false_alarm=false, recovered=recovered,
                                     delay=hit[0] - onset if recovered else None,
                                     abstain=sum(d.state == "abstain" for d in decisions),
                                     eligible=sum(d.state in ("candidate", "below_gate")
                                                  for d in decisions)))
    return rows


def metrics(rows):
    null = [r for r in rows if r["amplitude"] == 0]
    pos = [r for r in rows if r["amplitude"] > 0]
    hits = [r for r in pos if r["recovered"]]
    return dict(n=len(rows), null_false=sum(r["false_alarm"] for r in null),
                null_n=len(null), early_false=sum(r["false_alarm"] for r in pos),
                pos_n=len(pos), recovered=len(hits),
                delay=round(mean(r["delay"] for r in hits), 3) if hits else None,
                abstain=sum(r["abstain"] for r in rows),
                decision_slots=sum(r["abstain"] + r["eligible"] for r in rows))


if __name__ == "__main__":
    for seed in (1701, 1702):
        rows = sweep(seed)
        print("seed", seed)
        for method in METHODS:
            selected = [r for r in rows if r["method"] == method]
            print(method, metrics(selected))
            for scenario in SCENARIOS:
                print(" ", scenario, metrics([r for r in selected if r["scenario"] == scenario]))
            for amp in AMPLITUDES[1:]:
                print(" ", amp, metrics([r for r in selected if r["amplitude"] == amp]))
