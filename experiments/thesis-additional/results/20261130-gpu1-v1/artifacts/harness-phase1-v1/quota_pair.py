import pathlib,json,time,threading
from record import ROOT
from quota_session import Session,M

def pair(ca,cb,out):
 out=pathlib.Path(out);out.mkdir();a=Session(ca,out/'pressure-A');b=Session(cb,out/'protected-B');stop=threading.Event();results=[];errors=[]
 b.cmd('load','load');b.cmd('alloc '+str(64*M)+' 1','persistent_working_buffer');
 def check_b():
  while not stop.is_set():
   try:
    r=b.cmd('check','concurrent_check',observe=False);results.append(r)
   except Exception as e:errors.append(str(e));break
   stop.wait(.2)
 t=threading.Thread(target=check_b);t.start();a_ok=False
 try:
  time.sleep(2);a_ok=a.boundary();time.sleep(2)
 finally:
  stop.set();t.join(timeout=80);a.finish();b.cmd('check','after_A_clear');b.cmd('clear','clear');b.finish()
 result={'A_boundary_passed':a_ok,'B_checks':len(results),'B_errors':errors,'B_all_correct':bool(results) and not errors and all(x['rc']==0 and x['verify_rc']==0 and x['info_rc']==0 for x in results),'B_working_buffer_bytes':64*M,'B_check_sleep_s':.2,'B_timing_note':'Actual intervals include response time; use host start/end timestamps.'};(out/'validation.json').write_text(json.dumps(result,indent=2));print(json.dumps(result),flush=True);return result
if __name__=='__main__':
 ca=json.loads((ROOT/'build/connection-thesis-1130-q-a.json').read_text());cb=json.loads((ROOT/'build/connection-thesis-1130-q-b.json').read_text());pair(ca,cb,ROOT/'raw/qualification-E3-pair-A1024-B4096')
