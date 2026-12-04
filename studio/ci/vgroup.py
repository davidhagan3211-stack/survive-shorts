# Group validator FAIL runs by kind + beat (one line each): python3 studio/ci/vgroup.py validation.json board.json
import json,re,sys
v=json.load(open(sys.argv[1])); b=json.load(open(sys.argv[2]))
print(v['summary'])
bt=[(round(x['t'][0]*30)+1,i) for i,x in enumerate(b['beats'])]
def beat(f): return max([i for f0,i in bt if f0<=f] or [0])
g={}
for x in v['runs']:
    if x['sev']!='FAIL': continue
    key=(x['kind'],beat(x['frames'][0]), re.sub(r'-?\d+(\.\d+)?','#',x['first'])[:64])
    g.setdefault(key,[]).append(x['frames'])
for (k,bi,msg),fr in sorted(g.items()): print(f"  {k:10s} beat {bi:2d} f{fr[0][0]}-{fr[-1][1]} x{len(fr)}: {msg}")
