"""Run in a fresh work directory, with fixed source archives and reverse patches."""
import subprocess,sys,zipfile,re,os,csv,json,shutil,hashlib,difflib,gzip
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
base=Path(sys.argv[1]).resolve()
out=base/'lang'
out.mkdir(exist_ok=True)
export='java.base/jdk.internal.org.objectweb.asm=ALL-UNNAMED'
subprocess.run(['javac','--add-exports',export,'-cp',str(base/'*'),'-d',str(out),str(Path(__file__).parent/'java/Measure.java')],check=True)
def build(i):
    i=str(i)
    root=out/i
    root.mkdir(exist_ok=True)
    if (root/'result.json').exists():return
    def run(cmd):
        with (root/'commands.log').open('a') as fd:
            subprocess.run(cmd,cwd=root,stdin=subprocess.DEVNULL,stdout=fd,stderr=fd,timeout=150,check=True)
    try:
        test=base/(i+'.trigger')
        expected=[x[4:].strip() for x in test.read_text().splitlines() if x.startswith('--- ')]
        patch=base/(i+'.src.patch')
        z=zipfile.ZipFile(base/('lang'+i+'.zip'))
        for member in z.namelist():
            f=member.partition('/')[2]
            if not f.startswith('src/') or '..' in f or member.endswith('/'):continue
            target=root/f
            target.parent.mkdir(exist_ok=True,parents=True)
            content=z.read(member)
            if f.endswith('.java'):content=re.sub(rb'lang\.enum\b',b'lang.legacyenum',content)
            if i=='65' and f.endswith('/ValuedEnum.java'):content=re.sub(rb'\benum\b',b'enumItem',content)
            if f.endswith('/EqualsBuilder.java'):
                content=content.replace(b'((java.math.BigDecimal)lhs).compareTo(rhs)',b'((java.math.BigDecimal)lhs).compareTo((java.math.BigDecimal)rhs)')
            target.write_bytes(content)
        def files(folder):
            return sorted([str(p.relative_to(root)) for p in (root/folder).rglob('*.java') if p.name!='package-info.java'])
        src='src/main/java' if (root/'src/main/java').exists() else 'src/java'
        ts='src/test/java' if (root/'src/test/java').exists() else 'src/test'
        main=files(src);tests=files(ts)
        assert main and tests
        lib=str(base/'*')
        cp=os.pathsep.join(['prod','unit',str(out),lib,'src/test/resources','src/main/resources'])
        javac=['javac','-J-Xmx512m','--release','8','-encoding','ISO-8859-1','-proc:none','-Xlint:none']
        java=['java',*(['-Djava.locale.providers=COMPAT'] if i in ('4','5','6','7','8','10') else []),'-Duser.language=en','-Duser.country=US','-Djava.awt.headless=true','--add-exports',export,('-Xmx1024m' if i=='10' else '-Xmx512m'),'-cp',cp,'Measure']
        (root/'tests.txt').write_text(''.join(f[len(ts)+1:-5].replace('/','.')+'\n' for f in tests if f.endswith('Test.java') or Path(f).stem.startswith('Test')))
        paths=[p[6:].strip() for p in patch.read_text(errors='replace').splitlines() if p.startswith('--- a/')]
        assert paths and all(x in main for x in paths)
        old={p:(root/p).read_bytes().splitlines() for p in paths}
        run(javac+['-d','prod']+main)
        run(javac+['-cp',cp,'-d','unit']+tests)
        run(java+['fixed','tests'])
        run(['patch','-s','-f','-p1','-i',str(patch)])
        shutil.rmtree(root/'prod')
        run(javac+['-d','prod']+main)
        run(java+['buggy','tests'])
        def parse(file):
            ms={};cases={}
            for row in (root/file).read_text().splitlines():
                r=row.split('\t')
                if r[0]=='M':ms[int(r[1])]=(r[2],int(r[3]),int(r[4]))
                if r[0]=='T' and r[1].split('::')[-1] not in ('initializationError','null'):
                    cases[r[1]]=(r[2]=='true',list(map(int,re.findall(r'\d+',r[3]))))
            return ms,cases
        fixed,ref=parse('fixed')
        bugs,obs=parse('buggy')
        labels=set()
        for path in paths:
            cls=path[len(src)+1:-5]
            for op,a,b,c,d in difflib.SequenceMatcher(None,old[path],(root/path).read_bytes().splitlines(),autojunk=False).get_opcodes():
                if op=='equal':continue
                for methods,l,h in [(fixed,a,b),(bugs,c,d)]:
                    if h>l:
                        labels.update(k for k,x,y in methods.values() if k.split('.')[0].split('$')[0]==cls and x<=h and y>l)
        failures={n for n,(ok,_) in obs.items() if not ok and ref.get(n,[False])[0]}
        good={n for n in obs if ref.get(n,[False])[0] and (obs[n][0] or n in expected)}
        assert failures & set(expected),('no_trigger',expected,list(failures)[:4])
        targets=[j for j,(k,x,y) in bugs.items() if k in labels]
        data=dict(id=i,labels=sorted(labels),targets=targets,expected=expected,fixed=len(ref),excluded=len(obs)-len(good),
                  cases={n:obs[n] for n in sorted(good)})
        (root/'result.json').write_text(json.dumps(data))
        print(i,len(good),len(failures),len(labels),flush=True)
    except Exception as e:print(i,str(e)[:60],str(e)[-60:],flush=True)
if __name__=='__main__':
    with ThreadPoolExecutor(2) as pool:list(pool.map(build,sys.argv[2:]))
