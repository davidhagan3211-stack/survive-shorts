"""Is the narrator above the effects? python3 mix_test.py DIR VOICE old|vf   DIR: film/timeline.json, work/ (audio.py fetch), VOICE/vo.mp3 + words.json
Measures voice minus effects (dB, 250-4000 Hz) per spoken word, before the final gain. Run by c2-mix-test.yml."""
import sys,json,subprocess,io,contextlib,os
import numpy as np
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));import audio
M,ep,mode=sys.argv[1:4];T=json.load(open(M+"/film/timeline.json"));W=json.load(open(f"{M}/{ep}/words.json"));W=[w for w in W if w["e"]<T["end"]-.2]
if mode!="old": T["voice_first"]=[2.0,1.3]
if mode=="static": T["static"]=True
O=f"{M}/out_{ep}_{mode}";os.makedirs(O,exist_ok=True)
g=lambda p:np.frombuffer(subprocess.run(["ffmpeg","-v","error","-i",p,"-ac","1","-ar","16000","-f","f32le","-"],capture_output=True).stdout,np.float32)
f=np.arange(513)*16000/1024;b=(f>250)&(f<4000)
spec=lambda x:np.array([(abs(np.fft.rfft(x[i:i+1024]*np.hanning(1024)))[b]**2).sum() for i in range(0,len(x)-1024,256)])
json.dump(T,open(O+"/timeline.json","w"));real=subprocess.run;cap=[]
def spy(a,*k,**q):
    if "-filter_complex" in a: cap.append(list(a))
    return real(a,*k,**q)
audio.subprocess.run=spy;audio.mix(f"{M}/{ep}",M+"/work",O);audio.subprocess.run=real
c=cap[0];i=c.index("-filter_complex")+1;fc=c[i];head,last=fc.rsplit(";",1);labs=last[:last.index("amix")];L=labs.replace("]","]|").split("|")[:-1]
# separate the voice from the effects before the final gain
def stem(keep):
    drop=[x for x in L if x not in keep];n=head+";"+"".join(keep)+f"amix=inputs={len(keep)}:normalize=0,atrim=0:{T['end']}[a]"+"".join(f";{x}anullsink" for x in drop)
    p=O+"/stem.wav";a=list(c);a[i]=n;a[-1]=p;real(a,check=True);return g(p)
v,x=spec(stem(L[:1])),spec(stem(L[1:]));o=[]
for w in W:
    s,e=int(w["s"]*62.5),int(w["e"]*62.5)+1
    if e<len(v): o.append((round(float(10*np.log10(v[s:e].sum()/(x[s:e].sum()+1e-9))),1),w["w"],round(w["s"],1)))
l=real(["ffmpeg","-hide_banner","-i",O+"/audio.wav","-af","ebur128=peak=true","-f","null","-"],capture_output=True,text=True).stderr[-500:]
q=[z[0] for z in o];print(ep,mode,"words",len(o),"median",round(float(np.median(q)),1),"p10",round(float(np.percentile(q,10)),1),"below3dB",sum(z<3 for z in q),sorted(z for z in o if z[0]<3)[:6]," ".join(z.strip() for z in l.split("\n") if any(k in z for k in("I:","LRA:","Peak:"))))
if mode=="vf" and sum(z<3 for z in q)>len(q)*0.03: sys.exit("too many words under the effects")
