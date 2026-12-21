import sys,runpy,unittest,inspect,subprocess
from common import *
subjects={'middle_1':('middle/__init__.py',7,25),'middle_2':('middle/__init__.py',6,12),
          'markup_1':('markup/__init__.py',11,14),'markup_2':('markup/__init__.py',2,14),
          'calculator_1':('calc/__init__.py',14,20),'expression_1':('expression/expr/arithmetic.py',33,108)}
def collect(key,revision):
    root=(DATA/'pw'/key).resolve()
    src=str(root/revision/'src')+'/'
    sys.path.insert(0,src)
    cases=[]
    for script in sorted((root/'f/tests').glob('test_*.py')):
        ns=runpy.run_path(str(script))
        for name,obj in ns.items():
            if inspect.isfunction(obj) and name.startswith('test_'):cases.append((name,obj))
            if inspect.isclass(obj) and issubclass(obj,unittest.TestCase):
                for m in unittest.defaultTestLoader.getTestCaseNames(obj):cases.append((name+'.'+m,getattr(obj(m),m)))
    rows=[]
    for name,fn in cases:
        blocks=[]
        def trace(frame,evt,arg):
            path=frame.f_code.co_filename
            if evt=='line':
                if frame.f_code is fn.__code__:blocks.append([])
                if blocks and path.startswith(src):blocks[-1].append(path[len(src):]+':'+str(frame.f_lineno))
            return trace
        sys.settrace(trace)
        error=''
        try:fn()
        except Exception as exc:error=type(exc).__name__
        finally:sys.settrace(None)
        rows.append((name,error,blocks))
    print(json.dumps(rows))
def run():
    refs=json.loads((DATA/'pw_reference.json').read_text())
    logs=[];rows=[]
    for key,(path,num,loc) in subjects.items():
        fixed,bug=[json.loads(subprocess.check_output([sys.executable,'-B','pw.py',key,rev])) for rev in ['f','b']]
        assert all(not e for _,e,_ in fixed) and len(fixed)==len(bug)
        cases=[];weights=defaultdict(list)
        for name,error,blocks in bug:
            latest={l:(i+1)/len(blocks) for i,b in enumerate(blocks) for l in b}
            cases.append((not error,set(latest)))
            logs.append([key,name,error or 'pass',json.dumps(blocks)])
            if error:
                for l,w in latest.items():weights[l].append(w)
        raw=spectrum(cases)
        # SFLKit returns zero on division by zero in get_metric.
        for v in raw.values():
            if math.isinf(v['D']):v['D']=0
        target=path+':'+str(num)
        assert target in raw and weights[target]
        for m,long in zip(['T','O','D','N','GP'],['Tarantula','Ochiai','DStar','Naish2','GP13']):
            for mode in ['line','line_line']:
                scores_={l:v[m]*(mean(weights[l]) if mode=='line_line' and l in weights else 1) for l,v in raw.items()}
                s=scores_[target]
                a=sum(v>s for v in scores_.values());b=sum(v==s for v in scores_.values())
                # SFLKit 0.5.7 Rank: first position for singletons, half the block size for ties.
                r=a+(1 if b==1 else b/2)
                ref=refs[key][mode][long]
                rows.append([key,m,mode,len(cases),sum(not ok for ok,_ in cases),a,b,loc,ref['exam'],r/loc,ref['wasted-effort'],a+b])
    write('pw_tests','subject test exception blocks',logs)
    write('pw','subject metric mode tests failures above ties loc refExam exam refWE we',rows)
if __name__=='__main__':collect(*sys.argv[1:])
