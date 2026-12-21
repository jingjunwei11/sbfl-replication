from common import *
import sys
def pack(key,items):
    (DATA/(key+'.json.gz')).write_bytes(gzip.compress(json.dumps(items,separators=(',',':')).encode(),mtime=0))
if __name__=='__main__':
    root=Path(sys.argv[1])
    if 'c' in sys.argv[2:]:
        a=[json.loads(l) for l in (root/'cf.jsonl').read_text().splitlines()]
        assert len(a)==102 and len(set(x[0] for x in a))==102
        pack('codeflaws',a)
    if 'lang' in sys.argv[2:]:
        a=[json.loads(p.read_text()) for p in sorted((root/'lang').glob('*/result.json'))]
        excluded=[]
        for row in list(csv.reader(open('active-bugs.csv')))[1:]:
            i=row[0]
            if any(x['id']==i for x in a):continue
            def obs(rev):
                values={}
                for line in (root/'lang'/i/rev).read_text().splitlines():
                    r=line.split('\t')
                    if r[0]=='T':values[r[1]]=r[2]
                return values
            fixed=obs('fixed');buggy=obs('buggy')
            expected=[x[4:].strip() for x in (root/(i+'.trigger')).read_text().splitlines() if x.startswith('--- ')]
            assert expected and fixed and buggy
            for name in expected:excluded.append([i,name,fixed.get(name,'absent'),buggy.get(name,'absent')])
        with (DATA/'lang_excluded.csv').open('w') as f:
            w=csv.writer(f,lineterminator='\n')
            w.writerow(['id','test','fixedPass','buggyPass'])
            w.writerows(excluded)
        pack('lang',a)
