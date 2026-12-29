from backend.ml.corpus import dataset
from research.run import run


def test_models(tmp_path):
    sets = [set(x) for x, y in dataset().values()]
    assert sum(map(len, sets)) == len(set.union(*sets))
    result = run(tmp_path, semantic=False)
    assert len(result["models"]) >= 3
    assert len(result["drift"]) == 35
    assert 0 < result["mrr"] <= 1
    assert (tmp_path / "models.csv").exists()
    assert all(sum(map(sum, m)) == 22 for m in result["matrices"].values())
