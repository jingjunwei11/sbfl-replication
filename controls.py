"""Paired controls for version 2. Analysis units: versions, variants, seeds and projects."""
from common import *
from delta import driver, faults, minimize, evaluate
from functools import lru_cache
from itertools import product
import random

REPS=30

def records(name):
    with (OUT/(name+'.csv')).open() as f:
        return list(csv.DictReader(f))

def java():
    raw=records('defects')
    reported={r['version']:(float(r['O']),float(r['SB'])) for r in raw}
    drops=[]
    summaries=[]
    for key,(F,labels,hist) in read('failed_masks').items():
        full=(1<<F)-1
        n=sum(x[2] for x in hist)
        def paired(keep):
            size=bin(keep).count('1')
            if not any(k&keep for k,p in labels):
                return [n+1,n+1]
            def score(k,p):
                e=bin(k&keep).count('1')
                return (e/math.sqrt(size*(e+p)), e+(2*e-size)/(size+p)) if e else (0,0)
            best=[max(x) for x in zip(*(score(k,p) for k,p in labels))]
            ranks=[.5,.5]
            for k,p,count in hist:
                for j,v in enumerate(score(k,p)):
                    if v>=best[j]:ranks[j]+=count if v>best[j] else count/2
            return ranks
        base=paired(full)
        assert tuple(base)==reported[key]
        for design in ['only','omit']:
            a=[]
            for i in range(F):
                mask=(1<<i) if design=='only' else full^(1<<i)
                o,s=paired(mask)
                assert design!='only' or s==o
                drops.append([key,F,design,i,n,int(o<=n),o,s,*base])
                a.append((o,s))
            summaries.append([key,F,design,sum(o>n for o,s in a),mean(o for o,s in a),
                              mean(s for o,s in a),*base,mean(abs(s-o) for o,s in a)])
    write('failure_removal','version failures design test candidates covered O SB fullO fullSB',drops)
    write('failure_by_version','version failures design lost O SB fullO fullSB absGap',summaries)
    projects=sorted({r['version'].split('-')[0] for r in raw})
    groups=defaultdict(list)
    effects=[]
    for r in raw:
        pr=r['version'].split('-')[0]
        delta=float(r['SB'])-float(r['O'])
        groups[pr].append(delta/int(r['candidates']))
    for pr in projects:
        selected=[r for r in raw if r['version'].split('-')[0]==pr]
        change=lambda r:float(r['SB'])-float(r['O'])
        effects.append([pr,len(selected),mean(map(change,selected)),mean(groups[pr])*100,
                        mean(change(r) for r in raw if r['version'].split('-')[0]!=pr)])
    write('java_projects','project versions deltaRank deltaPct leaveOutRank',effects)
    return [100*mean(groups[p]) for p in projects]

def tcas():
    db={(a['group'],a['name'],a['mode']):a for a in read('matrix')}
    rows=[]
    for (group,name,mode),a in db.items():
        if mode!='line':continue
        b=db[group,name,'checked']
        assert a['y']==b['y'] and a['fault']==b['fault'] and set(b['lines'])<=set(a['lines'])
        assert len(a['lines'])==80 and len(b['lines'])==65
        def counts(d):
            return {i:[sum(c=='1' and y==z for c,y in zip(col,d['y'])) for z in [0,1]]
                    for i,col in zip(d['lines'],zip(*d['X']))}
        src=[counts(x) for x in (a,b)]
        F=a['y'].count(0)
        for metric in ['O','T','SB']:
            def we(f,p,lines):
                v={i:max(0,scores(src[f][i][0],src[p][i][1],F,40-F)[metric]) for i in lines}
                levels=sorted(set(v.values()),reverse=True)
                rank={i:max(k for k,l in enumerate(levels) if abs(l-s)<1e-15) for i,s in v.items()}
                return mid([-r for r in rank.values()],-rank[a['fault']])-1
            base=we(0,0,a['lines'])
            x,f,p,both=[we(i,j,b['lines']) for i,j in [(0,0),(1,0),(0,1),(1,1)]]
            rows.append([group,name,metric,base,x,f,p,both,x-base,f-x,p-x,both-f-p+x])
    write('factorial','group variant metric original common failOnly passOnly both pool failure passing interaction',rows)
    summary=[]
    ref={(r['group'],r['name'],r['metric'],r['mode']):float(r['we']) for r in records('slice')}
    for g,v,m,a,b,_,_,c,*parts in rows:
        assert a==ref[g,v,m,'line'] and c==ref[g,v,m,'checked'] and sum(parts)==c-a
    for g in ['EE1','EE2']:
        for m in ['O','T','SB']:
            sel=[r[3:] for r in rows if r[0]==g and r[2]==m]
            summary.append([g,m,*[mean(x) for x in zip(*sel)],sum(x[4]<x[1] for x in sel),sum(x[4]>x[1] for x in sel)])
    write('factorial_summary','group metric original common failOnly passOnly both pool failure passing interaction better worse',summary)

