from record import ROOT
s=(ROOT/'build/guest0514/guest_broker.py').read_text()
anchor='                data = self.receive(conn, count, deadline)'
assert s.count(anchor)==1
s=s.replace(anchor,anchor+'\n                trace_start=time.monotonic_ns()')
anchor='                conn.sendall(RESPONSE.pack(MAGIC, rc, len(out)) + out)'
assert s.count(anchor)==1
s=s.replace(anchor,anchor+'\n                trace_end=time.monotonic_ns()\n                with open("/tmp/cnn-wire-profile.bin","ab") as diag:\n                    diag.write(struct.pack("<QQIIQ",trace_start,trace_end,api,rc,count))')
(ROOT/'build/broker-diagnostic.py').write_text(s)
