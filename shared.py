"""Controlled extension on lcs_length. Trace dynamic dependencies of this one program."""
import sys
from common import *
from data.quix.bug_lcs_length import lcs_length
from data.quix.ref_lcs_length import lcs_length as oracle
from proximity import rank
from delta import evaluate, driver, minimize

def backward(s,t):
    # Node = execution instance. Edges represent the specific operators in
    # data/quix/bug_lcs_length.py. Record a fresh event on every iteration.
    last={}
    stores={}
    edges=[]
    def step(frame,event,arg):
        if frame.f_code is not lcs_length.__code__:return
        if event!='line':return step
        line=frame.f_lineno
        env=frame.f_locals
        deps=[]
        if line==4:deps=[last[2]]
        elif line==7:deps=[last[6]]
        elif line==8:deps=[last[6],last[7]]
        elif line==9:
            i,j=env['i'],env['j']
            deps=[last[8],last[4],stores.get((i-1,j),last[4])]
            stores[i,j]=len(edges)
        elif line==11:
            # dp truth test and max(dp.values()) read the current dictionary.
            deps=[last[4],*stores.values()]
        else:assert line in (2,6)
        last[line]=len(edges)
        edges.append((line,deps))
        return step
    old=sys.gettrace()
    sys.settrace(step)
    try:result=lcs_length(s,t)
    finally:sys.settrace(old)
    todo=[last[11]]
    seen=set()
    while todo:
        k=todo.pop()
        if k in seen:continue
        seen.add(k)
        todo.extend(edges[k][1])
    return result==oracle(s,t),set(last),{edges[i][0] for i in seen}

def run():
    rows=[]
    traces=[]
    trial=driver('lcs_length')
    for line in (DATA/'quix/lcs_length.json').read_text().splitlines():
        seed,_=json.loads(line)
        if trial(seed)[0]:continue
        _,suite=minimize(seed,trial)
        obs=[]
        slices=[]
        for sample,(passed,covered,_) in suite.items():
            args=sample.split('_')
            if len(args)==1:args.append('')
            ok,raw,sl=backward(*args)
            assert passed==ok and raw==covered and sl<=raw
            obs.append((passed,raw))
            slices.append((passed,sl))
            traces.append([len(rows)+1,sample,int(ok),' '.join(map(str,sorted(raw))),' '.join(map(str,sorted(sl)))])
        def position(data,m):
            score=spectrum(data)
            return mid([v[m] for v in score.values()],score[9][m])
        passing=[l for p,l in obs if p]
        tests=[(True,[l]) for l in passing]
        for i,c in enumerate(l for p,l in obs if not p):
            tests.append((False,[passing[i%len(passing)],c]))
        base,weighted=list(rank(tests,{9},['O']))[0][5:7]
        hybrid=dict(evaluate(list(suite.values()),9))['O'][2]*len(spectrum(obs))
        rows.append([len(rows)+1,len(obs),len(passing),position(obs,'O'),position(obs,'SB'),
                     position(slices,'O'),hybrid,base,weighted])
    write('shared','suite tests passing ochiai sb slice hybrid paired weighted',rows)
    write('backward','suite sample passed coverage slice',traces)
