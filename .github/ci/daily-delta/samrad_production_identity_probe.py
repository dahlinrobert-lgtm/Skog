"""One-shot candidate: GitHub production job metadata GETs only; no ref writes.
Owner readback must separately establish current rule bypass lists and exact heads.
"""
import json
from datetime import datetime
import os
import urllib.error
import urllib.request

REPO = 'dahlinrobert-lgtm/Skog'
BASE = 'https://api.github.com/repos/' + REPO
PROFILES = (
    (30519055, 'Protect-samrad-monitor-history', 'samrad-monitor-history',
     'c317e0c953b3cc877ea6b668e19b912c1d47a4bb', 'RRS_lACqUmVwb3NpdG9yec5VVOumzgHRrw8', '2026-12-25T21:38:50.256+01:00'),
    (30531172, 'Protect-samrad-monitor-journal', 'samrad-monitor-journal',
     'af534de49456f61d1c275e5c301254054bdbbfe7', 'RRS_lACqUmVwb3NpdG9yec5VVOumzgHR3mQ', '2026-12-26T02:01:31.372+01:00'),
)
RULE_TYPES = {'deletion', 'non_fast_forward'}
MAX_BODY = 128 * 1024


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def require(ok):
    if not ok:
        raise ValueError('metadata mismatch')


def inspect(profile, rule, branch, effective):
    ident, name, ref, head, node, revision = profile
    expected = {'id':ident,'name':name,'target':'branch','source_type':'Repository','source':REPO,
                'enforcement':'active','conditions':{'ref_name':{'include':['refs/heads/'+ref],'exclude':[]}},
                'current_user_can_bypass':'never','node_id':node}
    def instant(value):
        require(isinstance(value,str))
        t=datetime.fromisoformat(value.replace('Z','+00:00'))
        require(t.tzinfo is not None)
        return t
    require(isinstance(rule,dict) and instant(rule.get('updated_at'))==instant(revision))
    require(isinstance(rule, dict) and all(key in rule and type(rule[key]) is type(value) and rule[key]==value
                                          for key,value in expected.items()))
    require('bypass_actors' not in rule or rule['bypass_actors']==[])
    types=rule.get('rules')
    require(isinstance(types,list) and len(types)==2 and all(isinstance(x,dict) and set(x)=={'type'} for x in types)
            and {x['type'] for x in types}==RULE_TYPES)
    require(isinstance(branch,dict) and branch.get('name')==ref and branch.get('commit',{}).get('sha')==head)
    require(isinstance(effective,list) and len(effective)==2 and all(isinstance(x,dict) and x.get('ruleset_id')==ident for x in effective)
            and {x.get('type') for x in effective}==RULE_TYPES)
    return {'ref':ref,'rule_id':ident,'exact_head':head,'shape_match':True,'effective_rule_match':True,
            'runtime_bypass_visibility':'present_empty' if 'bypass_actors' in rule else 'missing_unknown',
            'runtime_identity_bypass':'never','write_permission_proven':False,'publication_authorized':False}


def get(path, token):
    url=BASE+path
    req=urllib.request.Request(url,method='GET',headers={'Authorization':'Bearer '+token,
        'Accept':'application/vnd.github+json','X-GitHub-Api-Version':'2022-11-28','User-Agent':'Skogssikt-Samrad-identity-probe'})
    with urllib.request.build_opener(NoRedirect).open(req,timeout=10) as response:
        require(response.status==200 and response.geturl()==url)
        body=response.read(MAX_BODY+1)
    require(0<len(body)<=MAX_BODY)
    return json.loads(body)


def main():
    expected={'GITHUB_REPOSITORY':REPO,'GITHUB_REF':'refs/heads/main','GITHUB_EVENT_NAME':'workflow_dispatch',
              'GITHUB_RUN_ATTEMPT':'1','GITHUB_ACTOR':'dahlinrobert-lgtm','GITHUB_TRIGGERING_ACTOR':'dahlinrobert-lgtm',
              'CONFIRMATION':'SAMRAD-PRODUCTION-IDENTITY-ONCE'}
    require(all(os.environ.get(k)==v for k,v in expected.items()))
    token=os.environ.pop('SAMRAD_JOB_TOKEN','')
    require(bool(token))
    results=[]
    for profile in PROFILES:
        ident,_,ref,*_=profile
        stage='ruleset'
        try:
            rule=get('/rulesets/'+str(ident),token)
            stage='branch'; branch=get('/branches/'+ref,token)
            stage='effective'; effective=get('/rules/branches/'+ref,token)
            stage='compare'; results.append(inspect(profile,rule,branch,effective))
        except urllib.error.HTTPError as error:
            print(json.dumps({'status':'HOLD','ref':ref,'stage':stage,'http_status':error.code,'publication_authorized':False}))
            return 1
        except (ValueError,TypeError,KeyError,AttributeError,OSError) as error:
            print(json.dumps({'status':'HOLD','ref':ref,'stage':stage,'error_type':type(error).__name__,'publication_authorized':False}))
            return 1
    print(json.dumps({'status':'runtime_metadata_match_only','results':results,'write_permission_proven':False,
                      'publication_authorized':False,'github_get_requests':6},sort_keys=True))
    return 0


if __name__=='__main__':
    raise SystemExit(main())
