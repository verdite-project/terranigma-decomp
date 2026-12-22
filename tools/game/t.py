import cops,sys
from collections import Counter
amb=0
for n in range(240):
    h=cops.R[cops.T+2*n]|cops.R[cops.T+2*n+1]<<8
    if h==0xFFFF: print("%02X -"%n); continue
    c,k,b=cops.walk(h)
    ds=sorted(set(x[1] for x in c))
    print("%02X %04X %s %s %s"%(n,h,ds,sorted(set(x[1] for x in k)),sorted(b)[:3]) , "" if len(ds)==1 else "  <<<")
