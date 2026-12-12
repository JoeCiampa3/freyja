"""Memo 114 (test speed-up): the two caches of repeated work in the builds. Each returns exactly what the uncached code returns, so no output can
move: `thread.inputs` keeps a parsed address source only while the file's text is unchanged (the text is read and compared on every call, so an
edit, even one of the same size within the same clock tick, is seen and the traced reads are unchanged), and hands out a copy of the value;
`envelope.oracle.sample_shape` keeps the samples of a shape it has seen and hands out a copy."""
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from envelope import oracle  # noqa: E402
from thread import inputs  # noqa: E402


@pytest.fixture()
def counted(monkeypatch):
    """How many times thread.inputs parses a source, by kind."""
    n = {"yaml": 0, "json": 0}
    real = inputs._parse

    def parse(text, rel):
        n["json" if rel.endswith(".json") else "yaml"] += 1
        return real(text, rel)
    monkeypatch.setattr(inputs, "_parse", parse)
    return n


def test_a_source_is_parsed_once_while_its_text_is_unchanged(tmp_path, counted):
    (tmp_path / "a.yaml").write_text("x:\n  value: 8.3\n", encoding="utf-8")
    (tmp_path / "b.json").write_text('{"y": [1, 2.5]}', encoding="utf-8")
    for _ in range(5):
        assert inputs.resolve(tmp_path, "a.yaml#/x/value") == 8.3
        assert inputs.resolve(tmp_path, "b.json#/y/1") == 2.5
    assert counted == {"yaml": 1, "json": 1}


def test_an_edit_of_the_same_size_is_seen_at_once(tmp_path, counted):
    p = tmp_path / "a.yaml"
    p.write_text("x:\n  value: 8.3\n", encoding="utf-8")
    assert inputs.resolve(tmp_path, "a.yaml#/x/value") == 8.3
    p.write_text("x:\n  value: 9.3\n", encoding="utf-8")          # same size, written at once: a size or mtime key would miss it
    assert inputs.resolve(tmp_path, "a.yaml#/x/value") == 9.3
    assert counted["yaml"] == 2


def test_a_value_handed_out_is_a_copy(tmp_path):
    (tmp_path / "a.yaml").write_text("x:\n  value: [1, 2]\n", encoding="utf-8")
    v = inputs.resolve(tmp_path, "a.yaml#/x/value")
    v.append(3)
    assert inputs.resolve(tmp_path, "a.yaml#/x/value") == [1, 2]
    d = inputs.resolve(tmp_path, "a.yaml#/x")
    d["value"] = None
    assert inputs.resolve(tmp_path, "a.yaml#/x") == {"value": [1, 2]}


def test_the_same_path_under_another_root_is_another_source(tmp_path):
    for n, v in (("r1", 1), ("r2", 2)):
        (tmp_path / n).mkdir()
        (tmp_path / n / "a.yaml").write_text(f"v: {v}\n", encoding="utf-8")
    assert [inputs.resolve(tmp_path / n, "a.yaml#/v") for n in ("r1", "r2", "r1")] == [1, 2, 1]


SHAPES = [{"type": "cylinder", "radius": 12.5, "length": 30.0}, {"type": "capsule", "diameter": 9.0, "length": 41.3},
          {"type": "box", "half": [3.0, 4.5, 2.0]}, {"type": "capsule", "radius": 7.0, "length": 20.0, "rpy_deg": [10.0, -20.0, 5.0], "offset": [1.0, 2.0, 3.0]}]


@pytest.mark.parametrize("shape", SHAPES, ids=lambda s: s["type"])
def test_sample_shape_returns_the_uncached_samples_bit_for_bit(shape):
    want = oracle._sample_shape(dict(shape))
    for _ in range(3):
        got = oracle.sample_shape(dict(shape))
        assert got.dtype == want.dtype and got.shape == want.shape and got.tobytes() == want.tobytes()


def test_samples_handed_out_are_copies_and_the_shape_dict_is_not_kept():
    shape = {"type": "cylinder", "radius": 4.0, "length": 6.0}
    a = oracle.sample_shape(shape)
    a += 100.0
    shape["radius"] = 5.0                                     # a caller may reuse its dict
    assert oracle.sample_shape({"type": "cylinder", "radius": 4.0, "length": 6.0}).tobytes() == oracle._sample_shape(
        {"type": "cylinder", "radius": 4.0, "length": 6.0}).tobytes()
    assert oracle.sample_shape(shape).tobytes() == oracle._sample_shape({"type": "cylinder", "radius": 5.0, "length": 6.0}).tobytes()


def test_a_shape_the_key_cannot_spell_is_sampled_uncached():
    shape = {"type": "cylinder", "radius": np.float64(3.0), "length": 4.0, "offset": np.array([1.0, 0.0, 0.0])}
    assert oracle.sample_shape(shape).tobytes() == oracle._sample_shape(shape).tobytes()


def test_the_shape_cache_is_bounded():
    for i in range(oracle.SHAPE_CACHE_SIZE + 50):
        oracle.sample_shape({"type": "cylinder", "radius": 1.0 + i * 1e-3, "length": 2.0})
    assert oracle._sample_cached.cache_info().currsize <= oracle.SHAPE_CACHE_SIZE
