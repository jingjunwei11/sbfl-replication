from common import *
import subprocess, tempfile, re
def back(trace,target,idx):
    # TCAS has no loops. Dynamic frames are separate for repeated calls.
    control={70:69,71:69,73:71,77:71,89:88,90:88,92:90,96:90,125:123,126:123,
             127:123,128:127,129:127,130:129,131:129,132:131,134:131}
    frames=[]
    fields={}
    hits=set()
    for event in trace:
        t,key=event[0],event[1:]
        if t=='I':hits.add(int(key));continue
        if t=='E':
            frames.append(({}, {}, set(current) if frames else set()))
            continue
        loc,lines,context=frames[-1]
        if t=='L':
            line=int(key);hits.add(line)
            current=context|{line}
            if line in control:current.update(lines[control[line]])
            if line==53:current.add(45+idx)
            lines[line]=current
        elif t=='X':
            frames.pop()
            if frames:
                parent=list(frames[-1][1].values())[-1]
                parent.update(current)
                current=parent
        elif t in 'GR':
            current.update((fields if t=='G' else loc).get(key,set()))
        elif t in 'PW':
            (fields if t=='P' else loc)[key]=set(current)
    assert not frames and fields[target]<=hits
    return hits,fields[target]

def run():
    prefix=DATA.resolve()/'tcas'
    labels=[59,89,130,132,125,126,117,117,117,59,125,59]
    original=[5,2,2,1,4,2,11,11,17,3,3,7]
    trials=[];matrix={};log=[]
    export='java.base/jdk.internal.org.objectweb.asm=ALL-UNNAMED'
    with tempfile.TemporaryDirectory() as td:
        root=Path(td)
        for f in prefix.glob('*.java'):
            (root/f.name).write_text(re.sub(r'package .*?;','',f.read_text()))
        for n in range(12):
            name='Tcas'+(str(n+1) if n else '')
            for line in (prefix/(name+'.txt')).read_text().splitlines():
                if not line.strip():continue
                args=re.search(r'\((.*)\)',line)[1].replace(' ','')
                for var in (prefix/(name+'.variables')).read_text().split():
                    trials.append((n,name,args,var))
        assert len(trials)==480
        # Tcas5.java has the clean five-output implementation. Keep the as-shipped pair for audit.
        (root/'inputs').write_text(''.join(f'{c} {a} {v}\n' for n,b,a,v in trials for c in ('Tcas5',b,b+'Altered')))
        subprocess.run(['javac','-g','--add-exports',export,'-d',td,str(Path('java/TcasTrace.java').resolve()),*sorted(str(x) for x in root.glob('*.java'))],check=True,cwd=td)
        lines=subprocess.check_output(['java','--add-exports',export,'TcasTrace'],cwd=td,text=True).splitlines()
    pools={r[1:].split('Altered')[0]:set(map(int,re.findall(r'\d+',r.split('[')[1]))) for r in lines if r.startswith('#')}
    lines=[r for r in lines if not r.startswith('#')]
    assert len(lines)==1440
    for k,(n,b,args,var) in enumerate(trials):
        clean,pair,mut=[r.split() for r in lines[k*3:k*3+3]]
        hit,sl=back(mut[1:],var,int(args.split(',')[6]))
        matrix.setdefault(n,[]).append((clean[0]==mut[0],hit,sl))
        log.append([b,k%40+1,var,clean[0],pair[0],mut[0],int(pair[0]!=mut[0]),int(clean[0]!=mut[0]),' '.join(map(str,sorted(hit))),' '.join(map(str,sorted(sl)))])
    write('dx_tests','name test output clean paired mutant rawFail cleanFail hits slice',log)
    write('kill','variant paper paired normalized',[[i+1,original[i],sum(r[6] for r in log[i*40:i*40+40]),sum(not ok for ok,h,s in matrix[i])] for i in matrix])
    refs=list(csv.reader((DATA/'dx_published.csv').open()))
    rows=[]
    for n,data in matrix.items():
        if n==3:continue
        name=log[n*40][0]
        for mode in [1,2]:
            ref=next(r for r in refs[11*(mode-1):11*mode] if r[0]==name)
            values=spectrum([(r[0],r[mode]) for r in data])
            for i,m in enumerate(['O','T','SB']):
                a={l:max(0,v[m]) for l,v in values.items()}
                pool=pools[name] if mode==1 else {i for i in pools[name] if i>=45 and i!=49}
                assert set(a)<=pool and labels[n] in pool
                for loc in pool:a.setdefault(loc,0)
                s=a[labels[n]]
                levels=sorted(set(a.values()),reverse=True)
                rank={l:max(j+1 for j,x in enumerate(levels) if abs(x-v)<1e-15) for l,v in a.items()}
                above=sum(r<rank[labels[n]] for r in rank.values())
                tied=list(rank.values()).count(rank[labels[n]])
                rows.append([name,mode,m,len(a),*ref[1+2*i:3+2*i],rank[labels[n]],above+(tied-1)/2,above,tied,sum(not r[0] and labels[n] in r[mode] for r in data)])
    write('dx','name mode metric N origRank origWE rank we above ties ef',rows)
    summary=[]
    for mode in [1,2]:
        for m in ['O','T','SB']:
            z=[r for r in rows if r[1]==mode and r[2]==m]
            summary.append([mode,m,*[u for i in (4,6) for u in [sum(int(r[i])==1 for r in z),sum(int(r[i])<=5 for r in z),mean(float(r[i+1]) for r in z)]]])
    write('dx_summary','mode metric orig1 orig5 origWE first five we',summary)
    # Archive is consumed only for explaining deviations after measuring the rankings.
    diag=[]
    for x in read('ee1_reference'):
        mode=1 if x['mode']=='line' else 2
        f=[sum(not y and row[i]=='1' for y,row in zip(x['y'],x['X'])) for i in range(len(x['lines']))]
        p=[sum(y and row[i]=='1' for y,row in zip(x['y'],x['X'])) for i in range(len(x['lines']))]
        v=[scores(a,b,x['y'].count(0),sum(x['y']))['O'] for a,b in zip(f,p)]
        i=x['lines'].index(x['fault'])
        r=next(r for r in rows if r[:3]==[x['name'],mode,'O'])
        diag.append([x['name'],mode,f[i],sum(j>v[i] for j in v),v.count(v[i]),r[10],r[8],r[9]])
    write('dx_diagnostic','name mode refF refAbove refTies ef above ties',diag)
