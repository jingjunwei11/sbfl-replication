"""Optional conversion from downloaded archives. Run from repository root."""
import sys,zipfile,io,ast,re,hashlib
from common import *
source=Path(sys.argv[1])
def pack(name,obj):
    raw=json.dumps(obj,separators=(',',':')).encode()
    (DATA/(name+'.json.gz')).write_bytes(gzip.compress(raw,mtime=0))
def extract_tcas():
    names=['Tcas'+(str(i) if i>1 else '') for i in range(1,13) if i!=4]
    z=zipfile.ZipFile(source/'tcas.zip')
    data=[]
    for ee in ('EE1','EE2'):
        for mode in ('line','checked'):
            def table(n):
                base=ee+'_matrices/coverageMatrix_'+mode+'_coverage/'
                return list(csv.reader(io.StringIO(z.read(base+n+'Matrix.csv').decode())))
            outcomes=dict(table('outcome')[1:])
            heads,*rows=table('coverage')
            rows={r[0]:r for r in rows}
            for name,offset in zip(names,[59,89,130,125,126,117,117,117,59,125,59]):
                prefix='at.tugraz.ist.stracke.jsr.'+name
                cols=[i for i,h in enumerate(heads) if h.startswith(prefix+':')]
                tests=[t for t in outcomes if t.startswith(prefix+'Test:')]
                lines=[int(heads[i].split(':')[-1]) for i in cols]
                data.append(dict(group=ee,name=name,mode=mode,fault=offset+2,lines=lines,
                    y=[int(outcomes[t]) for t in tests],X=[''.join(rows[t][i] for i in cols) for t in tests]))
    pack('matrix',data)
def quix():
    z=zipfile.ZipFile(source/'quix.zip')
    base=z.namelist()[0]
    folder=DATA/'quix'
    (folder/'LICENSE').write_bytes(z.read(base+'LICENSE'))
    for name in ['is_valid_parenthesization','lcs_length','levenshtein','longest_common_subsequence']:
        for which,pre,ext in [('python_programs','bug_','.py'),('correct_python_programs','ref_','.py'),('json_testcases','','.json')]:
            (folder/(pre+name+ext)).write_bytes(z.read(base+which+'/'+name+ext))
    z=zipfile.ZipFile(source/'dd.zip')
    records=[r for r in csv.reader(io.StringIO(z.read(next(n for n in z.namelist() if n.endswith('ddmin.csv'))).decode())) if r]
    pack('dd_reference',[[r[0],int(r[1]),r[2],int(r[3]),*[float(r[i]) for i in [8,13,18]]] for r in records])
if __name__=='__main__':
    extract_tcas()
    quix()

def getpatch(z,k):
    p,id=k.split('_')
    fn=z.namelist()[0]+'projects/'+p+'/bugs/'+id+'/bug_patch.txt'
    if fn not in z.namelist():return set()
    changed=set()
    start=None
    for line in z.read(fn).decode('latin1').splitlines():
        if line.startswith('--- a/'):
            name=line[6:].strip()
            start=None
        elif line.startswith('@@ '):
            start=int(line.split()[1].split(',')[0][1:])
        elif start is not None and line:
            if line[0]=='-' and line[1:].strip() and not line[1:].strip().startswith('#'):
                changed.add((name,start))
            if line[0] in ' -':start+=1
    return changed

def proximity():
    z=zipfile.ZipFile(source/'pwfl.zip')
    bz=zipfile.ZipFile(source/'bugs.zip')
    (DATA/'LICENSE-PWFL').write_bytes(z.read('pwfl/LICENSE'))
    for f in ['middle.py','tests.py']:
        (DATA/f).write_bytes(z.read('pwfl/middle/'+f))
    # Binary SFLKit records: length-prefixed big-endian event number,
    # followed by an object id for test definition/use events.
    mapping={e['id']:e for e in json.loads(z.read('pwfl/mappings/thefuck_17_buggy.json'))}
    events=[]
    targets=getpatch(bz,'thefuck_17')
    for f in sorted(z.namelist()):
        if f.startswith('pwfl/sflkit_events/thefuck/17/') and not f.endswith('/'):
            b=z.read(f)
            i=0
            active=False
            blocks=[]
            while i<len(b):
                n=b[i];i+=1
                e=mapping[int.from_bytes(b[i:i+n],'big')];i+=n
                tp=e['event_type']
                if tp in (15,16):i+=b[i]+1
                if tp==12:active=True
                if tp==13:active=False
                if active and tp==14:blocks.append([])
                if active and tp==0 and blocks:blocks[-1].append(e['file']+':'+str(e['line']))
            assert i==len(b) and blocks and not active
            events.append(['/passing/' in f,blocks])
    pack('events',[events,sorted(a+':'+str(b) for a,b in targets)])
    outcomes={}
    graphs={}
    for f in sorted(z.namelist()):
        if not re.fullmatch(r'pwfl/results/[a-z0-9]+_\d+\.json',f):continue
        key=Path(f).stem
        results=json.loads(z.read(f))[key]
        outcomes[key]=[[[[results[d][m][s][v] for v in ['top-1','top-5','top-10','exam','wasted-effort']]
             for s in ['best_case','avg_case','worst_case']] for m in ['Tarantula','Ochiai','DStar','Naish2','GP13']]
             for d in ['line','line_line','line_defuse','line_defuses','line_assert_use','line_assert_uses']]
        changed=getpatch(bz,key)
        if not changed:continue
        prefix='pwfl/call_graphs/'+key
        calls=json.loads(z.read(prefix+'.json'))
        lines=json.loads(z.read(prefix+'_lines.json'))
        graph=[]
        for id,(desc,cov,edges) in calls.items():
            if id not in lines:continue
            fault=any(tuple(loc) in changed for loc in lines[id][1])
            graph.append([cov.get(state,{}).get('ids',[]) for state in ('PASS','FAIL')]+[int(fault)])
        if any(f and b for a,b,f in graph) and any(a for a,b,f in graph):
            graphs[key]=graph
    pack('graphs',graphs)
    pack('pw_reference',outcomes)
    print('subjects',len(outcomes),'mapped',len(graphs))
if __name__=='__main__':proximity()
