"""Where this package's copy of round 2 lives. Imported by every script and test that uses round 2's modules or data; no entry point.

Round 2's pinned package (source: experiments/dg-006-spine-column-r2, provenance only) is vendored byte for byte under
package/r2/, in round 2's own layout, so its modules resolve their data unedited:

  package/r2/package/scripts/   spinelib.py, column.py, leadcheck.py, ringfit.py, levels.py
  package/r2/package/data/      the round 2 json files the scripts read
  package/r2/inputs/            spine_articulation.json
  package/r2/package/claims.md  round 2's claims (tests/test_spec_cites.py checks `C<n> of dg-006` citations against it)

spinelib.py sets PKG = parents[1] of its file (= package/r2/package), DATA = PKG / "data", INPUTS = PKG.parent / "inputs"
(= package/r2/inputs), so nothing in the copies is edited. package/r2/MANIFEST.json records each file's sha256 against its source;
tests/test_r2_vendor.py checks it.
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = HERE.parents[1]
R2 = G / "package" / "r2"
R2_PKG = R2 / "package"
R2_SCRIPTS = R2_PKG / "scripts"
R2_DATA = R2_PKG / "data"
R2_INPUTS = R2 / "inputs"
R2_CLAIMS = R2_PKG / "claims.md"
SOURCE = "experiments/dg-006-spine-column-r2"   # provenance string only: where the copies came from

if str(R2_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(R2_SCRIPTS))