def subsequences(s):
    """Uniform over distinct subsequence strings conditional on target length.
    Canonical paths use the leftmost remaining occurrence for each next letter."""
    nextpos=[sorted({c:s.index(c,i)+1 for c in set(s[i:])}.items()) for i in range(len(s)+1)]
    @lru_cache(None)
    def count(i,n):
        if not n:return 1
        if len(s)-i<n:return 0
        return sum(count(j,n-1) for _,j in nextpos[i])
    def unrank(i,n,k):
        result=''
        while n:
            for c,j in nextpos[i]:
                block=count(j,n-1)
                if k<block:
                    result+=c
                    i,n=j,n-1
                    break
                k-=block
            else:raise ValueError(k)
        return result
    def sample(lengths,rng):
        for n,k in sorted(lengths.items()):
            # Partial Fisher-Yates can also sample populations larger than sys.maxsize.
            total=count(0,n)
            assert total>=k
            swaps={}
            for end in range(total-1,total-k-1,-1):
                j=rng.randrange(end+1)
                pick=swaps.get(j,j)
                swaps[j]=swaps.get(end,end)
                yield unrank(0,n,pick)
    return sample

def inputs():
    rows=[]
    mutants=[]
    weights=[0,.25,.5,.75,1]
    for name,target in faults.items():
        execute=driver(name)
        site=dict(zip(faults,[5,9,6,6]))[name]
        changed=driver(name,flip=site)
        idx=0
        for line in (DATA/'quix'/(name+'.json')).read_text().splitlines():
            args,_=json.loads(line)
            if execute(args)[0]:continue
            idx+=1
            seed='_'.join(args)
            _,suite=minimize(args,execute)
            mutant=[]
            for text in suite:
                argv=text.split('_')
                if len(argv)<len(args):argv.append('')
                mutant.append(changed(argv))
            changed_F=sum(not ok for ok,l,e in mutant)
            def positions(tests,t):
                size=len(set().union(*(lines for ok,lines,edges in tests)))
                plain,_,hybrid=dict(evaluate(tests,t))['O']
                return [size,plain*size,hybrid*size]
            mutants.append([name,idx,site,len(suite),changed_F,*positions(list(suite.values()),target),
                            *(positions(mutant,site) if changed_F else ['','',''])])
            lengths=Counter(map(len,suite))
            draw=subsequences(seed)
            for rep in range(REPS+1):
                tests=suite
                if rep:
                    rng=random.Random(f'2026/dd/{name}/{idx}/{rep}')
                    tests={}
                    for text in draw(lengths,rng):
                        argv=text.split('_')
                        if len(argv)<len(args):argv.append('')
                        tests[text]=execute(argv)
                    assert seed in tests and Counter(map(len,tests))==lengths
                a=spectrum([(ok,l) for ok,l,e in tests.values()])
                b=spectrum([(ok,e) for ok,l,e in tests.values()])
                pred=defaultdict(float)
                for (i,outcome),v in b.items():pred[i]=max(pred[i],v['O'])
                if not rep:pool=set(a)
                assert target in a and set(a)==pool
                ranks=[]
                for w in weights:
                    scores_={i:(1-w)*v['O']+w*pred[i] for i,v in a.items()}
                    ranks.append(mid(scores_.values(),scores_[target]))
                rows.append([name,idx,rep,len(tests),sum(not a[0] for a in tests.values()),len(a),*ranks])
    write('mutants','program seed site budget failures lines plain hybrid changedLines changedPlain changedHybrid',mutants)
    write('deletions','name seed rep budget failing lines w0 w25 w50 w75 w100',rows)
    orig={(r['name'],int(r['suite'])):float(r['hybrid']) for r in records('delta') if r['metric']=='O'}
    perseed=[]
    for i in range(0,len(rows),REPS+1):
        name,idx,_,budget,f,n,*ranks=rows[i]
        assert ranks[2]/n==orig[name,idx]
        sims=rows[i+1:i+1+REPS]
        perseed.append([name,idx,budget,f,mean(r[4] for r in sims),*ranks,*[mean(col) for col in zip(*(x[6:] for x in sims))]])
    write('by_seed','program seed budget originalF randomF d0 d25 d50 d75 d100 r0 r25 r50 r75 r100',perseed)
    summary=[]
    for key in faults:
        obs=[x[3:] for x in perseed if x[0]==key]
        summary.append([key,len(obs),*[mean(t) for t in zip(*obs)]])
    write('generator','program seeds originalF randomF d0 d25 d50 d75 d100 r0 r25 r50 r75 r100',summary)

