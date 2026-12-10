"""Validation (body plans brief 1, the four rules). Every problem names the file and the key, the key as a slash path into the file
(`splits/0/hosts/seg.thorax/1/confidence`), the empty key for the file as a whole.

1. Schemas pass. Ids are unique and match their filenames. `segment` is a seg. thread record; a jnt. subject is a thread record and its
   `drives` keys are that record's hinges. Tenant ids are unique within the list they sit in (one segment's allowances, one fit-out's
   tenants, what one split hosts in one segment).
2. Every segment named under `hosts`, in allowances.yaml or by a fit-out resolves to an envelope ledger through `load.ledger_stem`; the
   ledger must carry the policy's shell, a sheet mass, a length and a readable section table.
3. A fit-out that is not retired lists `supports` for every subject in play that involves its segment (an empty list is allowed).
4. Every split id under `supports` exists, belongs to that subject and involves that segment.
"""
from __future__ import annotations

from dataclasses import dataclass

import jsonschema

from . import load as ld


@dataclass(frozen=True, order=True)
class Problem:
    file: str
    key: str
    message: str

    def __str__(self):
        return f"{self.file}: {self.key or '(file)'}: {self.message}"


def _key(path) -> str:
    return "/".join(str(p) for p in path)


def _schema_problems(src: ld.Source, kind: str) -> list:
    v = jsonschema.Draft202012Validator(ld.schema(kind))
    out = []
    for e in sorted(v.iter_errors(src.data), key=lambda e: (list(map(str, e.absolute_path)), e.message)):
        msg = e.message
        if e.validator == "oneOf" and "primitive" in str(e.schema):
            msg = "a tenant needs exactly one of primitive and volume_l"
        out.append(Problem(src.path, _key(e.absolute_path), msg if len(msg) < 240 else msg[:237] + "..."))
    return out


def _tenant_ids(path: str, key: str, tenants, out: list):
    seen = set()
    for i, t in enumerate(tenants or []):
        tid = t.get("id") if isinstance(t, dict) else None
        if tid in seen:
            out.append(Problem(path, f"{key}/{i}/id", f"tenant id {tid!r} is used twice in this list"))
        seen.add(tid)


