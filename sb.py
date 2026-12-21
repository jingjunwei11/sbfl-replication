from common import *
def run():
    subjects={int(x['id']):x for x in read('lang')}
    status=[];rows=[]
    for row in list(csv.reader(open('active-bugs.csv')))[1:]:
        i=int(row[0])
        x=subjects.get(i)
        if x is None:
            status.append([i,'no confirmed trigger',0,0,0])
            continue
        cases=[(ok,set(c)) for ok,c in x['cases'].values()]
        F=sum(not ok for ok,c in cases)
        assert F
        ok=len(x['labels'])==len(x['targets'])==1
        reason='included' if ok else 'ambiguous or missing target'
        if ok:
            t=x['targets'][0]
            ep=sum(p and t in c for p,c in cases)
            ef=sum(not p and t in c for p,c in cases)
            if not ef:reason='no failing hit'
            else:
                scores_=spectrum(cases)
                f=Counter(j for p,c in cases if not p for j in c)
                a=Counter(j for p,c in cases for j in c)
                for j in scores_:scores_[j]['B']=f[j]/a[j]
                ranks=[mid([v[k] for v in scores_.values()],scores_[t][k]) for k in ['T','O','B','SB']]
                rows.append([i,x['labels'][0],len(cases),F,len(scores_),ef,ep,*ranks])
        status.append([i,reason,len(x['labels']),len(cases),F])
    write('lang_status','id status labels tests failures',status)
    write('lang','id method tests F candidates ef ep T O B SB',rows)
    orig=[[83.05,48,111,137,167],[79.25,52,118,143,171],[83.05,48,111,137,167],[72.01,59,124,148,178]]
    summary=[]
    for j,m in enumerate(['T','O','B','SB']):
        v=[r[7+j] for r in rows]
        summary.append([m,297,*orig[j],len(v),mean(v),*[sum(x<=k for x in v) for k in (1,3,5,10)]])
    write('sb_summary','metric origN origMean orig1 orig3 orig5 orig10 N avg top1 top3 top5 top10',summary)
