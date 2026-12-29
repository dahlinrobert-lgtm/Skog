"""D1.4d: retained in-memory witness for disposable archive/privacy fixtures.

No external service, durable witness, restore, deletion or release.
"""
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path
from threading import RLock
import sqlite3

from scripts import diary_delta_contention_rehearsal as archive
from scripts import diary_delta_durable_compaction_rehearsal as durable
from scripts import diary_delta_capacity_rehearsal as capacity
from scripts import diary_delta_storage_rehearsal as delta
from scripts import shared_privacy_checkpoint_graph_rehearsal as graph

MAX_CHECKPOINTS = 8


@dataclass(frozen=True)
class Artifact:
    directory: str
    role: str
    files: tuple


@dataclass(frozen=True)
class Snapshot:
    anchor: str
    catalog: str
    revision: int
    graph: str
    vector: str
    artifacts: tuple

    @property
    def pin(self):
        return delta.digest({"schema": "synthetic-d14d-witness-v1",
                             "anchor": self.anchor, "catalog": self.catalog, "revision": self.revision,
                             "graph": self.graph, "vector": self.vector,
                             "artifacts": [(a.directory, a.role, a.files) for a in self.artifacts]})


@dataclass(frozen=True)
class Outcome:
    status: str
    decision: str = "HOLD"
    restore_allowed: bool = False
    deletion_allowed: bool = False
    production_allowed: bool = False


def observe(root, primary, custody, policy, inherited, roster, heads,
            anchor_pin, catalog_pin, tick, *, confirm_synthetic):
    """Untrusted observation of all archive files and exact confirmed privacy vector."""
    if not (type(root) is type(Path()) and root.is_absolute() and root.is_dir()
            and not root.is_symlink() and all(type(p) is type(Path())
            and not p.resolve().is_relative_to(root.resolve()) for p in (primary, custody))):
        raise graph.Hold("separate fixtures")
    gp, raw, hp = graph._vector(policy, inherited, roster, heads, tick)

    def operation(c, p):
        if graph._custody(c, gp) != (hp, None, None):
            raise graph.Hold("privacy pending or stale")
        graph._primary(p, gp, raw)
        with archive.locked(root):
            head = archive._head_locked(root, anchor_pin)
            if head["pin"] != catalog_pin or (root / (durable.DB + "-journal")).exists():
                raise graph.Hold("archive stale or unstable")
            with closing(durable.connect(root)) as db:
                rows, _ = durable.catalog(db, anchor_pin)
            known = {row[1] for row in rows}
            active = rows[-1][1]
            artifacts = []
            for folder in sorted((p for p in root.iterdir() if p.is_dir()), key=lambda p: p.name):
                role = ("original" if folder.name == "full" else
                        "active" if folder.name == active else
                        "retained" if folder.name in known else "quarantine")
                pins = capacity.archive_pins(folder)
                files = tuple((name, (folder / name).stat().st_size, pin)
                              for name, pin in sorted(pins.items()))
                artifacts.append(Artifact(folder.name, role, files))
            return Snapshot(anchor_pin, catalog_pin, head["revision"], gp, hp, tuple(artifacts))
    return graph._pair(primary, custody, confirm_synthetic, operation)


class Witness:
    """Bounded monotonic in-memory fixture, held outside the three stores.

    Caller names exact prior and planned successor independently. The witness
    cannot be recreated from an observed old archive, and is not durable or
    authenticated. One instance models a separately retained trust boundary.
    """
    def __init__(self, genesis, *, confirm_synthetic):
        if confirm_synthetic is not True or type(genesis) is not Snapshot:
            raise graph.Hold("explicit fixture genesis required")
        self._lock = RLock()
        self._history = [genesis]
        self._pending = None

    def prepare(self, prior, successor, *, confirm_synthetic):
        with self._lock:
            if (confirm_synthetic is not True or self._pending is not None
                    or type(prior) is not Snapshot or type(successor) is not Snapshot
                    or prior != self._history[-1] or successor in self._history
                    or successor.anchor != prior.anchor or successor.graph != prior.graph
                    or successor.revision < prior.revision
                    or len(self._history) >= MAX_CHECKPOINTS):
                return Outcome("HOLD")
            self._pending = successor
            return Outcome("PENDING")

    def check(self, expected, *args, confirm_synthetic):
        with self._lock:
            if (confirm_synthetic is not True or self._pending is not None
                    or type(expected) is not Snapshot or expected != self._history[-1]):
                return Outcome("HOLD")
            try:
                current = observe(*args, confirm_synthetic=True)
                return Outcome("METADATA_CURRENT" if current == expected else "HOLD")
            except (ValueError, OSError, sqlite3.Error, archive.Busy):
                return Outcome("HOLD")

    def reconcile(self, prior, successor, *args, confirm_synthetic):
        with self._lock:
            if (confirm_synthetic is not True or type(prior) is not Snapshot
                    or type(successor) is not Snapshot or prior != self._history[-1]
                    or self._pending is None or successor != self._pending):
                return Outcome("HOLD")
            try:
                current = observe(*args, confirm_synthetic=True)
            except (ValueError, OSError, sqlite3.Error, archive.Busy):
                return Outcome("HOLD")
            if current == prior:
                return Outcome("PENDING")  # no retry or cancellation
            if current != successor:
                return Outcome("HOLD")
            self._history.append(successor)
            self._pending = None
            return Outcome("CHECKPOINT_CONFIRMED")
