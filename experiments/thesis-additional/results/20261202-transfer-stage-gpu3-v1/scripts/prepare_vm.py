#!/usr/bin/env python3
import json,pathlib,subprocess,sys,time,os
from record import ROOT,run
REPO=pathlib.Path('/home/ubuntu/taeuk/.worktrees/thesis-20261130');NS='vmweave-test-a';NAME='comm-1201-p-a';GPU='GPU-1b4de6a0-88ae-4004-98b9-035906a2473f';BASE=pathlib.Path('/dev/shm/vmweave-call-transfer-20261201');PRIVATE=pathlib.Path('/home/ubuntu/taeuk/thesis-experiments-private/20261201-call-transfer-gpu3-v1');LABEL={'vmweave.io/experiment':'comm-20261201-gpu3-v1'}
def k(*a,obj=None):
 r=subprocess.run(['kubectl','--request-timeout=20s',*a],input=json.dumps(obj) if obj is not None else None,text=True,capture_output=True)
 if r.returncode:raise RuntimeError(r.stderr)
 return json.loads(r.stdout) if r.stdout.strip().startswith('{') else r.stdout

def create(kind,name,spec,api='v1',cluster=False):
 meta={'name':name,'labels':LABEL}
 if not cluster:meta['namespace']=NS
 ob={'apiVersion':api,'kind':kind,'metadata':meta,'spec':spec}
 (ROOT/'build'/(name+'-'+kind+'.json')).write_text(json.dumps(ob,indent=2))
 d=k('create','-f','-','-o','json',obj=ob)
 with (ROOT/'build/owned.jsonl').open('a') as f:f.write(json.dumps({'kind':kind,'name':name,'namespace':None if cluster else NS,'uid':d['metadata']['uid']})+'\n')
 return d

def ref(x):return {k:x['metadata'][k] for k in ['name','uid']}
