"""Worker functions for tests/test_parallel.py: importable by name, as a spawned worker needs them."""
import math

STATE = {}


def init(k):
    STATE["k"] = k


def serial(item, k):
    i, x = item
    return i, math.sin(x) * k + math.sqrt(i + x)


def work(item):
    return serial(item, STATE["k"])


def fail_at_5(i):
    if i == 5:
        raise ValueError(f"item {i}")
    return i
