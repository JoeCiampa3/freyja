"""
`fy envelope cache key | push | pull`: move the envelope cache (data/envelope/cache/*.npz, gitignored) between machines through a GitHub
release of this repo, so a machine that did not build the envelope gets the exact bytes that the committed ledgers, and the analysis/
outputs that record each cache file's sha256, were built from.

Why not rebuild: a cache built on another platform is not those bytes. The voxel fields are floats, and the inputs hash in every ledger
and cache (trial.inputs_hash) hashes full-precision ruler statistics. On Linux the same inputs gave 81b797069ae9, e1fc798f7bc0 and
1b30589ced38 against the committed 00fcb645ad2c, 01a6e055b4a5 and 770c1272e683 (legs, trunk, arms), with every ledger value equal. The
generators refuse a cache whose sha256 is not the one recorded, so whichever machine builds the envelope publishes its cache, and the
other pulls it (Joe, 2026-12-06: either direction).

- The key names a cache by the ledgers it belongs to: 12 hex of the sha256 of "<segment>\\0<sha256 of the ledger>\\n" for each segment
  in SEGMENTS, sorted, where the ledger is the committed data/envelope/<segment>.yaml, its bytes with CRLF read as LF. The release's tag
  is `envelope-cache-<key>`. The key was the ledgers' inputs_sha256_12 alone until memo 116; a change of build code (memo 106's 38 mm
  upper-arm top) moved the cache and the ledgers' values but no inputs hash, so the key stayed and push refused the new cache (memo 106b
  finding 1). The ledger holds its inputs hash, so the new key moves whenever the old one did, and also when the build writes another
  ledger. A build change that moves the cache and leaves every ledger byte-identical still keeps the key; the generators' check of each
  cache file's sha256 is what catches that one.
- The asset is one uncompressed tar (the .npz files are already compressed), written deterministically: sorted names, mtime 0, owner 0,
  mode 0644. Its first member, MANIFEST.json, gives the schema, the key and each file's sha256, size and inputs hash.
- push refuses a cache that is incomplete, whose inputs hash is not its committed ledger's, or whose metadata names an absolute path
  (the release is public when the repo is). It does nothing when the tag already holds the same manifest, and refuses when it holds
  another. An asset that a failed upload left part-way (GitHub state other than `uploaded`) is deleted and uploaded again (memo 116b).
  pull refuses an asset whose manifest key or any file's sha256 is not the expected one, and writes nothing until every file
  has been checked.

Reaching GitHub: push needs the GitHub CLI (`gh`, signed in). pull uses it too when it is on PATH, and otherwise downloads the public
asset over HTTPS with the standard library. Only `Gh` touches the network; the tests replace it.
"""
from __future__ import annotations

import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import tarfile
import tempfile
import urllib.request
from pathlib import Path

import numpy as np
import yaml

SCHEMA = "envelope-cache/1"
SEGMENTS = ("thigh_R", "shank_R", "foot_R", "pelvis", "abdomen", "thorax", "head_neck", "upper_arm_R", "forearm_R", "hand_R")
TAG_PREFIX = "envelope-cache-"
ASSET = "envelope-cache.tar"
MANIFEST = "MANIFEST.json"
DEFAULT_REPO = "JoeCiampa3/freyja"
_ABS = re.compile(r"^(?:[A-Za-z]:[\\/]|/|\\\\|~[\\/])")   # a POSIX, Windows drive, UNC or home-relative path


class CacheError(Exception):
    pass


# ---- the key and the manifest ----------------------------------------------------------------------------------------------------

def ledger_hashes(root: Path) -> dict:
    out = {}
    for n in SEGMENTS:
        p = Path(root) / "data" / "envelope" / f"{n}.yaml"
        if not p.is_file():
            raise CacheError(f"no committed ledger data/envelope/{n}.yaml")
        h = (yaml.safe_load(p.read_text(encoding="utf-8")) or {}).get("inputs_sha256_12")
        if not h:
            raise CacheError(f"data/envelope/{n}.yaml has no inputs_sha256_12")
        out[n] = str(h)
    return out


def ledger_digests(root: Path) -> dict:
    """{segment: sha256 hex of its committed ledger, CRLF read as LF}: what the key is made of (memo 116)."""
    out = {}
    for n in SEGMENTS:
        p = Path(root) / "data" / "envelope" / f"{n}.yaml"
        if not p.is_file():
            raise CacheError(f"no committed ledger data/envelope/{n}.yaml")
        out[n] = _sha(p.read_bytes().replace(b"\r\n", b"\n"))
    return out


def key_of(digests: dict) -> str:
    h = hashlib.sha256()
    for n in sorted(digests):
        h.update(f"{n}\0{digests[n]}\n".encode("utf-8"))
    return h.hexdigest()[:12]


def tag_of(key: str) -> str:
    return TAG_PREFIX + key


