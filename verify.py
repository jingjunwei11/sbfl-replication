"""Check the published snapshot against CSVs produced by run.py. No network."""
from common import *
def rows(n):
    with (OUT/(n+'.csv')).open() as f:return list(csv.DictReader(f))
def near(x,y):return abs(float(x)-float(y))<1e-9
assert len(rows('lang_status'))==61
x=rows('lang')
assert len(x)==36 and sum(int(r['tests']) for r in x)==61266 and sum(int(r['F']) for r in x)==48
assert all(len({r[m] for m in ['T','O','B','SB']})==1 for r in x if r['F']=='1')
assert len(rows('dx_tests'))==480 and all(r['paper']==r['normalized'] for r in rows('kill'))
for mode,hits in [('1',33),('2',9)]:
    group=[r for r in rows('dx') if r['mode']==mode]
    assert len(group)==33 and sum(r['rank']==r['origRank'] and near(r['we'],r['origWE']) for r in group)==hits
x=rows('c_tests')
assert len(x)==102 and [sum(int(r[k]) for r in x) for k in ['initial','abnormal','failures','trials']]==[6454,0,1657,26729]
assert len(rows('trials'))==645 and len(rows('delta'))==95
for m,n in zip('OJTDG',[79,78,77,86,65]):
    y=[r for r in rows('dd_subject') if r['metric']==m]
    assert len(y)==104 and sum(near(r['refH'],r['hybrid']) for r in y)==n
assert len(rows('pw_tests'))==46 and len(rows('pw'))==60
assert sum(near(r['refExam'],r['exam']) and near(r['refWE'],r['we']) for r in rows('pw'))==58
print('All four published datasets checked.')
