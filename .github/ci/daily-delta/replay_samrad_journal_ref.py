"""Local lost-runner recovery replay using the exact retained Dec 23 observation."""
import argparse
import gzip
import json
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

from samrad_producer_handoff import stage, blob_id
from samrad_journal_ref import bootstrap, stage_event, restore, verify, create_commit, check_intent_objects
from scripts.samrad_archive_custody import git
from scripts.samrad_archive_writer import prepare_append
from scripts.samrad_receipt_ledger import initialize, stage_intent, finish, recovery_status

CHECKED='2026-12-23T14:05:29.229653Z'
SCOPE='9c597758897297d34eb6ae733e56c5998587de4ff478fd8e82ae1a510dcfa76a'
PATH='data/samrad_snapshots/samrad_20261223T140529Z.json.gz'
PRIOR='data/samrad_snapshots/samrad_20261222T142450Z.json.gz'
RULES={'id':30519055,'name':'Protect-samrad-monitor-history','target':'branch','source_type':'Repository',
       'source':'dahlinrobert-lgtm/Skog','enforcement':'active','current_user_can_bypass':'never',
       'conditions':{'ref_name':{'include':['refs/heads/samrad-monitor-history'],'exclude':[]}},
       'bypass_actors':[],'rules':[{'type':'deletion'},{'type':'non_fast_forward'}]}


def reject(fn):
    try: fn()
    except (ValueError, OSError): return
    raise AssertionError('expected rejection')


def clone(source, target):
    subprocess.run(['git','clone','-q','--no-hardlinks',str(source),str(target)],check=True)
    git(target,'config','user.name','Local replay'); git(target,'config','user.email','local@invalid')


