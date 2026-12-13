"""analysis/shoulder_packaging.py, gate G6: a fresh build is byte-identical to the committed data/shoulder/packaging.json. Moved out of
tests/test_shoulder_packaging.py (memo 114) so that the rest of that file runs beside this build instead of after it; it needs data/envelope/cache/
(gitignored) and skips without it, saying so."""
import importlib.util
import sys
from pathlib import Path

import pytest
import testkit  # test economy brief 1, T12: rebuild_or_attest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "analysis"))
SPEC = importlib.util.spec_from_file_location("shoulder_packaging", ROOT / "analysis" / "shoulder_packaging.py")
sp = importlib.util.module_from_spec(SPEC)
sys.modules["shoulder_packaging"] = sp
SPEC.loader.exec_module(sp)

OUT = ROOT / sp.OUT
CACHE = ROOT / "data" / "envelope" / "cache"
HAS_CACHE = (CACHE / "thorax.npz").exists() and (CACHE / "upper_arm_R.npz").exists()


@pytest.mark.skipif(not HAS_CACHE, reason="data/envelope/cache/ is absent (gitignored): G6 rebuilds data/shoulder/packaging.json from the thorax and upper-arm caches")
def test_g6_a_fresh_build_is_byte_identical_to_the_committed_build():
    """The committed file is itself a build, so this compares two builds byte for byte (one build here: 992 s alone on one worker and 1527 s inside
    the parallel suite, on 6 logical CPUs, memo 87; the two consecutive in-process builds of the commit were also compared, memo 75). Since memo 114
    the build's chest placements and arm fits run in worker processes (tools/parallel), with the same bytes."""
    testkit.rebuild_or_attest(OUT, lambda: sp.render(sp.build(ROOT)))  # test economy brief 1, T12: attested, or built and compared
