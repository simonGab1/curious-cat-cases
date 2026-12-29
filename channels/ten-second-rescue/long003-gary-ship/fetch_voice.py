import json,sys,subprocess,re
t=open(sys.argv[1]).read(); j=json.loads(t[t.index('{'):]) if not t.lstrip().startswith('[') else json.loads(''.join(x.get('text','') for x in json.loads(t)))
S=json.load(open('script.json')); key=lambda s:re.sub(r'[^a-z]','',re.sub(r'\[[^\]]*\]','',s).lower())
want={key(p['setup']+p['timer']+p['reveal']+p['bridge']):f"p{p['n']:02d}" for p in S['puzzles']}; want[key(S['outro'])]='outro'; want[key(S['puzzles'][0]['reveal']+S['puzzles'][0]['bridge'])]='p01'
for m in j['media']:
    n=want.get(key(m['prompt'])); 
    if not n: print('NO MATCH',m['prompt'][:60]); continue
    subprocess.run(['curl','-sSf','-m','90','-o',f'voice/{n}.mp3',m['url']],check=True)
    w=[(x['text'],x['start'],x['end']) for x in m['words']]; out=[]; tag=False
    for a,b,c in w:                      # drop the [direction] words
        if a.startswith('['): tag=True
        if not tag: out.append((a,b,c))
        if a.endswith(']'): tag=False
    json.dump(out,open(f'voice/{n}.json','w')); print(n,len(out),'words',round(m['duration_secs'],1),'s')
