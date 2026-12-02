"""Reset only this campaign VM's idle manager; original allocator never reuses offsets."""
import subprocess,time,json

def reset(c,out):
 out.mkdir(parents=True,exist_ok=True)
 command=c['ssh']+['sudo sh -c '\
  "\"pids=\\$(pgrep -f '^/tmp/flyt-test/flyt-client-manager$' || true); "\
  "test -z \\\"\\$pids\\\" || kill \\$pids; sleep 1; "\
  "nohup env RUST_LOG=debug /tmp/flyt-test/flyt-client-manager > /tmp/flyt-test/manager.log 2>&1 < /dev/null &\""]
 p=subprocess.run(command,capture_output=True,text=True,timeout=20)
 (out/'manager-reset.json').write_text(json.dumps({'command':command,'returncode':p.returncode,'stdout':p.stdout,'stderr':p.stderr,'reason':'Original atomic SHM offset only increments, never freed; reset idle manager before each client to use offset zero. No binary/config modification.'},indent=2))
 p.check_returncode();time.sleep(2)
