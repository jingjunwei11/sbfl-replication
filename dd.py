from common import *
import delta
def run():
    delta.run()
    c=[];diag=[]
    for name,labels,n,errors,suites in read('codeflaws'):
        assert type(errors)==int and n>0
        diag.append([name,' '.join(map(str,labels)),n,errors,len(suites),sum(len(t) for f,t in suites)])
        for fn,tests in suites:
            assert set(labels).intersection(tests[0][1])
            cases=[(ok,set(lines),set(map(tuple,edges))) for ok,lines,edges in tests]
            for m,ex in delta.evaluate(cases,labels):
                c.append([name,fn,m,len(tests)-1,*ex])
    write('c_tests','subject targets initial abnormal failures trials',diag)
    write('c_scores','subject input metric generated stmt pred hybrid',c)
    py=[[r[0],r[1],r[2],*map(float,r[3:7])] for r in list(csv.reader((OUT/'delta.csv').open()))[1:]]
    reference=read('dd_reference')
    names={r[0] for r in c+py}
    summary=[];cmp=[]
    for m in 'TOGJD':
        groups={}
        for key,src in [('archive',reference),('matched',[r for r in reference if r[0] in names]),('rerun',c+py)]:
            g=defaultdict(list)
            for name,idx,metric,n,*ex in src:
                if metric==m:g[name].append([n,*ex])
            groups[key]={k:[len(v),*[mean(x) for x in zip(*v)]] for k,v in g.items()}
            summary.append([key,m,len(g),sum(map(len,g.values())),*[median(x[i] for x in groups[key].values()) for i in (2,3,4)]])
        for k in sorted(names):
            cmp.append([k,m,*groups['matched'][k],*groups['rerun'][k]])
    write('dd_summary','source metric subjects suites stmt pred hybrid',summary)
    write('dd_subject','subject metric refN refGen refS refP refH N gen stmt pred hybrid',cmp)
