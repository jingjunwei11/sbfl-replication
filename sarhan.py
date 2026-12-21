from common import *

def measure(F,P,hits,dist):
    out=[]
    for m in ['T','O','SB']:
        top=max(scores(a,b,F,P)[m] for _,a,b in hits)
        c=Counter()
        for a,b,n in dist:
            c[scores(a,b,F,P)[m]]+=n
        rank=sum(n for x,n in c.items() if x>top)+(c[top]+1)/2
        out.append(rank)
    return out

def run():
    # Table I, Chart 6. One counter pair per method. F=2 and P=1880.
    ef=[1,1,1,1,2,1,1,2,2,2,2,2,2,2,1,1,1,2,1,2,2,1,1,1,1,1]
    ep=[121,121,147,221,683,47,54,522,522,522,237,240,429,259,47,78,78,429,21,25,221,0,65,65,0,0]
    methods=[scores(a,b,2,1880) for a,b in zip(ef,ep)]
    write('chart','method ef ep tarantula rankT sb rankSB',
          [[i+1,ef[i],ep[i],s['T'],mid([a['T'] for a in methods],s['T']),s['SB'],mid([a['SB'] for a in methods],s['SB'])] for i,s in enumerate(methods)])
    rows=[]
    for key,(F,P,hits,dist) in read('defects').items():
        rows.append([key,F,P,len(hits),sum(r[2] for r in dist),*measure(F,P,hits,dist)])
    write('defects','version F P targets candidates T O SB',rows)
    calls=[]
    for key,graph in read('graphs').items():
        P=len(set(t for ps,fs,b in graph for t in ps))
        F=len(set(t for ps,fs,b in graph for t in fs))
        entries=[[len(set(f)),len(set(p)),1] for p,f,b in graph if f or p]
        labels=[['',len(set(f)),len(set(p))] for p,f,b in graph if b and (p or f)]
        calls.append([key,F,P,len(labels),len(entries),*measure(F,P,labels,entries)])
    write('methods','version F P targets candidates T O SB',calls)
    summary=[]
    for group,data in [('Java',rows),('Python',calls),('single',[r for r in rows if r[3]==1])]:
        for i,m in enumerate(['T','O','SB']):
            v=[r[5+i] for r in data]
            summary.append([group,m,len(v),mean(v),median(v),*[sum(x<=k for x in v) for k in (1,3,5,10)]])
    write('rank_summary','corpus metric versions meanRank medianRank top1 top3 top5 top10',summary)
