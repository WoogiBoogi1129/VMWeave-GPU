import pathlib,json,itertools,csv
R=pathlib.Path(__file__).resolve().parents[1];p=json.loads((R/'protocol.json').read_text());rows=[]
def add(experiment,cell,expected,reason=None):
 f=R/'raw'/cell/'result.json';status='unperformed';valid=None
 if f.exists():
  x=json.loads(f.read_text());valid=x.get('valid',x.get('complete'));status='valid' if valid else 'invalid_or_unreviewed'
 rows.append({'experiment':experiment,'cell':cell,'in_frozen_scope':expected,'status':status,'valid':valid,'result_file':str(f.relative_to(R)) if f.exists() else None,'reason':reason if not f.exists() else None})
for b,g,w in itertools.product(range(10),['N','F-SHM','P0'],['nw','lu','srad','sc']):add('E1',f'main-E1-b{b:02d}-{g}-{w}',True)
for b,g,k in itertools.product(range(10),['P0','P1'],[1,10,100,1000]):add('E5b',f'main-E5b-b{b:02d}-{g}-K{k}',True)
for b,g in itertools.product(range(10),['N','F-SHM','P0']):
 f=R/'raw'/f'main-E2-b{b:02d}-{g}'/'result.json';x=json.loads(f.read_text()) if f.exists() else None
 for load in [0.5,2.0]:
  c=next((c for c in x['cells'] if c['load_rps']==load),None) if x else None;rows.append({'experiment':'E2','cell':f'main-E2-b{b:02d}-{g}-load{load}','in_frozen_scope':g in p['phase1']['E2']['groups'],'status':('valid' if c['valid_accuracy'] else 'invalid') if c else 'unperformed','valid':c['valid_accuracy'] if c else None,'result_file':str(f.relative_to(R)) if f.exists() else None,'reason':None if c else ('model/service qualification blocked' if g not in p['phase1']['E2']['groups'] else 'missing frozen cell')})
for b,q in itertools.product(range(5),[1024,4096]):add('E3',f'main-E3-single-b{b:02d}-{q}',True)
for b,(a,bq) in itertools.product(range(5),[(1024,4096),(4096,1024)]):add('E3',f'main-E3-pair-b{b:02d}-A{a}-B{bq}',True)
for b in range(10):
 mode='active' if b%2 else 'normal';d=R/'raw'/f'main-E5a-{mode}-b{b:02d}';f=d/'reclaim/result.json' if mode=='active' else d/'result.json';follow=R/'raw'/f'main-followup-b{b+1}.json';ok=f.exists() and json.loads(f.read_text()).get('complete',False) and follow.exists() and json.loads(follow.read_text()).get('passed',False);rows.append({'experiment':'E5a','cell':d.name,'in_frozen_scope':True,'status':'valid' if ok else ('incomplete' if d.exists() else 'unperformed'),'valid':ok,'result_file':str(f.relative_to(R)) if f.exists() else None})
for b,g,k,c in itertools.product(range(5),['P0','F-SHM'],['compute','H2D','D2H'],['A','B','AB']):add('E4',f'main-E4-b{b:02d}-{g}-{k}-{c}',p['E4'].get('frozen',False) and g in p['E4'].get('groups',[]),'pair qualification unavailable' if g not in p['E4'].get('groups',[]) else None)
(R/'analysis/cell-inventory.json').write_text(json.dumps(rows,indent=2));fields=list(dict.fromkeys(k for r in rows for k in r));f=(R/'analysis/cell-inventory.csv').open('w',newline='');w=csv.DictWriter(f,fields);w.writeheader();w.writerows(rows);f.close();counts={}
for x in rows:counts.setdefault(x['experiment'],{});counts[x['experiment']][x['status']]=counts[x['experiment']].get(x['status'],0)+1
(R/'analysis/cell-counts.json').write_text(json.dumps(counts,indent=2));print(json.dumps(counts,indent=2))
