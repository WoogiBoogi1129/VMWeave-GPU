from pathlib import Path
import hashlib,json,difflib
ROOT=Path(__file__).resolve().parents[1]
src=Path('/home/ubuntu/taeuk/.worktrees/thesis-20261130/runtime/shm/control/guest_broker.py')
s=src.read_text();original=s
s=s.replace('import queue\n','import queue\nimport json\n')
# Keep all collection in memory until the client disconnects. Same guest CLOCK_MONOTONIC.
methods='''
    def diag_begin(self, api, data):
        self.diag_current = None
        if api not in (0x1012, BULK_COPY): return
        received = time.monotonic_ns()
        direction = struct.unpack_from('<I', data)[0]
        size = struct.unpack_from('<Q', data, 40)[0]
        row = dict(index=len(self.diag_rows), direction=direction, bytes=size,
                   received_ns=received, native_start_ns=0, native_end_ns=0,
                   ready_ns=0, rc=None)
        self.diag_rows.append(row); self.diag_current=row

    def diag_ready(self, rc):
        if self.diag_current is not None:
            self.diag_current['ready_ns']=time.monotonic_ns()
            self.diag_current['rc']=rc
            self.diag_current=None

    def diag_call(self, *args):
        row=self.diag_current
        if row is not None: row['native_start_ns']=time.monotonic_ns()
        rc=self.diag_original_call(*args)
        if row is not None: row['native_end_ns']=time.monotonic_ns()
        return rc

    def diag_flush(self):
        if self.diag_rows:
            path='/tmp/vmw-stage-broker-%d-%d.json' % (os.getpid(),time.monotonic_ns())
            with open(path,'w') as f: json.dump(self.diag_rows,f)
        self.diag_rows=[];self.diag_current=None

'''
s=s.replace('    def serve(self, conn):\n',methods+'    def serve(self, conn):\n')
s=s.replace('        arena = None\n        try:\n','        arena = None\n        self.diag_rows=[];self.diag_current=None\n        if not hasattr(self,"diag_original_call"):\n            self.diag_original_call=self.call;self.call=self.diag_call\n        try:\n')
s=s.replace('                data = self.receive(conn, count, deadline)\n','                data = self.receive(conn, count, deadline)\n                self.diag_begin(api, data)\n')
s=s.replace('                    conn.sendall(RESPONSE.pack(MAGIC, rc, produced))\n','                    self.diag_ready(rc)\n                    conn.sendall(RESPONSE.pack(MAGIC, rc, produced))\n')
s=s.replace('                conn.sendall(RESPONSE.pack(MAGIC, rc, len(out)) + out)\n','                self.diag_ready(rc)\n                conn.sendall(RESPONSE.pack(MAGIC, rc, len(out)) + out)\n')
needle='        finally:\n            try:\n                if opened:'
assert needle in s
s=s.replace(needle,'        finally:\n            self.diag_current=None\n            self.diag_flush()\n            try:\n                if opened:')
old_serve=original[original.index('    def serve(self, conn):'):original.index('\n\ndef main():')].replace('    def serve(self, conn):','    def serve_original(self, conn):',1)
dispatch='''    def serve(self, conn):
        if not Path('/tmp/vmw-stage-enabled').exists():
            return self.serve_original(conn)
        try:
            return self.serve_profile(conn)
        finally:
            if hasattr(self, 'diag_original_call'):
                self.call=self.diag_original_call
                del self.diag_original_call

'''
s=s.replace('    def serve(self, conn):',old_serve+'\n'+dispatch+'    def serve_profile(self, conn):',1)
compile(s,'profile-broker','exec')
(ROOT/'build/guest_broker.original.py').write_text(original)
(ROOT/'build/guest_broker.profile.py').write_text(s)
(ROOT/'artifacts/broker-profile.patch').write_text(''.join(difflib.unified_diff(original.splitlines(True),s.splitlines(True),fromfile='original',tofile='profile')))
print('Generated explicit broker instrumentation; original source preserved')
