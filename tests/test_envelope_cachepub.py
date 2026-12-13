"""
`fy envelope cache key | push | pull` (tools/envelope/cachepub.py): the envelope cache moves between machines as a GitHub release keyed by
the committed ledgers' bytes (memo 116; before, their inputs hashes), because a cache rebuilt on another platform is not the bytes the outputs record (cloud-portability
work, 2026-12-06). Offline: a fake stands in for GitHub, and the cache is ten tiny segments in a throwaway root.

Run from the repo root:
    python -m pytest tests/test_envelope_cachepub.py
"""
import hashlib
import io
import json
import sys
import tarfile
from pathlib import Path

import numpy as np
import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "tools"))

from envelope import cachepub as cp  # noqa: E402
from envelope import field  # noqa: E402


def _seg(meta):
    return field.Segment(o=np.zeros(3), h=1.0, sd=np.full((2, 2, 2), -1.5, dtype=np.float32), region=np.ones((2, 2, 2), dtype=bool),
                         length=10.0, z_top=5.0, zweight=np.ones((2, 2)), odd_columns=0, meta=meta)


def make_root(tmp_path, name="r", inputs="aaaaaaaaaaaa", meta_extra=None):
    root = tmp_path / name
    (root / "data" / "envelope" / "cache").mkdir(parents=True)
    for n in cp.SEGMENTS:
        # bytes, not write_text: on Windows write_text writes CRLF, and the key test below makes its own CRLF copy (memo 116b finding 1)
        (root / "data" / "envelope" / f"{n}.yaml").write_bytes(f"segment: {n}\ninputs_sha256_12: {inputs}\n".encode("utf-8"))
        _seg({"inputs_sha256_12": inputs, "segment": n, **(meta_extra or {})}).save(root / "data" / "envelope" / "cache" / f"{n}.npz")
    return root


class FakeGh:
    """Releases in memory, assets as bytes."""

    def __init__(self):
        self.releases, self.calls = {}, []

    def release(self, tag):
        self.calls.append(("release", tag))
        return self.releases.get(tag)

    def create(self, tag, body):
        self.calls.append(("create", tag))
        self.releases[tag] = {"tag_name": tag, "body": body, "assets": []}
        return self.releases[tag]

    def upload(self, release, path):
        self.calls.append(("upload", release["tag_name"]))
        release["assets"].append({"name": cp.ASSET, "data": Path(path).read_bytes(), "state": "uploaded", "id": len(self.calls)})

    def delete_asset(self, release, asset):
        self.calls.append(("delete_asset", release["tag_name"]))
        release["assets"].remove(asset)

    def download(self, asset, dest):
        Path(dest).write_bytes(asset["data"])


def cache_of(root):
    return root / "data" / "envelope" / "cache"


def test_the_key_is_the_committed_ledgers_bytes_and_moves_with_any_of_them(tmp_path):
    root = make_root(tmp_path)
    k = cp.key_of(cp.ledger_digests(root))
    sha = {n: hashlib.sha256(f"segment: {n}\ninputs_sha256_12: aaaaaaaaaaaa\n".encode()).hexdigest() for n in cp.SEGMENTS}
    expected = hashlib.sha256("".join(f"{n}\0{sha[n]}\n" for n in sorted(cp.SEGMENTS)).encode()).hexdigest()[:12]
    assert k == expected and cp.tag_of(k) == "envelope-cache-" + k
    (root / "data" / "envelope" / "thorax.yaml").write_text("inputs_sha256_12: bbbbbbbbbbbb\n", encoding="utf-8")
    assert cp.key_of(cp.ledger_digests(root)) != k


