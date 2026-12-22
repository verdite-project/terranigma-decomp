import cops
ex={}
for l in open('build/emu/coverage/merged.cov.tsv'):
    if l[0]!='#':
        t=l.split('\t'); ex[int(t[0],16)]=(int(t[1]),t[2],t[3])
S={}
for a,(c,b,f) in ex.items():
    if b.startswith('02') and '|' not in b: S.setdefault(int(b[2:4],16),[]).append(a)
ok=bad=0
for n,l in sorted(S.items()):
    h=cops.R[cops.T+2*n]|cops.R[cops.T+2*n+1]<<8
    c,k,b=cops.walk(h); ds=sorted({x[1] for x in c if x[1]>=0})
    m=[]
    for a in l:
        r=[d for d in range(0,24) if a+2+d in ex]
        m.append(r[0] if r else None)
    L=max(ds) if ds else None
    good=sum(1 for a in l if L is not None and a+2+L in ex); ok+=good; 
    if good!=len(l): print("%02X n=%d walk=%s codes=%s first-executed-after=%s"%(n,len(l),ds,[x[1] for x in k],sorted(set(map(str,m)))))
print("confirmed",ok,"of",sum(map(len,S.values())))
