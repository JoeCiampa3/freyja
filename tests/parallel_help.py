"""Worker functions for tests/test_parallel.py: importable by name, as a spawned worker needs them."""
import math
import os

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


def die_at_1(i):
    if i == 1:
        os._exit(1)  # as a worker the system kills: no result, no exception
    return i
