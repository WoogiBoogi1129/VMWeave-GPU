import subprocess,json
from record import ROOT
c=json.loads((ROOT/'build/connection.json').read_text())
a=subprocess.Popen(['tar','-C',str(ROOT/'build'),'-cf','-','service-extra','model-store'],stdout=subprocess.PIPE)
b=subprocess.run(c['ssh']+['sudo tar -C /opt/thesis-campaign/build -xf -'],stdin=a.stdout);a.stdout.close();assert a.wait()==0 and b.returncode==0
subprocess.run(c['ssh']+['/opt/thesis-campaign/build/service-extra/java/bin/java -version'],check=True)