def _number(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def tail(any_id: str) -> str:
    """seg.thorax -> thorax, sys.battery -> battery, jnt.shoulder -> shoulder."""
    return any_id.split(".", 1)[1]


def _segment(inp: ld.Inputs, seg: str, path: str, key: str, out: list, shell: str | None) -> bool:
    """Rule 1 (a seg. record) and rule 2 (a ledger that level 0 can read). True when the segment is usable."""
    rec = inp.records.get(seg)
    if not isinstance(rec, dict) or rec.get("kind") != "segment" or "body" not in rec:
        out.append(Problem(path, key, f"{seg} is not a segment record in thread/records/"))
        return False
    stem = ld.ledger_stem(rec)
    led = inp.ledger(stem)
    if led is None:
        out.append(Problem(path, key, f"{seg} has no envelope ledger: data/envelope/{stem}.yaml does not exist"))
        return False
    ok = True
    if led.error:
        out.append(Problem(led.path, "sections_csv", led.error))
        ok = False
    if shell and shell not in led.inner_volume_l:
        out.append(Problem(led.path, f"inner_volume_l/{shell}", f"the ledger has no inner volume for the policy shell {shell}"))
        ok = False
    for k, v in (("sheet_mass_kg", led.sheet_mass_kg), ("length_mm", led.length_mm)):
        if not _number(v):
            out.append(Problem(led.path, k, "missing or not a number"))
            ok = False
    if shell and shell in led.inner_volume_l and not (_number(led.inner_volume_l[shell]) and led.inner_volume_l[shell] > 0):
        out.append(Problem(led.path, f"inner_volume_l/{shell}", "not a positive number"))
        ok = False
    if not led.error and not led.widths:
        out.append(Problem(led.path, "sections_csv", f"{led.sections_csv} has no station rows"))
        ok = False
    return ok


def hosts_of(split) -> dict:
    """A split's hosts, or {} when the split or its hosts are malformed (the schema reports that; the rules must not crash on it)."""
    h = split.get("hosts") if isinstance(split, dict) else None
    return h if isinstance(h, dict) else {}


def splits_in(src) -> list:
    """A split set's split entries that are mappings, or [] when the file did not parse into a split set."""
    sps = src.data.get("splits") if isinstance(src.data, dict) else None
    return [sp for sp in sps if isinstance(sp, dict)] if isinstance(sps, list) else []


def involved(split: dict) -> list:
    return sorted(hosts_of(split).keys())


def live(item: dict) -> bool:
    return isinstance(item, dict) and item.get("status") != "retired"


def scope_of(inp: ld.Inputs) -> list:
    """The segments that have at least one fit-out that is not retired."""
    return sorted({s.data["segment"] for s in inp.fitouts.values() if isinstance(s.data, dict) and live(s.data)
                   and isinstance(s.data.get("segment"), str)})


def splits_of(inp: ld.Inputs) -> dict:
    """split id -> (subject, split dict, path, index) over every split set that parsed."""
    out = {}
    for subject, src in inp.split_sets.items():
        for i, sp in enumerate(splits_in(src)):
            if isinstance(sp.get("id"), str) and sp["id"] not in out:
                out[sp["id"]] = (subject, sp, src.path, i)
    return out


def subjects_in_play(inp: ld.Inputs, scope: list) -> list:
    """A subject is in play when one of its splits that is not retired involves a segment in scope."""
    out = set()
    for subject, src in inp.split_sets.items():
        for sp in splits_in(src):
            if live(sp) and set(involved(sp)) & set(scope):
                out.add(subject)
    return sorted(out)


def involves(inp: ld.Inputs, subject: str, seg: str) -> bool:
    src = inp.split_sets.get(subject)
    return bool(src and any(live(sp) and seg in hosts_of(sp) for sp in splits_in(src)))


def validate(inp: ld.Inputs) -> list:
    out: list = []
    shell = None
    # ---- policy
    if inp.policy is None:
        out.append(Problem("bodyplan/policy.yaml", "", "missing"))
    elif inp.policy.error:
        out.append(Problem(inp.policy.path, "", inp.policy.error))
    else:
        ps = _schema_problems(inp.policy, "policy")
        out += ps
        if not ps:
            p = inp.policy.data
            shell = p["shell"]
            if p["fill_tight"] < p["fill_clear"]:
                out.append(Problem(inp.policy.path, "fill_tight", f"{p['fill_tight']} is below fill_clear {p['fill_clear']}"))
    # ---- allowances
    if inp.allowances is None:
        out.append(Problem("bodyplan/allowances.yaml", "", "missing"))
    elif inp.allowances.error:
        out.append(Problem(inp.allowances.path, "", inp.allowances.error))
    else:
        ps = _schema_problems(inp.allowances, "allowances")
        out += ps
        if not ps:
            for seg, tenants in inp.allowances.data["segments"].items():
                _segment(inp, seg, inp.allowances.path, f"segments/{seg}", out, shell)
                _tenant_ids(inp.allowances.path, f"segments/{seg}", tenants, out)
    # ---- split sets
    seen_split: dict = {}
    for subject, src in sorted(inp.split_sets.items()):
        if src.error:
            out.append(Problem(src.path, "", src.error))
            continue
        ps = _schema_problems(src, "split-set")
        out += ps
        if ps:
            continue
        d = src.data
        if d["subject"] != subject:
            out.append(Problem(src.path, "subject", f"{d['subject']} does not match the filename stem {subject}"))
        hinges = None
        if subject.startswith("jnt."):
            rec = inp.records.get(subject)
            if not isinstance(rec, dict) or rec.get("kind") != "joint":
                out.append(Problem(src.path, "subject", f"{subject} is not a joint record in thread/records/"))
            else:
                hinges = set(rec.get("hinges") or [])
        for i, sp in enumerate(d["splits"]):
            key = f"splits/{i}"
            want = f"sp.{tail(subject)}."
            if not sp["id"].startswith(want):
                out.append(Problem(src.path, f"{key}/id", f"{sp['id']} must start with {want} (sp.<subject tail>.<slug>)"))
            if sp["id"] in seen_split:
                out.append(Problem(src.path, f"{key}/id", f"split id {sp['id']} is already used in {seen_split[sp['id']]}"))
            seen_split.setdefault(sp["id"], src.path)
            for seg, tenants in sp["hosts"].items():
                _segment(inp, seg, src.path, f"{key}/hosts/{seg}", out, shell)
                _tenant_ids(src.path, f"{key}/hosts/{seg}", tenants, out)
            if "drives" in sp:
                if not subject.startswith("jnt."):
                    out.append(Problem(src.path, f"{key}/drives", "drives is for joint subjects only"))
                elif hinges is not None:
                    for h in sp["drives"]:
                        if h not in hinges:
                            out.append(Problem(src.path, f"{key}/drives/{h}", f"{h} is not a hinge of {subject} ({', '.join(sorted(hinges))})"))
    # ---- fit-outs
    fit_ok = {}
    for fid, src in sorted(inp.fitouts.items()):
        if src.error:
            out.append(Problem(src.path, "", src.error))
            continue
        ps = _schema_problems(src, "fitout")
        out += ps
        if ps:
            continue
        d = src.data
        if d["id"] != fid:
            out.append(Problem(src.path, "id", f"{d['id']} does not match the filename stem {fid}"))
        elif not fid.startswith(f"fo.{tail(d['segment'])}."):
            out.append(Problem(src.path, "id", f"{fid} must start with fo.{tail(d['segment'])}. (fo.<segment tail>.<slug>)"))
        _segment(inp, d["segment"], src.path, "segment", out, shell)
        _tenant_ids(src.path, "tenants", d["tenants"], out)
        fit_ok[fid] = d
    # ---- rules 3 and 4 (on what parsed)
    scope = scope_of(inp)
    play = subjects_in_play(inp, scope)
    splits = splits_of(inp)
    for fid, d in sorted(fit_ok.items()):
        path, seg = inp.fitouts[fid].path, d["segment"]
        if live(d):
            for subject in play:
                if involves(inp, subject, seg) and subject not in d["supports"]:
                    out.append(Problem(path, f"supports/{subject}", f"{subject} involves {seg} and is not listed: list the splits this fit-out "
                                                                    "can host, or an empty list for none"))
        for subject, ids in d["supports"].items():
            if subject not in inp.split_sets:
                out.append(Problem(path, f"supports/{subject}", f"no split set bodyplan/splits/{subject}.yaml"))
                continue
            for i, sid in enumerate(ids):
                where = f"supports/{subject}/{i}"
                if sid not in splits:
                    out.append(Problem(path, where, f"{sid} is not a split in any split set"))
                elif splits[sid][0] != subject:
                    out.append(Problem(path, where, f"{sid} belongs to {splits[sid][0]}, not {subject}"))
                elif seg not in hosts_of(splits[sid][1]):
                    out.append(Problem(path, where, f"{sid} does not involve {seg} (its segments: {', '.join(involved(splits[sid][1]))})"))
    return sorted(set(out))
