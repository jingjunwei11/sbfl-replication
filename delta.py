from common import *
import functools,ast,sys

faults={'is_valid_parenthesization':12,'lcs_length':9,'levenshtein':6,'longest_common_subsequence':6}

def driver(name,loops=True,flip=None):
    edges=set()
    def predicate(line,value):
        edges.add((line,bool(value)))
        return value
    def iterate(line,items):
        for it in items:
            predicate(line,True)
            yield it
        predicate(line,False)
    def load(pre):
        invert=flip is not None and pre=='bug_'
        path=DATA/'quix'/(('ref_' if invert else pre)+name+'.py')
        tree=ast.parse(path.read_text())
        if invert:
            choices=[x.test for x in ast.walk(tree) if isinstance(x,ast.If) and x.lineno==flip]
            assert len(choices)==1 and isinstance(choices[0],ast.Compare)
            assert len(choices[0].ops)==1 and isinstance(choices[0].ops[0],ast.Eq)
            choices[0].ops[0]=ast.NotEq()
        for node in ast.walk(tree):
            if loops and isinstance(node,ast.For):
                node.iter=ast.copy_location(ast.Call(ast.Name('iterate',ast.Load()),[ast.Constant(node.lineno),node.iter],[]),node.iter)
            if isinstance(node,ast.If):
                node.test=ast.copy_location(ast.Call(ast.Name('record',ast.Load()),[ast.Constant(node.lineno),node.test],[]),node.test)
        env={'record':predicate,'iterate':iterate}
        exec(compile(ast.fix_missing_locations(tree),str(path),'exec'),env)
        env[name]=functools.lru_cache(None)(env[name])
        return env[name]
    ref=load('ref_')
    bug=load('bug_')
    code=bug.__wrapped__.__code__
    def trial(args):
        ref.cache_clear()
        bug.cache_clear()
        expected=ref(*args)
        edges.clear()
        lines=set()
        def trace(frame,event,arg):
            if frame.f_code is code:
                if event=='line':lines.add(frame.f_lineno)
                return trace
        previous=sys.gettrace()
        sys.settrace(trace)
        try:actual=bug(*args)
        finally:sys.settrace(previous)
        return actual==expected,lines,edges.copy()
    return trial

def minimize(args,trial):
    visited={}
    def fails(s):
        if s not in visited:
            inp=s.split('_')
            if len(inp)<len(args):inp.append('')
            visited[s]=trial(tuple(inp))
        return not visited[s][0]
    s='_'.join(args)
    assert fails(s)
    n=2
    while len(s)>1:
        width=int(len(s)/n+.5)
        parts=[s[i:i+width] for i in range(0,len(s),width)]
        found=next((a for a in parts if fails(a)),None)
        if found is not None:
            s,n=found,2
            continue
        complements=[''.join(parts[:j]+parts[j+1:]) for j in range(len(parts))]
        found=next((a for a in complements if fails(a)),None)
        if found is not None:
            s,n=found,max(2,len(parts)-1)
            if len(s)<n:break
        elif len(parts)<len(s):
            n=min(len(s),2*len(parts))
        else:break
    return s,visited

def evaluate(tests,fault):
    stm=spectrum([(p,l) for p,l,b in tests])
    pred=spectrum([(p,b) for p,l,b in tests])
    for m in 'TOGJD':
        a={i:v[m] for i,v in stm.items()}
        b={}
        for (i,t),v in pred.items():b[i]=max(b.get(i,0),v[m])
        hybrid={i:(v+b.get(i,0))/2 for i,v in a.items()}
        exams=[mid(d.values(),d[fault])/len(a) if fault in d else 1.0 for d in [a,b,hybrid]]
        yield m,exams

def run():
    rows=[]
    alt=[]
    details=[]
    for name,fault in faults.items():
        trial=driver(name)
        simple=driver(name,False)
        idx=0
        for line in (DATA/'quix'/(name+'.json')).read_text().splitlines():
            args,_=json.loads(line)
            if trial(args)[0]:continue
            idx+=1
            small,suite=minimize(args,trial)
            _,sub=minimize(args,simple)
            for m,ex in evaluate(list(sub.values()),fault):alt.append([name,idx,m,ex[2]])
            for sample,(passed,lines,edges) in suite.items():
                details.append([name,idx,sample,int(passed),' '.join(map(str,sorted(lines))),' '.join(str(i) + ('T' if b else 'F') for i,b in sorted(edges)),small])
            for m,exams in evaluate(list(suite.values()),fault):
                rows.append([name,idx,m,len(suite)-1,*exams])
    write('if_only','name suite metric hybrid',alt)
    write('trials','name suite input passed lines predicates minimal',details)
    # Only read comparison data AFTER generating and ranking the tests.
    records=read('dd_reference')
    orig={tuple(r[:3]):r[3:] for r in records if r[0] in faults}
    assert len(orig)==90 and len(rows)==95
    def match(name,suite,m,*_):
        # The fourth Levenshtein seed generates 60 extra inputs and has no archive match.
        if name=='levenshtein':
            if suite==4:return ['']*4
            if suite>4:suite-=1
        return orig[name,suite,m]
    write('delta','name suite metric generated stmt pred hybrid refN refS refP refH',
          [[*r,*match(*r)] for r in rows])
    summary=[]
    for key,src in [('new',[r for r in rows if match(*r)[0]!='']),('extended',rows),('subset',[r for r in records if r[0] in faults]),('archive',records)]:
        for m in 'TOGJD':
            groups=defaultdict(list)
            for name,idx,metric,n,*ex in src:
                if metric==m:groups[name].append(ex)
            summary.append([key,m,len(groups),*[median(mean(x[i] for x in v) for v in groups.values()) for i in range(3)]])
    write('delta_summary','source metric subjects stmt pred hybrid',summary)