def _sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def _paths_in(value, at="meta") -> list:
    if isinstance(value, dict):
        return [p for k, v in value.items() for p in _paths_in(v, f"{at}.{k}")]
    if isinstance(value, list):
        return [p for i, v in enumerate(value) for p in _paths_in(v, f"{at}[{i}]")]
    return [f"{at} = {value!r}"] if isinstance(value, str) and _ABS.match(value) else []


def read_cache(cache: Path, hashes: dict, key: str) -> tuple:
    """(manifest, {name: bytes}) for the local cache; raises when it is not the committed ledgers' cache or would leak a path."""
    files, entries = {}, {}
    for n in SEGMENTS:
        p = Path(cache) / f"{n}.npz"
        if not p.is_file():
            raise CacheError(f"{n}.npz is missing from the cache: run `fy envelope build`")
        b = p.read_bytes()
        with np.load(io.BytesIO(b), allow_pickle=False) as z:
            meta = json.loads(str(z["meta"]))
        if str(meta.get("inputs_sha256_12")) != hashes[n]:
            raise CacheError(f"{n}.npz was built from inputs {meta.get('inputs_sha256_12')}, the committed ledger from {hashes[n]}: "
                             "commit the ledgers this build wrote, or rebuild")
        leaks = _paths_in(meta)
        if leaks:
            raise CacheError(f"{n}.npz names an absolute path, which a public release must not carry: {leaks[0]}")
        files[f"{n}.npz"] = b
        entries[f"{n}.npz"] = {"sha256": _sha(b), "bytes": len(b), "inputs_sha256_12": hashes[n]}
    manifest = {"schema": SCHEMA, "key": key, "files": entries}
    return manifest, files


def _manifest_bytes(manifest: dict) -> bytes:
    return (json.dumps(manifest, indent=1, sort_keys=True) + "\n").encode("utf-8")


def pack(manifest: dict, files: dict, out: Path) -> None:
    """The deterministic tar: MANIFEST.json, then the files by name."""
    with open(out, "wb") as f, tarfile.open(fileobj=f, mode="w", format=tarfile.USTAR_FORMAT) as t:
        for name, data in [(MANIFEST, _manifest_bytes(manifest))] + sorted(files.items()):
            info = tarfile.TarInfo(name)
            info.size, info.mtime, info.mode, info.uid, info.gid, info.uname, info.gname = len(data), 0, 0o644, 0, 0, "", ""
            t.addfile(info, io.BytesIO(data))


def unpack_checked(tar_path: Path, key: str) -> tuple:
    """(manifest, {name: bytes}) from the asset, every file checked against the manifest and the manifest against the key."""
    with tarfile.open(tar_path, mode="r:") as t:
        members = {m.name: m for m in t.getmembers()}
        if MANIFEST not in members:
            raise CacheError("the asset has no MANIFEST.json")
        manifest = json.loads(t.extractfile(members[MANIFEST]).read().decode("utf-8"))
        if manifest.get("schema") != SCHEMA or manifest.get("key") != key:
            raise CacheError(f"the asset is cache {manifest.get('key')} ({manifest.get('schema')}), not {key}")
        files = {}
        for name, e in sorted(manifest.get("files", {}).items()):
            if "/" in name or "\\" in name or not name.endswith(".npz") or name not in members:
                raise CacheError(f"the asset's manifest names {name!r}, which it does not hold as a plain .npz")
            b = t.extractfile(members[name]).read()
            if _sha(b) != e.get("sha256"):
                raise CacheError(f"{name} in the asset is not the bytes its manifest names")
            files[name] = b
    if set(files) != {f"{n}.npz" for n in SEGMENTS}:
        raise CacheError(f"the asset holds {sorted(files)}, not every segment")
    return manifest, files


# ---- GitHub ------------------------------------------------------------------------------------------------------------------------

class Gh:
    """The release calls, through the GitHub CLI's REST client (`gh api`), or a public HTTPS download for pull without it."""

    def __init__(self, repo: str = DEFAULT_REPO):
        self.repo = repo
        self.exe = shutil.which("gh")

    def _api(self, *args, stdout=None) -> bytes:
        if not self.exe:
            raise CacheError("the GitHub CLI (gh) is not on PATH: install it and run `gh auth login`")
        r = subprocess.run([self.exe, "api", *args], stdout=stdout or subprocess.PIPE, stderr=subprocess.PIPE)
        if r.returncode != 0:
            raise CacheError(f"gh api {args[0]}: {r.stderr.decode('utf-8', 'replace').strip()[:300]}")
        return r.stdout or b""

    def release(self, tag: str):
        if not self.exe:
            return {"tag_name": tag, "assets": [{"name": ASSET, "public_url": f"https://github.com/{self.repo}/releases/download/{tag}/{ASSET}"}]}
        try:
            return json.loads(self._api(f"repos/{self.repo}/releases/tags/{tag}"))
        except CacheError as e:
            if "Not Found" in str(e) or "404" in str(e):
                return None
            raise

    def create(self, tag: str, body: str) -> dict:
        return json.loads(self._api("-X", "POST", f"repos/{self.repo}/releases", "-f", f"tag_name={tag}", "-f", f"name={tag}",
                                    "-f", f"body={body}", "-F", "prerelease=true", "-f", "target_commitish=main"))

    def upload(self, release: dict, path: Path) -> None:
        url = release["upload_url"].split("{")[0] + f"?name={ASSET}"
        self._api("-X", "POST", url, "-H", "Content-Type: application/x-tar", "--input", str(path))

    def delete_asset(self, release: dict, asset: dict) -> None:
        self._api("-X", "DELETE", f"repos/{self.repo}/releases/assets/{asset['id']}")

    def download(self, asset: dict, dest: Path) -> None:
        if "public_url" in asset:
            try:
                with urllib.request.urlopen(asset["public_url"]) as r, open(dest, "wb") as f:
                    shutil.copyfileobj(r, f)
            except OSError as e:
                raise CacheError(f"no published cache at {asset['public_url']} ({e}); with gh installed, pull can also read a private repo")
            return
        with open(dest, "wb") as f:
            self._api("-H", "Accept: application/octet-stream", f"repos/{self.repo}/releases/assets/{asset['id']}", stdout=f)


