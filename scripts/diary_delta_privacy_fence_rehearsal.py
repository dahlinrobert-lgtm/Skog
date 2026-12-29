"""D1.4c: synthetic archive/catalog and shared privacy pair admission seam.

Metadata only. No compaction, restoration, deletion, payload or publication.
"""
from dataclasses import asdict, dataclass
from pathlib import Path
import sqlite3

from scripts import diary_delta_contention_rehearsal as archive
from scripts import diary_delta_storage_rehearsal as delta
from scripts import shared_privacy_checkpoint_graph_rehearsal as graph
from scripts import shared_privacy_lifecycle_rehearsal as lifecycle

p01 = lifecycle.p01


@dataclass(frozen=True)
class Ticket:
    anchor_pin: str
    catalog_pin: str
    graph_pin: str
    vector_pin: str
    copy: lifecycle.Copy
    staged_tick: int


@dataclass(frozen=True)
class Outcome:
    status: str
    ticket: Ticket | None = None
    fixture_rechecked: bool = False
    decision: str = "HOLD"
    restore_allowed: bool = False
    deletion_allowed: bool = False
    production_allowed: bool = False


def lane_binding(anchor_pin, catalog_pin, target, generation, lane):
    """Domain-separated metadata binding, NOT a hash of actual copy bytes."""
    if not (p01._digest(anchor_pin) and p01._digest(catalog_pin)
            and type(target) is lifecycle.Target and type(target.use) is p01.UseKey
            and target.use.source_id == p01.PROFILES[0]
            and p01._tick(generation) and generation > 0
            and type(lane) is str and lane in lifecycle.LANES):
        raise graph.Hold("archive copy binding")
    return delta.digest({"schema": "synthetic-d14c-archive-copy-v1",
                         "anchor": anchor_pin, "catalog": catalog_pin,
                         "target": asdict(target), "generation": generation, "lane": lane})


def _check(root, primary, custody, policy, inherited, roster, heads,
           anchor_pin, catalog_pin, copy, now, confirmed, ticket=None):
    if not (type(root) is type(Path()) and root.is_absolute()
            and root.is_dir() and not root.is_symlink()
            and all(type(p) is type(Path()) and not p.resolve().is_relative_to(root.resolve())
                    for p in (primary, custody))):
        raise graph.Hold("separate archive and privacy fixtures")
    gp, raw, hp = graph._vector(policy, inherited, roster, heads, now)
    if type(copy) is not lifecycle.Copy or copy.target not in roster.targets:
        raise graph.Hold("copy target")
    if copy.digest != lane_binding(anchor_pin, catalog_pin, copy.target,
                                  copy.generation, copy.lane):
        raise graph.Hold("archive binding")
    current = Ticket(anchor_pin, catalog_pin, gp, hp, copy, now)
    if ticket is not None:
        if (type(ticket) is not Ticket or not p01._tick(ticket.staged_tick)
                or ticket.staged_tick > now
                or ticket != Ticket(anchor_pin, catalog_pin, gp, hp, copy, ticket.staged_tick)):
            raise graph.Hold("stale ticket")
    index = roster.targets.index(copy.target)

    def operation(c, p):
        if graph._custody(c, gp) != (hp, None, None):
            raise graph.Hold("pending or stale privacy head")
        graph._primary(p, gp, raw)
        for j, upstream in enumerate(heads):
            if j != index and index in graph._reachable(roster, j):
                if upstream.status != "active" or now >= min(
                        upstream.retention_until_tick, upstream.review_until_tick):
                    raise graph.Hold("upstream not active")
        checked = lifecycle.check_copy(policy, inherited, heads[index], heads[index], copy, now)
        if not checked.fixture_copy_consistent:
            raise graph.Hold("copy fence")
        # Single cooperative reservation: custody -> primary -> archive inode.
        # No nested public stage/recheck or write to any store.
        with archive.locked(root):
            if archive._head_locked(root, anchor_pin)["pin"] != catalog_pin:
                raise graph.Hold("stale archive head")
            return (Outcome("METADATA_RECHECKED", fixture_rechecked=True) if ticket is not None
                    else Outcome("METADATA_STAGED", ticket=current))
    return graph._pair(primary, custody, confirmed, operation)


def stage(root, primary, custody, policy, inherited, roster, heads,
          anchor_pin, catalog_pin, copy, now, *, confirm_synthetic):
    try:
        return _check(root, primary, custody, policy, inherited, roster, heads,
                      anchor_pin, catalog_pin, copy, now, confirm_synthetic)
    except (ValueError, OSError, sqlite3.Error, archive.Busy):
        return Outcome("HOLD")


def recheck(root, primary, custody, policy, inherited, roster, heads,
            anchor_pin, catalog_pin, copy, now, ticket, *, confirm_synthetic):
    if type(ticket) is not Ticket:
        return Outcome("HOLD")
    try:
        return _check(root, primary, custody, policy, inherited, roster, heads,
                      anchor_pin, catalog_pin, copy, now, confirm_synthetic, ticket)
    except (ValueError, OSError, sqlite3.Error, archive.Busy):
        return Outcome("HOLD")
