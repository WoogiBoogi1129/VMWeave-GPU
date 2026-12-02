"""Diagnostic syscall waits only: never mix into benchmark performance tables."""
import json,csv,statistics
from pathlib import Path
r=Path(__file__).resolve().parents[1];d=json.loads((r/'analysis/path-verification.json').read_text());rows=[]
for x in d['rows']:
 a=x['guest_socket_recv_wait_us']
 if not a:continue
 rows.append({'condition':x['cell'],'group':x['group'],'kind':x['kind'],'size_or_K':x['size_or_K'],'recvfrom_calls':len(a),'median_guest_recvfrom_duration_us':statistics.median(a),'mean_guest_recvfrom_duration_us':statistics.mean(a),'min_us':min(a),'max_us':max(a),'scope':'Guest strace -T syscall interval; includes downstream response wait and tracing overhead, not isolated Guest-Broker transfer or Worker copy; excluded from pilot/main performance tables'})
with (r/'analysis/diagnostic-guest-socket.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
print('diagnostic rows',len(rows))
