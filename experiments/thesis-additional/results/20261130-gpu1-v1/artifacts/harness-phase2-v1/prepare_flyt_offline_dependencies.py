"""Extract host-side cached Jammy dependencies without changing source images."""
import pathlib,subprocess,json,hashlib,shutil
from record import ROOT,run
source='localhost/flyt-threeway-server:20261025';out=ROOT/'build/flyt-offline-deps';out.mkdir()
script=r'''set -eu
mkdir -p /out/usr/sbin /out/usr/lib/x86_64-linux-gnu /out/etc
cp -L /usr/sbin/rpcbind /out/usr/sbin/rpcbind
for lib in $(ldd /usr/sbin/rpcbind /usr/lib/x86_64-linux-gnu/libelf.so.1 | awk '$2 == "=>" && $3 ~ /^\// {print $3}' | sort -u); do
 case "$lib" in */libc.so.6|*/libm.so.6|*/libpthread.so.0|*/libdl.so.2) continue;; esac
 cp -L "$lib" /out/usr/lib/x86_64-linux-gnu/
done
cp -L /usr/lib/x86_64-linux-gnu/libelf.so.1 /out/usr/lib/x86_64-linux-gnu/libelf.so.1
for f in netconfig services protocols rpc; do if test -f /etc/$f; then cp /etc/$f /out/etc/$f; fi; done
dpkg-query -W rpcbind libelf1 libtirpc3 libtirpc-common libwrap0 > /out/package-versions.txt
'''
p,rc=run('extract-FLYT-offline-dependencies',['podman','run','--rm','--network','none','--entrypoint','sh','-v',str(out)+':/out',source,'-ec',script],timeout=120);assert rc==0
metadata={'source_local_image':source,'image_inspection':json.loads(subprocess.check_output(['podman','image','inspect',source],text=True))[0]['Id'],'source_extraction_run':p.name,'purpose':'E4 preparation only; replace network apt installation using cached Jammy rpcbind/libelf dependencies. No source image modification and no old experiment performance data reused.','files':{str(p.relative_to(out)):hashlib.sha256(p.read_bytes()).hexdigest() for p in out.rglob('*') if p.is_file()}}
(ROOT/'artifacts/flyt-offline-dependencies.json').write_text(json.dumps(metadata,indent=2))
for runtime in ['/tmp/vmweave-thesis-20261130/flyt-runtime','/tmp/vmweave-thesis-20261130/flyt-pair-b-runtime']:shutil.copytree(out,pathlib.Path(runtime)/'offline-deps')
print('Cached dependency files',len(metadata['files']))
