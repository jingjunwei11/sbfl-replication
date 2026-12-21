"""Run only in the isolated Linux container documented in README."""
import os,sys,re,subprocess,shutil,json,tempfile,resource,difflib
from pathlib import Path
from delta import minimize
from concurrent.futures import ProcessPoolExecutor
def label(a,b):
    old=a.splitlines();new=b.splitlines()
    def trim(s):return re.sub(r'\s+','',s)
    def executable(i):return i<len(old) and trim(old[i]) not in ('','{','}',';') and not old[i].strip().startswith(('//','/*','#include'))
    result=set()
    for op,i,j,k,l in difflib.SequenceMatcher(None,list(map(trim,old)),list(map(trim,new)),autojunk=False).get_opcodes():
        if op=='equal':continue
        if op=='insert':
            while i<len(old) and not executable(i):i+=1
            if executable(i):result.add(i+1)
        else:result.update(y+1 for y in range(i,j) if executable(y))
    return sorted(result)
def run(path):
    key=path.name
    chunks=key.split('-')
    folder=Path(tempfile.mkdtemp())
    cache={}
    errors=0
    try:
        for i,name in [(3,'bug'),(4,'ref')]:
            src=path/('-'.join(chunks[:2]+[chunks[i]])+'.c')
            shutil.copyfile(src,folder/(name+'.c'))
            subprocess.run(['gcc','-O0',*(['-fsigned-char'] if key=='41-C-bug-187321-187384' else []),'-std=gnu99','-w',*(['--coverage'] if name=='bug' else []),name+'.c','-lm','-o',name],cwd=folder,check=True,timeout=12,stderr=subprocess.DEVNULL)
        labels=label(*[(folder/(n+'.c')).read_text(errors='replace') for n in ('bug','ref')])
        def execute(name,s):
            nonlocal errors
            try:
                with (folder/'out').open('wb') as f:
                    p=subprocess.run(['./'+name],input=s+b'\n',stdout=f,stderr=subprocess.DEVNULL,cwd=folder,timeout=2)
                if p.returncode!=0:errors+=1
                if p.returncode==0:return (folder/'out').read_bytes()
            except subprocess.TimeoutExpired:errors+=1
            return b''
        def trial(args):
            s=args[0].encode('latin1')
            if s in cache:return cache[s]
            file=folder/'bug.gcda'
            if file.exists():file.unlink()
            ok=execute('bug',s)==execute('ref',s)
            lines=[];pred=[]
            if file.exists():
                report=subprocess.check_output(['gcov','-b','-c','-t','bug.c'],cwd=folder,stderr=subprocess.DEVNULL).decode('latin1')
                for row in report.splitlines():
                    l=re.match(r'\s*(\d+)\*?:\s*(\d+):',row)
                    if l:
                        loc=int(l[2])
                        if loc and int(l[1]):lines.append(loc)
                    hit=re.match(r'branch\s+(\d+) taken (\d+)',row)
                    if hit and int(hit[2]):pred.append([loc,int(hit[1])])
            cache[s]=[ok,lines,pred]
            return cache[s]
        inputs=[]
        for fp in sorted(path.glob('*input-*')):
            text=fp.read_bytes().decode('latin1').rstrip('\n')
            if not trial([text])[0]:inputs.append((fp.name,text))
        suites=[]
        for fn,text in inputs:
            if not text:continue
            # C subjects take one raw string. No argument separator is required.
            _,suite=minimize([text],trial,raw=True)
            suites.append([fn,list(suite.values())])
        result=[key,labels,len(list(path.glob('*input-*'))),errors,suites]
    except Exception as e:result=[key,[],0,str(e),[]]
    shutil.rmtree(folder)
    return result
if __name__=='__main__':
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    resource.setrlimit(resource.RLIMIT_FSIZE,(4000000,4000000))
    with ProcessPoolExecutor(3) as pool:
        for r in pool.map(run,sorted(Path('/tmp/cf').iterdir())):
            print(json.dumps(r,separators=(',',':')),flush=True)
