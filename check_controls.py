"""Small independent invariants for v2, run after run.py."""
import os
from itertools import combinations
from controls import *
from fractions import Fraction

os.chdir(Path(__file__).resolve().parent)
for s in ['aba','aab_a','(()','abcde']:
    expected={''.join(s[i] for i in idx) for n in range(1,len(s)+1)
              for idx in combinations(range(len(s)),n)}
    actual=list(subsequences(s)(Counter(map(len,expected)),random.Random(7)))
    assert set(actual)==expected and len(actual)==len(expected)
assert paired_test([1,1,1])==0.25 and paired_test([1,-1])==1
m=read('matrix')
for a,b in zip(m[:11]+m[22:33],m[11:22]+m[33:]):
    assert a['name']==b['name'] and a['y']==b['y'] and a['fault']==b['fault']
    assert len(set(a['lines']) & set(b['lines']))==65
assert len(records('failure_removal'))==1158
assert len(records('factorial'))==66
assert len(records('deletions'))==19*31
assert len(records('pw_repeats'))==179*3*30
assert sum(int(x['budget']) for x in records('deletions') if x['rep']!='0')==19350
# Recompute Ochiai for each version left with one failing test, using exact rational squared scores.
by_test={(r['version'],int(r['test'])):float(r['O']) for r in records('failure_removal') if r['design']=='only'}
for key,(F,hits,hist) in read('failed_masks').items():
    for j in range(F):
        def value(k,p):
            return Fraction((k>>j)&1,1+p)
        score=max(value(k,p) for k,p in hits)
        if not score:continue
        freq=Counter()
        for k,p,n in hist:freq[value(k,p)]+=n
        result=sum(n for v,n in freq.items() if v>score)+(freq[score]+1)/2
        assert by_test[key,j]==result
print('All control checks passed.')
