"""Fetch and verify the MakeHuman target files that analysis/makehuman_attribution.py reads.

    python analysis/makehuman_fetch.py            # download what is missing or changed into data/makehuman/cache/targets, then verify
    python analysis/makehuman_fetch.py --verify   # verify only, no network
    python analysis/makehuman_fetch.py --pin DIR --used FILE.json   # (re)write the manifest from a fetched folder
    python analysis/makehuman_fetch.py --pin-committed KEY REPO_PATH COMMITTED_AS LICENSE   # pin a file committed in this repo

The manifest is data/makehuman/mhm_sources.json: the upstream commit, every target's sha256 and size, the license of the targets folder and the pins of
the files committed in this repo (base.obj; the rig weights default_weights.mhw, body mesh brief 1, T1). A fetch also restores a committed file
that fails its pin. Downloads come from the pinned commit, never from a branch, and a file whose hash differs from the manifest is
refused and never written. The cache is gitignored: the targets are tens of MB.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import urllib.request
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
MANIFEST = REPO / "data/makehuman/mhm_sources.json"
CACHE = REPO / "data/makehuman/cache/targets"


class FetchError(RuntimeError):
    pass


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def verify(manifest: dict, dest) -> dict:
    """{'missing': [...], 'changed': [...]} for the manifest's files under `dest` (no network)."""
    dest = Path(dest)
    out = {"missing": [], "changed": []}
    for rel, rec in manifest["files"].items():
        p = dest / rel
        if not p.exists():
            out["missing"].append(rel)
        elif sha256(p.read_bytes()) != rec["sha256"]:
            out["changed"].append(rel)
    return out


def _open(url: str) -> bytes:
    with urllib.request.urlopen(url, timeout=60) as r:
        return r.read()


def fetch(manifest: dict, dest, opener=_open, retries: int = 3) -> int:
    """Download every file that fails verification; return how many were downloaded. A wrong hash or a network failure raises FetchError."""
    dest = Path(dest)
    bad = verify(manifest, dest)
    todo = bad["missing"] + bad["changed"]
    for rel in todo:
        url = f"{manifest['base_url']}/{manifest['commit']}/{manifest['targets_path']}/{rel}"
        data, err = None, None
        for _ in range(retries):
            try:
                data = opener(url)
                break
            except Exception as e:                      # network errors are Joe's to hear about, not to guess around
                err = e
        if data is None:
            raise FetchError(f"network failure fetching {url}: {err}")
        if sha256(data) != manifest["files"][rel]["sha256"]:
            raise FetchError(f"{rel}: downloaded hash {sha256(data)[:12]} does not match the manifest {manifest['files'][rel]['sha256'][:12]}")
        p = dest / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
    return len(todo)


def committed_entries(manifest: dict) -> list:
    """The manifest's keys that pin a file committed in this repo (`repo_path` upstream, `committed_as` here): base.obj, the rig weights (body mesh brief 1)."""
    return sorted(k for k, v in manifest.items() if isinstance(v, dict) and "committed_as" in v and "repo_path" in v)


def _download(manifest: dict, repo_path: str, opener, retries: int = 3) -> bytes:
    url = f"{manifest['base_url']}/{manifest['commit']}/{repo_path}"
    err = None
    for _ in range(retries):
        try:
            return opener(url)
        except Exception as e:                          # network errors are Joe's to hear about, not to guess around
            err = e
    raise FetchError(f"network failure fetching {url}: {err}")


def fetch_committed(manifest: dict, root, opener=_open) -> int:
    """Download every committed file (under `root`, the repo) whose bytes fail their pin; return how many were downloaded. A wrong hash raises
    FetchError and writes nothing."""
    root, n = Path(root), 0
    for key in committed_entries(manifest):
        rec = manifest[key]
        p = root / rec["committed_as"]
        if p.exists() and sha256(p.read_bytes()) == rec["sha256"]:
            continue
        data = _download(manifest, rec["repo_path"], opener)
        if sha256(data) != rec["sha256"]:
            raise FetchError(f"{key}: downloaded hash {sha256(data)[:12]} does not match the manifest {rec['sha256'][:12]}")
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
        n += 1
    return n


def pin_committed(old: dict, key: str, repo_path: str, committed_as: str, license_text: str, root, opener=_open) -> dict:
    """Pin a new committed file: download it twice from the pinned commit, refuse two downloads that differ, write it under `root` and return the
    manifest with `key` added (the input manifest is not changed)."""
    a = _download(old, repo_path, opener)
    b = _download(old, repo_path, opener)
    if sha256(a) != sha256(b):
        raise FetchError(f"{repo_path}: two downloads differ ({sha256(a)[:12]} and {sha256(b)[:12]})")
    p = Path(root) / committed_as
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(a)
    new = dict(old)
    new[key] = {"repo_path": repo_path, "committed_as": committed_as, "license": license_text, "sha256": sha256(a), "bytes": len(a)}
    return new


def pin(folder, used, old: dict) -> dict:
    """The manifest for the files in `used` (relative to the targets folder `folder`), keeping the commit and license fields of `old`."""
    folder = Path(folder)
    man = {k: v for k, v in old.items() if k != "files"}
    man["files"] = {}
    for rel in sorted(used):
        b = (folder / rel).read_bytes()
        man["files"][rel] = {"sha256": sha256(b), "bytes": len(b)}
    return man


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--manifest", default=str(MANIFEST)), ap.add_argument("--dest", default=str(CACHE))
    ap.add_argument("--verify", action="store_true")
    ap.add_argument("--pin", metavar="DIR"), ap.add_argument("--used", metavar="JSON")
    ap.add_argument("--pin-committed", nargs=4, metavar=("KEY", "REPO_PATH", "COMMITTED_AS", "LICENSE"),
                    help="pin a file to commit in this repo: download it twice from the pinned commit, write it and record its hash")
    a = ap.parse_args(argv)
    man = json.loads(Path(a.manifest).read_text(encoding="utf-8"))
    if a.pin:
        used = json.loads(Path(a.used).read_text())
        new = pin(a.pin, used, man)
        Path(a.manifest).write_text(json.dumps(new, indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
        print(f"pinned {len(new['files'])} files")
        return 0
    if a.pin_committed:
        key, repo_path, committed_as, license_text = a.pin_committed
        try:
            new = pin_committed(man, key, repo_path, committed_as, license_text, REPO)
        except FetchError as e:
            print(f"STOP: {e}", file=sys.stderr)
            return 2
        Path(a.manifest).write_text(json.dumps(new, indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
        print(f"pinned {key}: {committed_as} sha256 {new[key]['sha256'][:12]}, {new[key]['bytes']} bytes")
        return 0
    if not a.verify:
        try:
            n = fetch(man, a.dest)
            n += fetch_committed(man, REPO)
        except FetchError as e:
            print(f"STOP: {e}", file=sys.stderr)
            return 2
        print(f"downloaded {n} file(s)")
    bad = verify(man, a.dest)
    bad_committed = [k for k in committed_entries(man)
                     if not (REPO / man[k]["committed_as"]).exists() or sha256((REPO / man[k]["committed_as"]).read_bytes()) != man[k]["sha256"]]
    print(f"{len(man['files'])} files: {len(bad['missing'])} missing, {len(bad['changed'])} changed; committed files failing their pin: {bad_committed or 'none'}")
    return 1 if bad["missing"] or bad["changed"] or bad_committed else 0


if __name__ == "__main__":
    sys.exit(main())