def _asset(release: dict):
    return next((a for a in release.get("assets", []) if a.get("name") == ASSET), None)


# ---- the commands ------------------------------------------------------------------------------------------------------------------

def push(root: Path, cache: Path, gh, say=print) -> int:
    hashes = ledger_hashes(root)
    manifest, files = read_cache(cache, hashes, key_of(ledger_digests(root)))
    tag = tag_of(manifest["key"])
    with tempfile.TemporaryDirectory(prefix="fy-cache-") as tmp:
        tar = Path(tmp) / ASSET
        pack(manifest, files, tar)
        rel = gh.release(tag)
        if rel is not None and _asset(rel) is not None and _asset(rel).get("state", "uploaded") != "uploaded":
            # an upload that failed part-way leaves the asset in GitHub's `starter` state, never finished and unreadable (memo 116b
            # finding 2): it is this command's own leftover, so it is deleted and the upload runs again
            say(f"fy envelope cache: {tag} holds a partial {ASSET} (state {_asset(rel).get('state')}) from a failed upload; deleting it")
            gh.delete_asset(rel, _asset(rel))
        if rel is not None and _asset(rel) is not None:
            got = Path(tmp) / "published.tar"
            gh.download(_asset(rel), got)
            try:
                theirs, _ = unpack_checked(got, manifest["key"])
            except CacheError as e:
                raise CacheError(f"{tag} already holds a cache that does not check ({e}); delete that release by hand first")
            if theirs != manifest:
                raise CacheError(f"{tag} already holds a different cache for the same ledgers (built on another machine?); "
                                 "pull it, or delete that release by hand first")
            say(f"fy envelope cache: {tag} already holds this cache; nothing to do")
            return 0
        if rel is None:
            body = (f"The envelope cache (data/envelope/cache/*.npz) for the ledgers of key {manifest['key']}, pushed by "
                    "`fy envelope cache push`. Restore with `python tools/fy envelope cache pull`.\n\n```json\n"
                    + _manifest_bytes(manifest).decode("utf-8") + "```\n")
            rel = gh.create(tag, body)
        gh.upload(rel, tar)
        say(f"fy envelope cache: pushed {len(files)} files, {sum(len(b) for b in files.values()) / 1e6:.1f} MB, as {tag}")
    return 0


def pull(root: Path, cache: Path, gh, say=print) -> int:
    hashes = ledger_hashes(root)
    key = key_of(ledger_digests(root))
    tag = tag_of(key)
    try:
        local, _ = read_cache(cache, hashes, key)
        say(f"fy envelope cache: the local cache is already {tag}'s (by its inputs hashes); pulling to check its bytes")
    except CacheError:
        local = None
    rel = gh.release(tag)
    if rel is None or _asset(rel) is None:
        raise CacheError(f"no published cache {tag} for the committed ledgers: the machine that built them runs `fy envelope cache push`")
    with tempfile.TemporaryDirectory(prefix="fy-cache-") as tmp:
        got = Path(tmp) / ASSET
        gh.download(_asset(rel), got)
        manifest, files = unpack_checked(got, key)
        if local == manifest:
            say(f"fy envelope cache: the local cache is {tag}'s, byte for byte; nothing written")
            return 0
        Path(cache).mkdir(parents=True, exist_ok=True)
        for name, b in sorted(files.items()):
            part = Path(cache) / (name + ".part")
            part.write_bytes(b)
            os.replace(part, Path(cache) / name)
    say(f"fy envelope cache: pulled {tag}: {len(files)} files, {sum(len(b) for b in files.values()) / 1e6:.1f} MB into the cache")
    return 0


def key(root: Path, cache: Path, say=print) -> int:
    hashes = ledger_hashes(root)
    k = key_of(ledger_digests(root))
    try:
        read_cache(cache, hashes, k)
        state = "the local cache matches the committed ledgers"
    except CacheError as e:
        state = f"the local cache does not match: {e}"
    say(f"{tag_of(k)}: {state}")
    return 0
