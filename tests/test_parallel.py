"""Memo 114 (test speed-up): tools/parallel, the ordered process map the long builds use for their independent units. The result is the list the
serial loop returns, in input order, whatever the worker count, so an output built with it is byte-identical to one built without it."""
import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))

import parallel  # noqa: E402
import parallel_help as ph  # noqa: E402


def test_workers_is_the_environment_override_or_the_cpus_capped_by_the_tasks(monkeypatch):
    monkeypatch.delenv(parallel.ENV, raising=False)
    assert parallel.workers(1) == 1
    cpus = max(1, min(os.cpu_count() or 1, parallel.MAX_WORKERS))
    assert parallel.workers(10 ** 6) == cpus
    assert parallel.workers(2) == min(2, cpus)
    monkeypatch.setenv(parallel.ENV, "3")
    assert parallel.workers(100) == 3 and parallel.workers(2) == 2
    monkeypatch.setenv(parallel.ENV, "40")
    assert parallel.workers(100) == 40                     # an explicit count is not capped
    monkeypatch.setenv(parallel.ENV, "1")
    assert parallel.workers(100) == 1
    for bad in ("0", "x", "-2", ""):
        monkeypatch.setenv(parallel.ENV, bad)
        assert parallel.workers(10 ** 6) == cpus


@pytest.mark.parametrize("n", ["1", "3"])
def test_the_map_returns_the_serial_results_in_input_order(monkeypatch, n):
    monkeypatch.setenv(parallel.ENV, n)
    items = [(i, 0.1 * i) for i in range(23)]
    got = parallel.ordered_map(ph.work, items, init=ph.init, initargs=(7.25,))
    assert got == [ph.serial(it, 7.25) for it in items]
    assert [x.hex() for _, x in got] == [ph.serial(it, 7.25)[1].hex() for it in items]


def test_the_serial_path_runs_the_initialiser_in_this_process(monkeypatch):
    monkeypatch.setenv(parallel.ENV, "1")
    assert parallel.ordered_map(ph.work, [(1, 2.0)], init=ph.init, initargs=(3.0,)) == [ph.serial((1, 2.0), 3.0)]
    assert ph.STATE["k"] == 3.0


def test_a_worker_exception_reaches_the_caller(monkeypatch):
    monkeypatch.setenv(parallel.ENV, "2")
    with pytest.raises(ValueError, match="item 5"):
        parallel.ordered_map(ph.fail_at_5, list(range(8)))


def test_an_empty_list_starts_nothing():
    assert parallel.ordered_map(ph.fail_at_5, []) == []
