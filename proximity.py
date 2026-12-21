"""Line proximity (PWFL-L). Keep archive aggregation separate from reruns."""
from common import *
import ast,sys,random
from data.middle import middle

def example():
    tests=[]
    for fn in ast.parse((DATA/'tests.py').read_text()).body:
        if not isinstance(fn,ast.FunctionDef):continue
        blocks=[]
        passed=True
        for test in fn.body:
            args=[ast.literal_eval(a) for a in test.test.left.args]
            lines=set()
            def trace(frame,event,arg):
                if frame.f_code is middle.__code__:
                    if event=='line':lines.add(frame.f_lineno)
                    return trace
            old=sys.gettrace()
            sys.settrace(trace)
            try:actual=middle(*args)
            finally:sys.settrace(old)
            blocks.append(lines)
            if actual!=ast.literal_eval(test.test.comparators[0]):
                passed=False
                break
        tests.append((passed,blocks))
    return tests

def rank(tests,targets,metrics):
    obs=[]
    weights=defaultdict(list)
    for passed,blocks in tests:
        latest={line:(i+1)/len(blocks) for i,b in enumerate(blocks) for line in b}
        obs.append((passed,set(latest)))
        if not passed:
            for line,w in latest.items():weights[line].append(w)
    raw=spectrum(obs)
    for m in metrics:
        s={l:v[m] for l,v in raw.items()}
        weighted={l:v*mean(weights[l]) if l in weights else v for l,v in s.items()}
        for t in sorted(set(targets)&set(s)):
            yield [m,t,len(s),s[t],weighted[t],mid(s.values(),s[t]),mid(weighted.values(),weighted[t]),
                   sum(s[l]!=weighted[l] for l in s)]

def run():
    traces,targets=read('events')
    rows=[]
    for key,suite,labels in [('middle',example(),[6]),('thefuck17',traces,targets)]:
        for row in rank(suite,labels,['O','T','D','N','GP']):rows.append([key,*row])
    write('proximity','program metric line candidates score weighted before after changed',rows)
    # Stress test: use paired passing/failing calls as two test lines, with known order.
    cases=[]
    for key,graph in read('graphs').items():
        p,f=defaultdict(set),defaultdict(set)
        targets=set()
        for i,(ps,fs,bug) in enumerate(graph):
            for t in ps:p[t].add(i)
            for t in fs:f[t].add(i)
            if bug:targets.add(i)
        passes=[p[k] for k in sorted(p)]
        for j in [0,1,2]:
            suite=[(True,[block]) for block in passes]
            for i,k in enumerate(sorted(f)):
                suite.append((False,[passes[(i+j)%len(passes)],f[k]]))
            records=list(rank(suite,targets,['O']))
            cases.append([key,j,len(p),len(f),len(graph),min(r[5] for r in records),min(r[6] for r in records)])
    write('pairs','subject shift passes failures methods plain weighted',cases)
    archive()

def archive():
    d=read('pw_reference')
    assert len(d)==310
    digest=[]
    pairs=[]
    for i,variant in enumerate(['base','L','DU','DUU','ADU','ADUU']):
        for j,metric in enumerate(['T','O','D','N','GP']):
            for k,case in enumerate(['best','average','worst']):
                src=[v[i][j][k] for v in d.values()]
                digest.append([variant,metric,case,*map(mean,zip(*src))])
    write('archive','variant metric scenario top1 top5 top10 exam we',digest)
    for k,v in d.items():
        a,b=v[0][1][1],v[1][1][1]
        pairs.append([k,a[0],b[0],a[3],b[3],a[4],b[4]])
    write('paired_archive','subject base1 line1 baseE lineE baseW lineW',pairs)
    rng=random.Random(2026)
    rows=[]
    for i,m in zip([1,3,5],['top1','exam','we']):
        dx=[r[i+1]-r[i] for r in pairs]
        boot=sorted(math.fsum(rng.choices(dx,k=len(dx)))/len(dx) for _ in range(5000))
        rows.append([m,sum(x>0 for x in dx),dx.count(0),sum(x<0 for x in dx),mean(dx),boot[124],boot[4874]])
    write('bootstrap','indicator positive equal negative delta low high',rows)
