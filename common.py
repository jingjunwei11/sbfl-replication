"""Shared spectra, scoring, and tie handling. No third-party modules."""
from pathlib import Path
from statistics import mean, median
from collections import defaultdict, Counter
import csv, gzip, json, math

DATA=Path('data')
OUT=Path('results')
def read(name):
    return json.loads(gzip.decompress((DATA/(name+'.json.gz')).read_bytes()))

def write(name, header, rows):
    with (OUT/(name+'.csv')).open('w',encoding='utf8',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(header.split())
        w.writerows(rows)

def scores(ef,ep,F,P):
    nf=F-ef
    return dict(
        O=ef/math.sqrt(F*(ef+ep)) if ef else 0,
        T=(ef/F)/(ef/F+ep/P) if ef and P else (float('inf') if P==0 else 0),
        SB=ef+(ef-nf)/(F+ep),
        J=ef/(F+ep),
        G=(1 if ep==0 else .1) if ef else 0,
        D=ef**2/(nf+ep) if nf+ep else float('inf'),
        N=ef-ep/(P+1),
        GP=ef+ef/(2*ep+ef) if ef else 0)

def mid(values,x):
    return sum(v>x for v in values)+(sum(v==x for v in values)+1)/2

def spectrum(trials):
    # Trial is (passed, set of locations).
    p=Counter()
    f=Counter()
    P=0
    for passed,covered in trials:
        (p if passed else f).update(covered)
        P+=int(passed)
    return {i:scores(f[i],p[i],len(trials)-P,P) for i in sorted(set(p)|set(f))}
