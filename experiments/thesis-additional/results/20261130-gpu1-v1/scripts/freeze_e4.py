"""Freeze E4 only after actual pair accuracy and GPU window qualification."""
import json,pathlib,sys,datetime,hashlib,shutil
from record import ROOT
groups=sys.argv[1:];assert groups and set(groups)<=set(['P0','F-SHM'])
assert not list((ROOT/'raw').glob('main-E4-b*'))
proof={}
for group in groups:
 files=sorted((ROOT/'raw').glob('qualification-E4-b00-'+group+'-*/result.json'));assert len(files)==9
 records=[json.loads(f.read_text()) for f in files];assert all(x['valid'] for x in records)
 assert all(x['gpu_clock_overlap_s']>0 for x in records if x['configuration']=='AB')
 proof[group]=[str(f.relative_to(ROOT)) for f in files]
p=json.loads((ROOT/'protocol.json').read_text());assert p['frozen'];p['version']='phase2-v1';now=datetime.datetime.now(datetime.timezone.utc).isoformat()
p['E4']={'frozen':True,'frozen_utc':now,'groups':groups,'excluded_groups':[g for g in ['P0','F-SHM'] if g not in groups],'blocks':5,'planned_cells':len(groups)*3*3*5,'qualification':proof,'loads':['compute','H2D','D2H'],'configurations':['A','B','AB'],'solo_definition':'Both VMs/backends exist; only selected A or B probe active in solo trial, then both probes active in AB. A fresh process per trial; same pair retained within block.','workload_order':'compute,H2D,D2H; A/B solo order and group order reversed in odd blocks; AB last','compute':'4096x4096 FP32 dense SGEMM with exact analytical CPU reference, full output check, CUBLAS_DEFAULT_MATH','transfer':'64MiB pageable host buffer; H2D and D2H separately, full byte comparison; synchronized every operation','warmup':'at least10 operations and2 seconds per process; excluded','measurement_s':10,'timer':'CLOCK_MONOTONIC continuous synchronized operation loop; at least10s, full last operation included; excludes boundary timestamp kernels, output copy/check','GPU_overlap':'same-device %globaltimer boundary kernels, host received intervals, NVML1s and pmon1s; overlapping work brackets include RPC/scheduling gaps and do not establish simultaneous hardware residency','independent_unit':'fresh pair of VMI/Workers or F backend Pods per block, same pair serves three loads and A/B/AB','quota_mib_each':8192,'P_compute_setting':50,'F_requested_SM_each':94,'policies_not_equivalent':True,'no_memory_pressure_condition':True,'failure_policy':p['failure_policy'],'probe_sha256':hashlib.sha256((ROOT/'build/guest/interference-probe').read_bytes()).hexdigest()}
snapshot=ROOT/'artifacts/harness-phase2-v1';snapshot.mkdir()
for f in (ROOT/'scripts').iterdir():
 if f.is_file():shutil.copy2(f,snapshot/f.name)
p['E4']['harness_snapshot']='artifacts/harness-phase2-v1';p['history'].append({'at':now,'change':'E4 separately frozen after actual qualified pair runs; phase1 protocol and archived harness unchanged.'})
(ROOT/'protocol.json').write_text(json.dumps(p,indent=2));shutil.copy2(ROOT/'protocol.json',ROOT/'artifacts/protocol-phase2-v1.json');print('E4 FROZEN',groups)
