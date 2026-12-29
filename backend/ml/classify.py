import os
import re
from functools import lru_cache
from pathlib import Path

import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score, log_loss
from sklearn.naive_bayes import MultinomialNB
from sklearn.preprocessing import LabelEncoder

from backend.ml.corpus import dataset


@lru_cache
def encoder():
    path = Path(os.getenv("DOCSORT_RESOURCES", "resources")) / "minilm"
    if path.is_dir():
        try:
            from sentence_transformers import SentenceTransformer

            return SentenceTransformer(str(path), local_files_only=True, device="cpu")
        except Exception:
            pass


def vectors(texts):
    if encoder() is not None:
        return encoder().encode(
            texts, normalize_embeddings=True, show_progress_bar=False
        )


def probabilities(x, t):
    p = np.clip(x, 1e-8, 1) ** (1 / t)
    return p / p.sum(axis=1, keepdims=True)


def train(data, semantic=True, full=True):
    x, y = data["train"]
    v, l = data["validation"]
    enc = LabelEncoder().fit(y)
    truth = enc.transform(l)
    vec = TfidfVectorizer(sublinear_tf=True)
    a = vec.fit_transform(x)
    models = {
        "Logistic regression": LogisticRegression(C=5),
        "Naive Bayes": MultinomialNB(alpha=0.25),
        "Random forest": RandomForestClassifier(
            n_estimators=80, random_state=42, n_jobs=1
        ),
    }
    if full:
        try:
            from xgboost import XGBClassifier

            models["XGBoost"] = XGBClassifier(
                n_estimators=30,
                max_depth=3,
                n_jobs=1,
                random_state=42,
                min_child_weight=0.1,
            )
        except Exception:
            pass
    if semantic and encoder() is not None:
        models["MiniLM"] = LogisticRegression(C=8)
    result = {}
    for name, m in models.items():
        transform = vectors if name == "MiniLM" else vec.transform
        m.fit(vectors(x) if name == "MiniLM" else a, enc.transform(y))
        raw = m.predict_proba(transform(v))
        temp = min(
            [0.35, 0.6, 1, 1.5, 2, 3],
            key=lambda t: log_loss(
                truth, probabilities(raw, t), labels=np.arange(len(enc.classes_))
            ),
        )
        p = probabilities(raw, temp)
        correct = p.argmax(1) == truth

        def cutoff(goal):
            for t in sorted(set(p.max(1))):
                subset = correct[p.max(1) >= t]
                if len(subset) >= 5 and subset.mean() >= goal:
                    return float(t)
            return 1.01

        result[name] = dict(
            model=m,
            transform=transform,
            classes=enc.classes_,
            temperature=temp,
            high=cutoff(0.95),
            medium=cutoff(0.75),
            validation=float(f1_score(truth, p.argmax(1), average="macro")),
        )
    return result


@lru_cache(maxsize=3)
def choose(mode):
    ms = train(dataset(), mode != "Lightweight", mode != "Lightweight")
    key = mode if mode in ms else max(ms, key=lambda k: ms[k]["validation"])
    return key, ms[key]


def classify(p, data, mode):
    key, m = choose(mode)
    text = (
        re.sub("_", " ", p.name)
        + " "
        + data["title"]
        + " "
        + data["text"][:3000]
        + " "
        + " ".join(data["keywords"])
    )
    raw = m["model"].predict_proba(m["transform"]([text]))
    scores = probabilities(raw, m["temperature"])[0]
    order = np.argsort(-scores)
    score = float(scores.max())
    alts = m["classes"][order[:3]].tolist()
    level = (
        "High" if score >= m["high"] else "Medium" if score >= m["medium"] else "Low"
    )
    if data["issue"]:
        level = "Low"
    return dict(
        predicted=alts[0] if score > 1 / len(scores) + 0.001 else "Uncategorized",
        score=score,
        options=alts,
        level=level,
        model=key + " / v1",
    )


def similarities(query, texts, emb):
    if emb is not None:
        q = vectors([query])
        try:
            import faiss

            index = faiss.IndexFlatIP(emb.shape[1])
            index.add(emb)
            values, ids = index.search(q, len(texts))
            scores = np.zeros(len(texts))
            scores[ids[0]] = values[0]
            return scores
        except Exception:
            return emb @ q[0]
    x = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4)).fit_transform(
        [query] + texts
    )
    return (x[1:] @ x[0].T).toarray().ravel()
