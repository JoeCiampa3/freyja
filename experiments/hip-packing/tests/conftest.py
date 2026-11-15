"""Shared fixtures for the hip packing experiment. The tests need the built envelope cache (gitignored; found beside this worktree's main checkout,
or at HIPPACK_CACHE_DIR) and the MuJoCo model; they skip, saying why, when the cache is missing."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

EXP = Path(__file__).resolve().parents[1]
REPO = EXP.parents[1]
for p in (str(REPO), str(EXP)):
    if p not in sys.path:
        sys.path.insert(0, p)


@pytest.fixture(scope="session")
def ctx():
    from hippack import paths, scoring
    try:
        paths.cache_dir()
    except FileNotFoundError as e:
        pytest.skip(str(e))
    return scoring.Context.load()


@pytest.fixture(scope="session")
def ctx_spine(ctx):
    """The context with the three reserved spine modules switched back on: the reserved-space term's own tests (Joe, 2026-11-15, takes the reservation out of the search)."""
    from hippack import envelope, scoring
    return scoring.Context(kin=ctx.kin, env=ctx.env, spine=envelope.spine_parts())
