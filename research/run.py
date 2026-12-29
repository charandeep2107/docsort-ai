import importlib.metadata as meta
import json
import platform
import random
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import psutil
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    precision_recall_fscore_support,
)

from backend.ml.classify import dataset, probabilities, similarities, train, vectors
from backend.ml.drift import Stream, strategies


def simulate(seed, budget):
    rows = []
    for case in ["Stable", "Sudden", "Gradual", "Exceptions", "Contradictory rules"]:
        rng = random.Random(seed)
        change = 60 if case in ("Sudden", "Gradual") else None
        truth = [
            "B"
            if (
                case == "Sudden"
                and t >= 60
                or case == "Gradual"
                and rng.random() < min(1, max(0, (t - 40) / 40))
                or case == "Exceptions"
                and rng.random() < 0.1
            )
            else "A"
            for t in range(120)
        ]
        sample = set(random.Random(seed).sample(range(120), budget))
        for kind in strategies:
            stream = Stream(kind)
            alarms = []
            errors = []
            reviews = wrong = 0
            for t, y in enumerate(truth):
                conflict = case == "Contradictory rules" and t % 6 == 0
                err = stream.current != y
                errors.append(err)
                reviews += int(t in sample or conflict)
                wrong += int(err and not conflict and t not in sample)
                if t in sample and stream.update(y, t, budget - len(alarms)):
                    alarms.append(t)
            delay = (
                next((t - change for t in alarms if t >= change), None)
                if change
                else None
            )
            recovery = (
                next(
                    (
                        t - change
                        for t in range(change, 116)
                        if not any(errors[t : t + 5])
                    ),
                    None,
                )
                if change
                else None
            )
            rows.append(
                dict(
                    scenario=case,
                    strategy=kind,
                    accuracy=1 - sum(errors) / 120,
                    wrongAuto=wrong / max(1, 120 - reviews),
                    intervention=reviews / 120,
                    falseChanges=len(alarms) - int(delay is not None),
                    delay=delay,
                    recovery=recovery,
                )
            )
    return rows


def run(out, seed=42, budget=60, misleading=False, semantic=True):
    start = time.perf_counter()
    data = dataset()
    x, y = data["test"]
    if misleading:
        x = ["resume.pdf " + a for a in x]
    models = train(data, semantic)
    rows = []
    risk = []
    matrices = {}
    for name, m in models.items():
        tick = time.perf_counter()
        p = probabilities(m["model"].predict_proba(m["transform"](x)), m["temperature"])
        latency = (time.perf_counter() - tick) * 1000 / len(y)
        pred = m["classes"][p.argmax(1)]
        prec, rec, f1, _ = precision_recall_fscore_support(
            y, pred, average="macro", zero_division=0
        )
        matrices[name] = confusion_matrix(y, pred, labels=m["classes"]).tolist()
        rows.append(
            dict(
                model=name,
                validation=m["validation"],
                accuracy=accuracy_score(y, pred),
                precision=prec,
                recall=rec,
                f1=f1,
                ms=latency,
                high=m["high"],
                medium=m["medium"],
                temperature=m["temperature"],
            )
        )
        for t in np.linspace(0, 1, 21):
            mask = p.max(1) >= t
            if mask.any():
                risk.append(
                    dict(
                        model=name,
                        coverage=float(mask.mean()),
                        risk=float((pred[mask] != np.array(y)[mask]).mean()),
                        threshold=t,
                    )
                )
    emb = vectors(x) if semantic else None
    ranks = []
    for q in sorted(set(y)):
        order = np.argsort(-similarities(q, x, emb))
        ranks.append(1 / next(i for i, j in enumerate(order, 1) if y[j] == q))
    result = dict(
        models=rows,
        risk=risk,
        matrices=matrices,
        labels=sorted(set(y)),
        drift=simulate(seed, budget),
        seed=seed,
        budget=budget,
        misleading=misleading,
        retrieval="MiniLM" if emb is not None else "Character TF-IDF",
        mrr=float(np.mean(ranks)),
        seconds=time.perf_counter() - start,
        rssMB=psutil.Process().memory_info().rss / 1e6,
        host=platform.platform(),
        python=sys.version,
        packages={d.name: d.version for d in meta.distributions() if d.name},
    )
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    for k in ("models", "risk", "drift"):
        pd.DataFrame(result[k]).to_csv(out / (k + ".csv"), index=False)
    for k, matrix in matrices.items():
        pd.DataFrame(matrix, index=result["labels"], columns=result["labels"]).to_csv(
            out / (k + ".csv")
        )
    (out / "results.json").write_text(json.dumps(result, indent=2))
    return result


if __name__ == "__main__":
    run("research/results")