def run(manifest, snapshot, previous, *, anchored=False):
    with TemporaryDirectory(prefix='samrad-real-journal-') as tmp:
        d=Path(tmp); producer=d/'producer'; repo=d/'old-runner'; repo.mkdir()
        subprocess.run(['git','init','-q',str(repo)],check=True)
        git(repo,'config','user.name','Local replay'); git(repo,'config','user.email','local@invalid')
        (producer/PATH).parent.mkdir(parents=True); (repo/PRIOR).parent.mkdir(parents=True)
        assert blob_id(snapshot.read_bytes())=='aa7e92d850e868b51147b7a59671c6bceefed4d4'
        assert blob_id(manifest.read_bytes())=='8f626962713061e24ab882ebdf98db52c06d2526'
        assert blob_id(previous.read_bytes())=='59bac9c519f56c915a29a9b58fc82351a7603642'
        shutil.copyfile(snapshot,producer/PATH); shutil.copyfile(manifest,producer/'data/samrad_latest_manifest.json')
        latest=(json.dumps(json.loads(gzip.decompress(snapshot.read_bytes())),ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode()
        assert blob_id(latest)=='f3f1b5b096e0819e23288e52c571fc3015acb3e2'
        (producer/'data/samrad_latest.json').write_bytes(latest); shutil.copyfile(previous,repo/PRIOR)
        git(repo,'add',PRIOR); git(repo,'commit','-qm','retained preceding original')
        seed=git(repo,'rev-parse','HEAD').decode().strip(); root=bootstrap(repo,seed,SCOPE,anchored=anchored)
        handoff=stage(producer,repo,'daily',CHECKED,CHECKED,SCOPE,PRIOR)
        candidate=prepare_append(repo,seed,seed,handoff['source_commit'],handoff['approved_blobs'],RULES)['commit']
        pins={k:handoff[k] for k in ('source_commit','scope_hash','checked_at','manifest_sha256','snapshot_sha256','path')}
        pins.update(seed=seed,parent=seed,commit=candidate,readback_head=candidate,previous_receipt_sha256=None)
        local=d/'old.sqlite'; tail0=initialize(local,seed,SCOPE); tail1=stage_intent(local,seed,SCOPE,tail0,pins)
        before_refs=git(repo,'show-ref'); before_index=(repo/'.git/index').read_bytes()
        intent=stage_event(repo,root,root,seed,SCOPE,tail0,tail1,local)['journal_commit']
        assert git(repo,'show-ref')==before_refs and (repo/'.git/index').read_bytes()==before_index
        # Only disposable fixture ref, anchor simulated by explicit exact head/tail.
        git(repo,'update-ref','refs/heads/journal',intent)
        new=d/'restarted'; reader=d/'reader'; clone(repo,new); clone(repo,reader)
        shutil.rmtree(repo); local.unlink(); shutil.rmtree(producer)
        # Original source and candidate survive solely through the journal parents.
        assert git(new,'cat-file','blob',handoff['objects'][PATH])==snapshot.read_bytes()
        assert git(new,'cat-file','-t',candidate).strip()==b'commit'
        restored=d/'restored.sqlite'; state=restore(new,root,intent,seed,SCOPE,tail1,restored)
        assert state['pending']==pins
        assert recovery_status(restored,seed,SCOPE,tail1,seed)['status']=='pending_not_published_hold'
        assert recovery_status(restored,seed,SCOPE,tail1,candidate)['status']=='pending_readback_required_hold'
        # Simulate accepted candidate readback using separate local object database.
        git(reader,'checkout','-q','--detach',candidate)
        result=finish(restored,seed,SCOPE,tail1,pins,new,reader); tail2=result['tail']
        final=stage_event(new,root,intent,seed,SCOPE,tail1,tail2,restored)['journal_commit']
        again=d/'again.sqlite'; finalstate=restore(new,root,final,seed,SCOPE,tail2,again)
        assert finalstate['head']==candidate and finalstate['pending'] is None
        assert finalstate['receipt']==result['receipt'] and recovery_status(again,seed,SCOPE,tail2,candidate)['status']=='settled_local_only'
        reject(lambda: verify(new,root,intent,seed,SCOPE,tail2))
        reject(lambda: verify(new,root,final,seed,SCOPE,'0'*64))
        reject(lambda: restore(new,root,final,seed,SCOPE,tail2,again))
        reject(lambda: stage_event(new,root,root,seed,SCOPE,tail0,tail2,restored))
        changed=create_commit(new,final,[],'genesis.json',b'{}')
        reject(lambda: verify(new,root,changed,seed,SCOPE,tail2))
        raw=git(new,'show',intent+':events/000001.json')
        wrong=create_commit(new,root,[],'events/000001.json',raw)
        reject(lambda: verify(new,root,wrong,seed,SCOPE,tail1))
        reject(lambda: check_intent_objects(new,{**pins,'source_commit':root}))
        reject(lambda: check_intent_objects(new,{**pins,'commit':pins['source_commit']}))
        genesis_raw=git(new,'show',root+':genesis.json')
        foreign=create_commit(new,pins['source_commit'],[],'genesis.json',genesis_raw,inherit=False)
        reject(lambda: verify(new,foreign,foreign,seed,SCOPE,tail0))
        inherited=create_commit(new,seed,[],'genesis.json',genesis_raw)
        reject(lambda: verify(new,inherited,inherited,seed,SCOPE,tail0))
        metadata_bytes=sum(len(git(new,'show',final+':'+p)) for p in ['genesis.json','events/000001.json','events/000002.json'])
        print(json.dumps({'status':'PASS','events':2,'negative_cases':10,'original_survives_runner_loss':True,
                          'candidate_survives_runner_loss':True,'restored_receipt_exact':True,'metadata_bytes':metadata_bytes,
                          'bootstrap_mode':'archive_seed_parent' if anchored else 'parentless', 'publication_authorized':False},sort_keys=True))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for arg in ('manifest','snapshot','previous'): p.add_argument('--'+arg,type=Path,required=True)
    p.add_argument('--anchored', action='store_true')
    a=p.parse_args(); run(a.manifest,a.snapshot,a.previous,anchored=a.anchored)
