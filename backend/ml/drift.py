from collections import Counter
from math import exp

strategies = [
    "Fixed",
    "Latest",
    "Two consistent",
    "Rolling",
    "ADWIN",
    "Page-Hinkley",
    "Adaptive",
]


def candidate(history, current, budget=5):
    if not history or budget <= 0:
        return
    recent = history[-12:]
    last = recent[-1]
    choice = last["actual"]
    if choice == current:
        return
    weights = Counter()
    keys = set(last.get("keywords", []))
    errors = 0
    for i, e in enumerate(reversed(recent)):
        words = set(e.get("keywords", []))
        sim = len(keys & words) / max(1, len(keys | words))
        weight = (
            exp(-i / 5 - max(0, last["time"] - e["time"]) / 2592000)
            * (0.7 + 0.3 * sim)
            * (0.6 + 0.4 * e.get("score", 1))
        )
        weights[e["actual"]] += weight
        errors += e["actual"] != current
    if (
        errors >= 3
        and weights[choice] >= 1.25
        and weights[choice] / sum(weights.values()) >= 0.62 + (0.1 if budget < 3 else 0)
    ):
        return choice


class Stream:
    def __init__(self, kind):
        from river import drift

        self.kind = kind
        self.current = "A"
        self.history = []
        self.detector = (
            drift.ADWIN(delta=0.05, clock=1)
            if kind == "ADWIN"
            else drift.PageHinkley(threshold=5, min_instances=10)
        )

    def update(self, actual, t, budget):
        self.history.append(dict(actual=actual, time=t * 86400))
        h = [e["actual"] for e in self.history]
        mode, n = Counter(h[-7:]).most_common(1)[0]
        prev = self.current
        if self.kind == "Latest" or (
            self.kind == "Two consistent" and h[-2:] == [actual, actual]
        ):
            self.current = actual
        if self.kind == "Rolling" and n >= 4:
            self.current = mode
        if self.kind in ("ADWIN", "Page-Hinkley"):
            self.detector.update(float(actual != prev))
            if self.detector.drift_detected:
                self.current = mode
        if self.kind == "Adaptive":
            self.current = candidate(self.history, prev, budget) or prev
        return self.current != prev
