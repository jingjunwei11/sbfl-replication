"""Optional Defects4J conversion. Only count covered lines, no ranking here."""
from common import *
import hashlib,sys,zipfile,tarfile,re,io
from prepare import pack,source

def convert(path,z,masks=None):
    project,num=path.stem.split('-')
    pref=z.namelist()[0]
    label=pref+'Buggy_Line/'+path.stem+'.buggy.lines'
    if label not in z.namelist():return 'no_label'
    bugs=set()
    for line in z.read(label).decode('latin1').splitlines():
        if '#' in line:bugs.add('#'.join(line.split('#')[:2]))
    with tarfile.open(path,'r:gz') as t:
        root='gzoltars/'+project+'/'+num+'/'
        cols=t.extractfile(root+'spectra').read().decode('latin1').splitlines()
        names=[s.split('#')[0].split('$')[0].replace('.','/')+'.java#'+s.split('#')[1] for s in cols]
        hits=[j for j,x in enumerate(names) if x in bugs]
        if not hits:return 'no_matching_line'
        # Count 1s by adding vectors of 16-bit fields without carries.
        failed=[]
        nf=np=0
        F=P=0
        for s in t.extractfile(root+'matrix'):
            row=s.rstrip()
            if not row:continue
            assert len(row)==len(cols)*2+1 and row[-1:] in [b'+',b'-']
            x=int.from_bytes(row[:-1].translate(bytes.maketrans(b'01 ',b'\0\1\0')),'little')
            if row[-1:]==b'-':
                F+=1;nf+=x
                if masks is not None:failed.append(row[:-1:2])
            else:
                P+=1;np+=x
        if not F or not P:return 'one_class'
        assert max(F,P)<65536
        def unpack(n):
            return [a+256*b for a,b in zip(*[iter(n.to_bytes(2*len(cols),'little'))]*2)]
        f,p=unpack(nf),unpack(np)
        if not any(f[i] for i in hits):return 'no_failing_hit'
        if masks is not None and F>1:
            # Bit j is set exactly when failing test j executed the line.
            code=[int(bytes(bits)[::-1],2) for bits in zip(*failed)]
            assert all(bin(k).count('1')==a for k,a in zip(code,f))
            hist=Counter((k,b) for k,b in zip(code,p) if k or b)
            masks[path.stem]=[F,[[code[i],p[i]] for i in hits if code[i] or p[i]],
                              [[k,b,n] for (k,b),n in sorted(hist.items())]]
        dist=Counter((a,b) for a,b in zip(f,p) if a+b)
        return [F,P,[[names[i],f[i],p[i]] for i in hits if f[i]+p[i]],[[a,b,n] for (a,b),n in sorted(dist.items())]]
if __name__=='__main__':
    z=zipfile.ZipFile(source/'xa.zip')
    data={}
    logs=[]
    masks={}
    for file in sorted((source/'gz').glob('*.tgz')):
        try:r=convert(file,z,masks)
        except Exception as e:
            print(file,e,flush=True);r='read_error'
        state=r if isinstance(r,str) else 'included'
        logs.append([file.stem,hashlib.sha256(file.read_bytes()).hexdigest(),state])
        if state=='included':data[file.stem]=r
    pack('defects',data)
    pack('failed_masks',masks)
    with (DATA/'sources.csv').open('w',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['version','sha256','status']);w.writerows(logs)
    print(Counter(r[-1] for r in logs))