def timing():
    from proximity import rank
    trials=[]
    version=[]
    groups=defaultdict(list)
    for key,graph in read('graphs').items():
        passes=defaultdict(set)
        fails=defaultdict(set)
        counts={}
        targets=set()
        for line,(p,f,flag) in enumerate(graph):
            for i in p:passes[i].add(line)
            for i in f:fails[i].add(line)
            if flag:targets.add(line)
            if p or f:counts[line]=len(set(p))
        p=[passes[i] for i in sorted(passes)]
        f=[fails[i] for i in sorted(fails)]
        for k in [1,3,7]:
            paired=[]
            for rep in range(REPS):
                unions=Counter()
                recent=Counter()
                reversed_=Counter()
                for i,failed in enumerate(f):
                    rng=random.Random(f'2026/pw/{key}/{i}/{rep}')
                    blocks=[rng.choice(p) for _ in range(k)]+[failed]
                    latest={line:j for j,block in enumerate(blocks,1) for line in block}
                    earliest={line:j for j,block in enumerate(reversed(blocks),1) for line in block}
                    assert latest.keys()==earliest.keys()
                    unions.update(latest.keys())
                    recent.update(latest)
                    reversed_.update(earliest)
                base={l:n/math.sqrt(len(f)*(n+counts[l])) for l,n in unions.items()}
                def position(weights):
                    # Locations not in any failing union score zero; at least one target has positive score.
                    values={l:s*(weights[l]/(unions[l]*(k+1))) for l,s in base.items()} if weights else base
                    top=max(values.get(l,0) for l in targets)
                    assert top>0
                    return mid(values.values(),top)
                ranks=position(None),position(recent),position(reversed_)
                if rep==0 and k==1:
                    # Independent check against the unoptimized PWFL routine.
                    suite=[(True,[block]) for block in p]
                    for i,failed in enumerate(f):
                        rng=random.Random(f'2026/pw/{key}/{i}/{rep}')
                        suite.append((False,[rng.choice(p),failed]))
                    checked=list(rank(suite,targets,['O']))
                    assert ranks[:2]==tuple(min(r[idx] for r in checked) for idx in [5,6])
                paired.append(ranks)
                trials.append([key,k,rep,len(counts),*ranks])
            a,b,c=map(mean,zip(*paired))
            delta=(b-a)*100/len(counts)
            version.append([key,k,len(counts),a,b,c,delta,(c-a)*100/len(counts)])
            if k==1:groups[key.split('_')[0]].append(delta)
    write('pw_repeats','version prefixes rep candidates unweighted recent reverse',trials)
    write('pw_versions','version prefixes candidates unweighted recent reverse change opposite',version)
    summary=[]
    for k in [1,3,7]:
        v=[r for r in version if r[1]==k]
        summary.append([k,*[mean(x) for x in zip(*(r[3:] for r in v))],sum(r[-2]<0 for r in v),sum(r[-2]>0 for r in v)])
    write('pw_dose','prefixes unweighted recent reverse change opposite better worse',summary)
    projects=[[k,len(v),mean(v)] for k,v in sorted(groups.items())]
    write('pw_projects','project versions deltaPct',projects)
    return [r[-1] for r in projects]

def paired_test(effects):
    # Enumerate sign flips of project averages, not of repeated trials.
    obs=abs(math.fsum(effects))
    count=sum(abs(math.fsum(s*v for s,v in zip(sign,effects)))>=obs-1e-12
              for sign in product((-1,1),repeat=len(effects)))
    return count/2**len(effects)

def run():
    java_d=java()
    tcas()
    inputs()
    pw_d=timing()
    effects=[java_d,pw_d]
    ps=list(map(paired_test,effects))
    adjusted=[min(1,max(2*min(ps),p)) for p in ps]
    write('tests','method projects meanPct p holm',
          [[name,len(d),mean(d),p,h] for name,d,p,h in zip(['SB','PWFL'],effects,ps,adjusted)])
    print('Controls: 121 Java versions, 2 x 11 TCAS variants, 19 seeds and 179 Python versions')
