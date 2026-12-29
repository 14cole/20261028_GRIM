"""Summarize outcomes and compare physically equivalent drawings."""
from collections import Counter
from run import CASES
from identities import relative,control
from pathlib import Path
import csv,json,re,numpy as np
# Diagnostic strings corresponding to each frozen defect. Unexpected reasons
# are reported separately and should be reviewed, never assumed correct.
MATCH={
'active_ibc':'negative resistance','active_medium':'gain-sign','bad_csv':'same directory',
'bad_epsilon':'dielectric values must be finite','bad_flag':'positive integer flag',
'bad_ibc_number':'reactance values must be finite','bad_quote':'invalid quoted',
'bad_taper':'IBC kind','bad_title':'title line','break_chain':'not connected',
'cross':'intersection','double_properties':'more than one properties','empty_name':'non-empty',
'empty_segment':'no line primitives','fractional_N':'N must be an integer',
'infinity':'coordinates must be finite','invalid_type':'invalid TYPE',
'long_coordinates':'4 numbers','short_coordinates':'4 numbers',
'long_properties':'5 fields','short_properties':'5 fields',
'missing_ibc':'IBC flag 11 is referenced but not defined',
'missing_material':'pos_mat=12 is referenced but not defined',
'nan':'coordinates must be finite','no_properties':'missing its required properties',
'no_segments':'no segments','off_axis_or_open':'on the rotation axis|open TYPE 2',
'overlap':'overlapping or duplicate','property_first':'before the first',
'reverse_edge':'appears reversed','text_point':'valid numbers','zero_edge':'near-zero length',
'header_mismatch':'two TYPE declarations must match'}
LIMIT=dict(inches=.0001,move=.0001,mirror=.0001,turn=.0001,split=.02,air=.02,
           reciprocity=.005,energy=.02,angle_change=.001,power_error=1e-9)
def evaluate(result):
    checks=[]
    grouped={}
    outcomes=[]
    for i,data in sorted(result.items()):
        case=CASES[i]
        defect,mode,stage=case['defect'],case['mode'],data['stage']
        outcome=stage
        if stage=='solved':
            if defect:outcome='invalid_solved'
            if case['group']!='-1':
                grouped.setdefault((case['group'],mode),{})[case['action']]=data
            checks.append((i,mode,'both','power_error',data['power_error']))
        elif stage not in ('crash','hung'):
            if not defect:outcome='valid_refused'
            elif re.search(MATCH[defect],data['error'],re.I):outcome='correct_refusal'
            else:outcome='wrong_reason'
        outcomes.append((i,case['seed'],mode,defect or case['action'],stage,outcome))
        if outcome not in ('correct_refusal','solved'):
            print('review',i,defect,outcome,data.get('error','')[:140])
    with open('outcomes.csv','w',newline='') as f:
        csv.writer(f,lineterminator='\n').writerows([('id','seed','mode','case','stage','outcome'),*outcomes])
    print('counts',Counter((r[2],r[5]) for r in outcomes))
    print('stages',Counter(r[4] for r in outcomes))
    for (group,mode),pairs in grouped.items():
        if 'base' not in pairs:continue
        base=pairs['base']
        for pol in ('VV','HH'):
            def values(record,key=pol):
                a,b=record[key]
                return np.array(a)+1j*np.array(b)
            if mode=='2d':
                for name,error in base[pol+'_laws'].items():
                    checks.append((base['id'],mode,pol,name,error))
                if group=='0':print('fault',pol,control(values(base,pol+'_matrix')))
            orig=values(base)
            angle=np.deg2rad(np.arange(len(orig))*15)
            shift=(-.023*np.cos(angle) if mode=='bor' else .017*np.cos(angle)-.023*np.sin(angle))
            for action,d in pairs.items():
                if action=='base':continue
                target=orig
                if action=='move':target=orig*np.exp(4j*np.pi*shift/.299792458)
                if action=='turn':target=np.roll(orig,6)
                if action=='mirror':target=orig[::-1] if mode=='bor' else orig[-np.arange(len(orig))]
                checks.append((d['id'],mode,pol,action,relative(values(d),target)))
    levels=[]
    for i,mode,pol,name,v in checks:
        levels.append((i,mode,pol,name,v,LIMIT[name],int(v<=LIMIT[name])))
        if not v<=LIMIT[name]:print('law miss',levels[-1])
    with open('laws.csv','w',newline='') as f:
        csv.writer(f,lineterminator='\n').writerows([('id','mode','pol','test','error','limit','pass'),*levels])
    for mode in ('2d','bor'):
        for name in LIMIT:
            vals=[r[4] for r in levels if r[1]==mode and r[3]==name]
            if vals:print(mode,name,'n',len(vals),'max %.7g'%max(vals))
    print('passed',sum(x[-1] for x in levels),'of',len(levels))
if __name__=='__main__':
    file=Path('results.jsonl')
    items=list(map(json.loads,file.open()))
    assert len(items)==len(set(d['id'] for d in items))==10000
    evaluate({d['id']:d for d in items})
