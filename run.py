"""Offline entry point. Reference values are used for comparisons only."""
import os
from common import *
import sarhan,slice,delta,proximity,shared,controls

def compare():
    refs={}
    for n,row in enumerate(csv.reader((DATA/'dx_published.csv').open())):
        for j,metric in enumerate(['O','T','SB']):
            refs['EE'+str(n//22+1),['line','checked'][(n//11)%2],metric,row[0]]=tuple(map(float,row[1+2*j:3+2*j]))
    rows=[]
    for r in csv.DictReader((OUT/'slice.csv').open()):
        key=tuple(r[f] for f in ['group','mode','metric','name'])
        actual=float(r['rank']),float(r['we'])
        rows.append([*key,*refs[key],*actual,int(refs[key]==actual)])
    write('dx_check','group mode metric name refRank refWE rank we same',rows)
    print('DX rank + WE:',sum(r[-1] for r in rows),'of',len(rows))
    published=list(csv.reader((DATA/'pw_published.csv').open()))
    check=[]
    for n,r in enumerate(list(csv.reader((OUT/'archive.csv').open()))[1:]):
        for i,(name,x) in enumerate(zip(['top1','top5','top10','exam','we'],map(float,r[3:]))):
            ref=published[n//3][(n%3)*5+i]
            val=f'{100*x:.1f}%' if i<3 else f'{x:.3f}' if i==3 else f'{x/1000:.1f}k'
            check.append([*r[:3],name,ref,val,int(ref==val)])
    write('pw_check','variant metric scenario indicator published observed same',check)
    print('FSE archive cells:',sum(r[-1] for r in check),'of',len(check))
    dd=[r for r in list(csv.reader((OUT/'delta.csv').open()))[1:] if r[7]]
    print('DDMIN matches out of',len(dd),'(size, statement, predicate, hybrid):',
          [sum(x[i]==x[i+4] for x in dd) for i in range(3,7)])
    assert len(rows)==132 and len(check)==450
    for name,n in [('chart',26),('defects',321),('proximity',15),('pairs',537),('shared',8),('backward',300)]:
        assert len(list(csv.DictReader((OUT/(name+'.csv')).open())))==n

if __name__=='__main__':
    os.chdir(Path(__file__).resolve().parent)
    OUT.mkdir(exist_ok=True)
    sarhan.run()
    slice.run()
    delta.run()
    shared.run()
    proximity.run()
    controls.run()
    compare()
