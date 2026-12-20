"""Offline-only single admission domain for the witnessed SDK generation chain.

One trusted fixture parent and one exact provider binding select the *same*
four stores for every cooperating caller. Reuse the existing witnessed journal
as the scope-wide one-shot gate, not a second admission ledger. Even verified
completion remains HOLD. No recovery, live exclusivity or rollback-proof root.
"""
from pathlib import Path
import sys

from scripts.lantmateriet_pinned_activation import ActivationRejected,_canonical,_hash
from scripts.lantmateriet_remote_head_anchor import _own
from scripts.lantmateriet_remote_anchor_provider_witness import (
    WitnessedRotatingWriterService,_provider_binding,provision as provision_provider,
)
from scripts.lantmateriet_azure_anchor_sdk_generation import (
    GenerationSdkJournal,provision as provision_journal,
)


def _identity(service_id,witness_id,writer_key,fence_key,service_key):
    scope=_hash(_provider_binding(service_id,writer_key,fence_key,_own(service_key),witness_id))
    # Stable domain-separated IDs; caller cannot choose a fresh ledger or witness.
    def derive(role):
        return _hash(_canonical({"domain":"skog/synthetic-azure-sdk-scope/v1",
                                 "provider_scope":scope,"role":role}))
    return scope,derive("journal"),derive("journal-witness")


def _layout(parent,scope):
    if sys.platform!="linux":
        raise ActivationRejected("Linux fixture required")
    parent=Path(parent).absolute()
    if not parent.is_dir() or parent.resolve()!=parent:
        raise ActivationRejected("trusted existing canonical fixture parent required")
    root=parent/scope
    paths=(root,root/"provider",root/"provider-witness",root/"journal",root/"journal-witness")
    if any(p.is_symlink() for p in paths):
        raise ActivationRejected("no scope-store symlink")
    return paths


def _provider(paths,*,service_id,witness_id,writer_key,fence_key,service_key,clock):
    return WitnessedRotatingWriterService(paths[1],paths[2],service_id=service_id,
            witness_id=witness_id,writer_key=writer_key,fence_key=fence_key,
            service_key=service_key,clock=clock)


def provision_scope(parent,*,service_id,witness_id,writer_key,fence_key,service_key,clock):
    """Explicit fresh entire scope only. Never recreate a lost journal pair."""
    cfg=dict(service_id=service_id,witness_id=witness_id,writer_key=writer_key,
             fence_key=fence_key,service_key=service_key,clock=clock)
    scope,ledger,anchor=_identity(service_id,witness_id,writer_key,fence_key,service_key)
    _provision_layout(_layout(parent,scope),ledger,anchor,cfg)


def _provision_layout(paths,ledger,anchor,cfg):
    try:
        # Atomic exclusive reservation. Partial provisioning is never repaired.
        paths[0].mkdir(mode=0o700)
    except FileExistsError as exc:
        raise ActivationRejected("scope already provisioned or incomplete; HOLD") from exc
    provision_provider(paths[1],paths[2],service_id=cfg["service_id"],witness_id=cfg["witness_id"],
                       writer_key=cfg["writer_key"],fence_key=cfg["fence_key"],service_key=_own(cfg["service_key"]))
    provider=_provider(paths,**cfg)
    provision_journal(paths[3],ledger,paths[4],anchor,provider)


class ScopeSdkJournal:
    """Fixed scope, fixed pair, any number of callers, at most one admission.

    The parent and provider configuration are trusted fixture configuration,
    not untrusted request fields. Do not mix with legacy direct journal/provider
    APIs. A second trusted root or coordinated rollback is outside this proof.
    """
    _journal_type=GenerationSdkJournal

    def __init__(self,parent,*,service_id,witness_id,writer_key,fence_key,service_key,clock):
        self.scope,self.ledger,self.anchor_id=_identity(
            service_id,witness_id,writer_key,fence_key,service_key)
        self.paths=_layout(parent,self.scope)
        if not self.paths[0].is_dir():
            raise ActivationRejected("existing scope required; HOLD")
        # No implicit provision; missing or inconsistent stores deny construction.
        self.provider=_provider(self.paths,service_id=service_id,witness_id=witness_id,
                writer_key=writer_key,fence_key=fence_key,service_key=service_key,clock=clock)
        self._journal=self._journal_type(self.paths[3],self.ledger,self.paths[4],
                                          self.anchor_id,self.provider)

    def status(self):
        return self._journal.status()

    def run(self,request,session):
        return self._journal.run(request,session)

    def close(self):
        self._journal.close()
