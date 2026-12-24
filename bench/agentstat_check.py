import json,os,sys,collections as c
T=[c.defaultdict(lambda:[0,0]) for _ in range(4)]; seen={}; files=bad=0
def walk(p):
    if os.path.isfile(p): yield p; return
    for e in sorted(os.scandir(p),key=lambda e:e.name.encode()):
        if e.is_dir(follow_symlinks=False) or (e.is_file(follow_symlinks=False) and e.name.endswith('.jsonl')): yield from walk(e.path)
for f in walk(sys.argv[1]):
    files+=1
    for l in open(f,'rb').read().split(b'\n'):
        if not l: continue
        try: d=json.loads(l)
        except ValueError: bad+=1; continue
        m=d.get('message'); k=d.get('type')
        if k not in('assistant','user') or not isinstance(m,dict) or not isinstance(m.get('content'),list): continue
        for b in m['content']:
            if not isinstance(b,dict): continue
            if k=='assistant' and b.get('type')=='tool_use' and b['id'] not in seen:
                keys=[(0,b['name']),(2,d.get('cwd','unknown')),(3,d.get('timestamp','unknown')[:10])]
                if b['name']=='Skill': keys.append((1,b['input'].get('skill','unknown')))
                seen[b['id']]=[keys,False]
                for t,n in keys: T[t][n][0]+=1
            if k=='user' and b.get('type')=='tool_result' and b.get('is_error') and b['tool_use_id'] in seen and not seen[b['tool_use_id']][1]:
                seen[b['tool_use_id']][1]=True
                for t,n in seen[b['tool_use_id']][0]: T[t][n][1]+=1
print(f"{files} files, {sum(v[0] for v in T[0].values())} tool calls, {sum(v[1] for v in T[0].values())} errors, {bad} unreadable lines")
for n,t in zip(('TOOLS','SKILLS','PROJECTS','DAYS'),T):
    print(f"\n{n} ({len(t)} of {len(t)})\n     calls    errors")
    for k,v in sorted(t.items(),key=lambda x:(-x[1][0],x[0].encode())): print(f"{v[0]:10}{v[1]:10}  {k}")
