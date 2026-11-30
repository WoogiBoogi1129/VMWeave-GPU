import json,subprocess
from record import ROOT
c=json.loads((ROOT/'build/flyt-state.json').read_text())
a=subprocess.Popen(['tar','-C',str(ROOT/'build'),'-cf','-','service-extra','model-store'],stdout=subprocess.PIPE);b=subprocess.run(c['ssh']+['sudo tar -C /opt/thesis-campaign/build -xf -'],stdin=a.stdout);a.stdout.close();assert a.wait()==0 and b.returncode==0
subprocess.run(c['ssh']+['/opt/thesis-campaign/build/service-extra/java-portable/bin/java -version'],check=True)
# Weights now reside in the model archive; all qualification output was copied to host.
subprocess.run(c['ssh']+['sudo rm -rf /opt/thesis-campaign/build/model-cache; sudo fstrim -v /'],check=True)
