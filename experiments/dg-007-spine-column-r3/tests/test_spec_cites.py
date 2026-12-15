"""Every claim cited in the spec and the comparison exists.

Parses package/spine-design-spec.md and package/comparison.md, collects every `C<n>` cited, and checks it against the
`C<n>:` paragraphs of this round's package/claims.md. A citation written `C<n> of dg-006` is a round 2 claim and is
checked against round 2's claims.md instead, read from this package's vendored copy package/r2/package/claims.md
(source experiments/dg-006-spine-column-r2/package/claims.md, sha256 in package/r2/MANIFEST.json). Offline, no meshes, well under a second.
"""
from __future__ import annotations

import re
from pathlib import Path

import pytest

PKG = Path(__file__).resolve().parents[1] / "package"
R2_CLAIMS = PKG / "r2" / "package" / "claims.md"
DOCS = ("spine-design-spec.md", "comparison.md")

# a claim id: C followed by digits, not part of a longer token (CSXA020, DSC 15.0, 60D, C<n> in prose are fine)
CITE = re.compile(r"(?<![A-Za-z0-9_])C(\d+)(?![\d.A-Za-z])( of dg-006)?")
CLAIM_HEAD = re.compile(r"^C(\d+):", re.M)


def claim_ids(path: Path) -> set[int]:
    return {int(m.group(1)) for m in CLAIM_HEAD.finditer(path.read_text(encoding="utf-8"))}


def cites(path: Path) -> tuple[set[int], set[int]]:
    text = path.read_text(encoding="utf-8")
    text = text.replace("C<n>", "")  # the placeholder in the explanatory lines
    own, r2 = set(), set()
    for m in CITE.finditer(text):
        (r2 if m.group(2) else own).add(int(m.group(1)))
    return own, r2


@pytest.mark.parametrize("doc", DOCS)
def test_cited_claims_exist(doc):
    path = PKG / doc
    assert path.exists(), f"{doc} missing"
    ids = claim_ids(PKG / "claims.md")
    assert ids, "no claims parsed from claims.md"
    own, r2 = cites(path)
    assert own, f"{doc} cites no claim"
    missing = sorted(own - ids)
    assert not missing, f"{doc} cites claims not in claims.md: {missing}"
    assert max(own) <= max(ids), f"{doc} cites C{max(own)} above the highest claim C{max(ids)}"
    if r2:
        if not R2_CLAIMS.exists():
            pytest.skip("round 2 claims.md not present")
        r2_ids = claim_ids(R2_CLAIMS)
        r2_missing = sorted(r2 - r2_ids)
        assert not r2_missing, f"{doc} cites round 2 claims not in dg-006 claims.md: {r2_missing}"


def test_no_dash_punctuation():
    for doc in DOCS:
        text = (PKG / doc).read_text(encoding="utf-8")
        assert "—" not in text and "–" not in text, f"{doc} contains an em or en dash"
