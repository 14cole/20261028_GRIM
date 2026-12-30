"""Candidate-level pooling after scoring every design, with refusal on ties
or any leave-one-scramble-out winner change. Does not certify probability.
Inputs are the complete independently rescored trial arrays."""
import json
from pathlib import Path
from statistics import mean
def winner(rows):
    means=[mean(column) for column in zip(*rows)]
    best=min(means)
    return means.index(best) if means.count(best)==1 else None
def stable(rows):
    best=winner(rows)
    if best is None:return None
    if any(winner(rows[:i]+rows[i+1:])!=best for i in range(len(rows))):return None
    return best
if __name__=='__main__':
    data=json.load(open('cases/optyield.json'))
    trials=json.load(open('cases/optyield_trials.json'))
    for n in data['budgets']:
        for repeats in [4,8,16]:
            results=[]
            for j in data['plans']:
                pool=[q for q in trials if q['plan']==j['name'] and q['n']==n and q['seed'] in data['seeds']]
                for i in range(0,len(pool),repeats):
                    values=[q['fail'] for q in pool[i:i+repeats]]
                    selected=stable(values)
                    results.append('unresolved' if selected is None else 'right' if selected==pool[0]['best'] else 'wrong')
            print(repeats,'x',n,[(label,results.count(label)) for label in ['right','wrong','unresolved']])
