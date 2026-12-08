"""A Daedalus goal ticket, docs/briefs/daedalus/<id>.md (agent team brief 2, T3): YAML front matter that tools read, then the prose Joe approves.

Front matter fields: id (dg-NNN-<slug>), title, placement (cloud, or pc with placement_reason, brief 2 Decision 2), daedalus_model,
athena_model (never the same as daedalus_model, Decision 5), budget {p1_minutes, p2p3_minutes, usage_share, rounds}."""
from __future__ import annotations

import re
from pathlib import Path

import yaml

ID_RE = re.compile(r"^dg-[0-9]{3}-[a-z0-9-]+$")
MODELS = ("fable", "opus", "sonnet", "haiku")
ATHENA_MODELS = ("opus", "sonnet")
TEMPLATE_ID = "dg-NNN-slug"


class TicketError(ValueError):
    pass


def front_matter(text: str) -> dict:
    m = re.match(r"^---\n(.*?)\n---\n", text.replace("\r\n", "\n"), re.S)
    if not m:
        raise TicketError("no YAML front matter (a block between --- lines at the top)")
    data = yaml.safe_load(m.group(1))
    if not isinstance(data, dict):
        raise TicketError("the front matter is not a mapping")
    return data


def parse(text: str, template: bool = False) -> dict:
    t = front_matter(text)
    gid = t.get("id")
    if not (template and gid == TEMPLATE_ID) and not (isinstance(gid, str) and ID_RE.match(gid)):
        raise TicketError(f"id {gid!r} is not dg-NNN-<slug>")
    if not t.get("title"):
        raise TicketError("no title")
    placement = t.get("placement")
    if placement not in ("cloud", "pc"):
        raise TicketError(f"placement {placement!r} is neither cloud nor pc")
    if placement == "pc" and not t.get("placement_reason"):
        raise TicketError("placement pc needs placement_reason (brief 2, Decision 2)")
    dm, am = t.get("daedalus_model"), t.get("athena_model")
    if dm not in MODELS:
        raise TicketError(f"daedalus_model {dm!r} is not one of {MODELS}")
    if am not in ATHENA_MODELS:
        raise TicketError(f"athena_model {am!r} is not one of {ATHENA_MODELS}" + (" (Athena never runs on the same model as Daedalus)" if am == dm else ""))
    if am == dm:
        raise TicketError("athena_model is the same model as daedalus_model")
    b = t.get("budget")
    if not isinstance(b, dict):
        raise TicketError("no budget")
    for k in ("p1_minutes", "p2p3_minutes", "usage_share", "rounds"):
        if not isinstance(b.get(k), (int, float)) or isinstance(b.get(k), bool) or b[k] <= 0:
            raise TicketError(f"budget.{k} must be a positive number, got {b.get(k)!r}")
    if not isinstance(b["rounds"], int):
        raise TicketError("budget.rounds must be an integer")
    return t


def path(root: Path, goal: str) -> Path:
    return Path(root) / "docs" / "briefs" / "daedalus" / f"{goal}.md"


def load(root: Path, goal: str) -> dict:
    p = path(root, goal)
    if not p.is_file():
        raise TicketError(f"no ticket {p.relative_to(root).as_posix()}")
    t = parse(p.read_text(encoding="utf-8"))
    if t["id"] != goal:
        raise TicketError(f"the ticket's id {t['id']} is not its file name {goal}")
    return t


def placement_text(t: dict) -> str:
    return "cloud" if t["placement"] == "cloud" else f"pc: {t['placement_reason']}"
