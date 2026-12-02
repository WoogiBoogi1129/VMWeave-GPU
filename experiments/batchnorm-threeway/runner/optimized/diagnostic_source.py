"""Create a qualification-only broker which emits numeric opcodes at the local socket."""
from pathlib import Path
from record import ROOT

original=(ROOT/'build/guest0514/guest_broker.py').read_text()
anchor='                data = self.receive(conn, count, deadline)'
assert original.count(anchor)==1
observations='''
                if api in (BULK_COPY, 0x1012) and len(data)>=48:
                    kind, reserved, dh, do, sh, so, size=struct.unpack_from('<IIQQQQQ',data)
                    print('BNPATH',time.monotonic_ns(),api,kind,size,flush=True)
                elif api==0x2035 and len(data)>=8:
                    print('BNPATH',time.monotonic_ns(),api,0,struct.unpack_from('<I',data,4)[0],flush=True)
                elif api in (0x2033,0x2034,0x2020,0x2044):
                    print('BNPATH',time.monotonic_ns(),api,0,1,flush=True)
'''
(ROOT/'build/broker-diagnostic.py').write_text(original.replace(anchor,anchor+observations))