def test_the_key_moves_when_the_build_code_changes_a_ledger_value_under_the_same_inputs_hash(tmp_path):
    """Memo 106b finding 1, done in memo 116: memo 106 changed build code (the 38 mm upper-arm top), not inputs, so every inputs hash and
    the old key stayed, and push refused the new cache as 'a different cache for the same ledgers'. The ledger's values moved, so the key
    is now the ledgers' bytes. A line-ending change alone does not move it."""
    root = make_root(tmp_path)
    led = root / "data" / "envelope" / "upper_arm_R.yaml"
    k = cp.key_of(cp.ledger_digests(root))
    led.write_bytes(led.read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n"))  # a CRLF copy whatever the fixture wrote
    assert cp.key_of(cp.ledger_digests(root)) == k
    led.write_bytes(b"segment: upper_arm_R\ninputs_sha256_12: aaaaaaaaaaaa\nlength_mm: 293.81\n")
    assert cp.ledger_hashes(root)["upper_arm_R"] == "aaaaaaaaaaaa" and cp.key_of(cp.ledger_digests(root)) != k
    gh = FakeGh()
    old = make_root(tmp_path, "old")  # the ledgers before the code change
    assert cp.push(old, cache_of(old), gh, say=lambda m: None) == 0
    assert cp.push(root, cache_of(root), gh, say=lambda m: None) == 0  # a new tag, not 'a different cache for the same ledgers'
    assert sorted(gh.releases) == sorted([cp.tag_of(k), cp.tag_of(cp.key_of(cp.ledger_digests(root)))])


def test_push_then_pull_on_another_machine_restores_the_exact_bytes(tmp_path):
    a, b = make_root(tmp_path, "a"), make_root(tmp_path, "b")
    for p in cache_of(b).glob("*.npz"):
        p.unlink()
    gh = FakeGh()
    assert cp.push(a, cache_of(a), gh, say=lambda m: None) == 0
    tag = cp.tag_of(cp.key_of(cp.ledger_digests(a)))
    assert [c[0] for c in gh.calls] == ["release", "create", "upload"] and tag in gh.releases
    assert cp.pull(b, cache_of(b), gh, say=lambda m: None) == 0
    for n in cp.SEGMENTS:
        assert (cache_of(b) / f"{n}.npz").read_bytes() == (cache_of(a) / f"{n}.npz").read_bytes()
    assert not list(cache_of(b).glob("*.part"))


def test_the_asset_is_deterministic_and_starts_with_its_manifest(tmp_path):
    root = make_root(tmp_path)
    m, files = cp.read_cache(cache_of(root), cp.ledger_hashes(root), cp.key_of(cp.ledger_digests(root)))
    cp.pack(m, files, tmp_path / "1.tar")
    cp.pack(m, files, tmp_path / "2.tar")
    assert (tmp_path / "1.tar").read_bytes() == (tmp_path / "2.tar").read_bytes()
    with tarfile.open(tmp_path / "1.tar") as t:
        names = t.getnames()
        assert names[0] == cp.MANIFEST and names[1:] == sorted(f"{n}.npz" for n in cp.SEGMENTS)
        assert all(x.mtime == 0 and x.uid == 0 for x in t.getmembers())


def test_push_refuses_a_cache_that_is_not_the_committed_ledgers(tmp_path):
    root = make_root(tmp_path)
    (root / "data" / "envelope" / "pelvis.yaml").write_text("inputs_sha256_12: cccccccccccc\n", encoding="utf-8")
    gh = FakeGh()
    with pytest.raises(cp.CacheError, match="pelvis.npz was built from inputs aaaaaaaaaaaa, the committed ledger from cccccccccccc"):
        cp.push(root, cache_of(root), gh)
    assert gh.calls == []


def test_push_refuses_an_incomplete_cache(tmp_path):
    root = make_root(tmp_path)
    (cache_of(root) / "hand_R.npz").unlink()
    with pytest.raises(cp.CacheError, match="hand_R.npz is missing"):
        cp.push(root, cache_of(root), FakeGh())


@pytest.mark.parametrize("path", ["/home/someone/body.obj", "C:\\Users\\someone\\x", "\\\\server\\share", "~/x"])
def test_push_refuses_metadata_that_names_an_absolute_path(tmp_path, path):
    root = make_root(tmp_path, meta_extra={"note": {"source": [path]}})
    with pytest.raises(cp.CacheError, match="absolute path"):
        cp.push(root, cache_of(root), FakeGh())


def test_a_second_push_of_the_same_cache_does_nothing_and_a_different_one_is_refused(tmp_path):
    root = make_root(tmp_path)
    gh = FakeGh()
    cp.push(root, cache_of(root), gh, say=lambda m: None)
    said = []
    assert cp.push(root, cache_of(root), gh, say=said.append) == 0 and "nothing to do" in said[0]
    assert [c[0] for c in gh.calls].count("upload") == 1
    _seg({"inputs_sha256_12": "aaaaaaaaaaaa", "segment": "thorax", "other": 1}).save(cache_of(root) / "thorax.npz")  # another build, same ledgers
    with pytest.raises(cp.CacheError, match="different cache for the same ledgers"):
        cp.push(root, cache_of(root), gh)


def test_push_replaces_a_partial_asset_its_own_failed_upload_left(tmp_path):
    """Memo 116b finding 2: an upload that timed out left the release an asset of the cache's name in GitHub's `starter` state (declared,
    never finished). push then downloaded it to compare and stopped; Joe deleted it by hand. push now deletes an asset of its name that is
    not `uploaded` and uploads again; an `uploaded` one is still compared, never deleted."""
    root = make_root(tmp_path)
    gh = FakeGh()
    tag = cp.tag_of(cp.key_of(cp.ledger_digests(root)))
    gh.create(tag, "body")
    gh.releases[tag]["assets"].append({"name": cp.ASSET, "data": b"", "state": "starter", "id": 99})
    said = []
    assert cp.push(root, cache_of(root), gh, say=said.append) == 0
    assert [c[0] for c in gh.calls][-2:] == ["delete_asset", "upload"]
    assert [a["state"] for a in gh.releases[tag]["assets"]] == ["uploaded"] and "partial" in " ".join(said)
    b = make_root(tmp_path, "b")
    for p in cache_of(b).glob("*.npz"):
        p.unlink()
    assert cp.pull(b, cache_of(b), gh, say=lambda m: None) == 0


def test_pull_refuses_a_tampered_asset_and_writes_nothing(tmp_path):
    a, b = make_root(tmp_path, "a"), make_root(tmp_path, "b")
    gh = FakeGh()
    cp.push(a, cache_of(a), gh, say=lambda m: None)
    asset = next(iter(gh.releases.values()))["assets"][0]
    raw = bytearray(asset["data"])
    with tarfile.open(fileobj=io.BytesIO(asset["data"])) as t:
        m = t.getmember("thorax.npz")
    raw[m.offset_data + m.size // 2] ^= 0xFF  # one byte inside thorax.npz
    asset["data"] = bytes(raw)
    for p in cache_of(b).glob("*.npz"):
        p.unlink()
    with pytest.raises(cp.CacheError, match="not the bytes its manifest names"):
        cp.pull(b, cache_of(b), gh)
    assert not list(cache_of(b).iterdir())


def test_pull_refuses_an_asset_of_another_key(tmp_path):
    a = make_root(tmp_path, "a")
    gh = FakeGh()
    cp.push(a, cache_of(a), gh, say=lambda m: None)
    b = make_root(tmp_path, "b", inputs="dddddddddddd")
    gh.releases[cp.tag_of(cp.key_of(cp.ledger_digests(b)))] = next(iter(gh.releases.values()))  # a's asset filed under b's tag
    with pytest.raises(cp.CacheError, match="the asset is cache"):
        cp.pull(b, cache_of(b), gh)


def test_pull_without_a_published_cache_says_who_must_push(tmp_path):
    root = make_root(tmp_path)
    with pytest.raises(cp.CacheError, match="no published cache envelope-cache-.* run. `fy envelope cache push`|runs `fy envelope cache push`"):
        cp.pull(root, cache_of(root), FakeGh())


def test_pull_of_a_cache_already_in_place_writes_nothing(tmp_path):
    root = make_root(tmp_path)
    gh = FakeGh()
    cp.push(root, cache_of(root), gh, say=lambda m: None)
    before = {p.name: p.stat().st_mtime_ns for p in cache_of(root).iterdir()}
    said = []
    assert cp.pull(root, cache_of(root), gh, say=said.append) == 0 and "nothing written" in said[-1]
    assert {p.name: p.stat().st_mtime_ns for p in cache_of(root).iterdir()} == before


def test_the_committed_ledgers_name_every_segment_the_cache_holds():
    """SEGMENTS is the cache fy envelope build writes: one committed ledger each, with its inputs hash."""
    hashes = cp.ledger_hashes(REPO)
    assert set(hashes) == set(cp.SEGMENTS) and all(len(h) == 12 for h in hashes.values())
