from common import *

def run():
    rows=[]
    summary=defaultdict(list)
    for r in read('matrix'):
        y=r['y']
        F=y.count(0)
        P=sum(y)
        assert len(y)==len(r['X'])==40 and F and P
        stats=[]
        for column in zip(*r['X']):
            ef=sum(a=='1' and not b for a,b in zip(column,y))
            stats.append(scores(ef,column.count('1')-ef,F,P))
        for m in ('O','T','SB'):
            raw=[t[m] for t in stats]
            s=[max(0,x) for x in raw]
            levels=sorted(set(s),reverse=True)
            # Last matching index within the tolerance of the Java evaluator.
            ranks=[max(j+1 for j,v in enumerate(levels) if abs(v-a)<1e-15) for a in s]
            i=r['lines'].index(r['fault'])
            rank=ranks[i]
            above=sum(a<rank for a in ranks)
            ties=ranks.count(rank)
            we=above+(ties-1)/2
            key=(r['group'],r['mode'],m)
            rows.append([*key,r['name'],F,P,r['fault'],rank,above,ties,we,mid(s,s[i])-1,mid(raw,raw[i])-1])
            summary[key].append((rank,we))
    assert len(rows)==132
    write('slice','group mode metric name F P fault rank above tied we exactWE formulaWE',rows)
    write('slice_summary','group mode metric first five we',
          [[*k,sum(x==1 for x,w in v),sum(x<=5 for x,w in v),mean(w for x,w in v)] for k,v in summary.items()])
