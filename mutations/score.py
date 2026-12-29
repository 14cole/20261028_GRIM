"""Collapse repeats by source edit, classify controls, list one focused test per survivor."""
from pathlib import Path
import csv,json,collections
from campaign import root,here
def suggested(m):
    f,l,fn=m['file'],m['line'],m['function']
    if f=='geometry.py':
        if l==3025 and m['kind']=='factor':return 'No finite sign change expected for positive scaling of mu/n. Equivalent in ordinary range. Do not test the multiplier.'
        if l==3021:return 'Use a nearly real passive double-negative index at 64 machine eps from the branch cutoff. Check selected root against the limiting absorption branch.'
        if l in [1058,1064]:return 'Call _first_exponent with f(x)=x−0.437 and grid [0.4,0.5]. Assert 0.437 to 1e−8. An interior bisection bias may still converge.'
        if l<=1101 and l>=1084:return 'Unequal 180 and 90 degree sectors with weights 1 and 4. Use the separated sine root for TM, then test grading just at an integer log-depth boundary.'
        if l==1174:return 'Two short collinear pieces before a turn. End one panel halfway through the turn and compare its chord direction to direct interpolation.'
        if l in [1218,1219,1257,1333,1335]:return 'Check both ends of an oblique open card, one welded to epsilon 4. Compare the first two distances on each arm and the TE exponent after rotation and reversal.'
        if l==1438:return 'Translate an almost degenerate closed triangle away from zero. Require unchanged orientation rejection at the area tolerance.'
        if l in [1576,1594]:return 'Two translated sloping segments crossing just above and just below snap tolerance. Check rotated and sign-reversed integer determinant results.'
        if l in [1860,1862]:return 'Two adjacent edges of length just above the weld scale, next vertex at 0.495 of that length. Check the local proximity decision.'
        if l in [1933,1938]:return 'Segments (1,1)→(2,3) and (1,1)→(3,5) overlap. Require rejection and keep it after translation.'
        if l in [1953,1762]:return 'Assert both primitive numbers in a refusal for crossing second primitives. Diagnostic only.'
        if l in [2049,2054]:return 'Set transmitting TM sheet Z=−i eta0/2. Its decay index is 1, bound phase index sqrt(2).'
        if l==2081:return 'Spy on the constant impedance sampling position. If constant, any position gives the same physics.'
        if l in [2278,2281,2283]:return 'Minimum advisory run of equal turns, last chord longest. Check largest L²/(8R) with R from mean adjacent length over angle.'
        if l in [2650,2664,2676,2685]:return 'Linear resistance on two unequal panels of lengths 1 and 3. Normalized centers 0.125 and 0.625, reverse endpoints too. A value always overwritten is equivalent.'
        if l==2840:return 'Two joined card segments. Check TE jump continuity at the common node and distinguish a true free endpoint.'
        if l in [2994,2999]:return 'Set eps=4 and mu=9, check index 6 and scaled transmission flux ratio 9/4 with unequal media.'
        if l in [3006,3245,3327]:return 'Check exact air or PEC scalar. A sign change on zero is normally equivalent.'
        return 'Use probe.py points and material on a sloped non-origin primitive with unequal epsilon and mu. Verify unit and endpoint conversion separately.'
    if 'sheet_dielectric' in f:
        if l in [112,127,128,143]:return 'One TE card perpendicular to a flat epsilon 9, mu 1 face. Test a weld and a 1 micrometer gap. Require a junction limit, repeat with epsilon 4 for acceptance.'
        if l in [410,389]:return 'Solve TE then TM on a 513-row bridge. Count dense assembly and recovery calls, verify the last partial tile against an isolated TM. Rebuilding may preserve fields.'
        if l in [199,217,218,236,248,250,251,252,254]:return 'One card ending on epsilon 4, mu 2. Check TE free-end pins, flux scale 1/4 versus TM 1/2, and pure source type before assembly.'
        return 'One body triangle and one card. Set all integral kernels to zero, check the two half-mass jumps and separate TE/TM source maps.'
    if f=='operators.py':
        if 541<=l<640:
            if '* 0.0' in m['old'] or '- 0.0' in m['old']:return 'Check algebraic equivalence first. Terms multiplied by zero may be unobservable. For the others integrate a lossy P1 self panel as in probe.py.'
            return 'Integrate a single P1 self panel with kL=1.8−0.4i using the split-triangle rule in probe.py. For the stopping bound count series terms near the cutoff.'
        if l<=401 or 1033<=l<=1058:return 'Two translated unequal sloped segments, reverse shared endpoint order. Compare individual S and K entries to direct high-order Duffy quadrature, native off.'
        if 714<=l<=949:return 'Acute touching pair at nonzero displacement and a pole 0.63+0.01i. Check dyadic edge sizes, split count and moment of t³. For endpoint search use distance just below two snap units.'
        if l in [3068,3070,3076]:return 'Enable S and K together and observe the tile budget at exactly one tile. Count complex work arrays. A size-only change can preserve numerical results.'
        if l in [3116,3117,3119]:return 'Translate and rotate equal short panels at 0.999 and 1.001 times the far ratio. Assert routing against exact center distance.'
        if l in [3139,3140]:return 'Use lossy k and two different lengths. Set attenuation at the closest possible distance to 0.999 of the cutoff, then 1.001. Assert far kernel invocation.'
        if l in [2474,3098,3261,3263,3267,3367]:return 'One partial last tile with nonconsecutive row IDs. Compare each destination entry to dense direct element quadrature and check exact tile length.'
        if l in [2639,2642,3242,3244]:return 'Compute W on two nonparallel disjoint P1 segments using analytic mixed normal derivatives, compare all four complex entries.'
        if l in [2671,3208]:return 'One asymmetric oblique segment away from zero. Check the coordinates at the first and last quadrature nodes directly.'
        if l in [3940,3941]:return 'Integrate the constant and cubic on [0,1] at order 8. Expect 1 and 1/4.'
        return 'One panel pair, request unequal observer/source orders 19 and 23, then reverse. Spy on the forwarded orders, including W and the touching +1 rule. Exercise the branch with no higher floor.'
    if 'kernels.py' in f:
        if l in [31,32]:return 'Evaluate sinc and half-derivative at 0.00999 against 60-digit elementary functions. Tiny high-order terms may round away in double precision.'
        if l in [224,226]:return 'Slice IDs [1,3,5] and [5,3,1], compare the selected entries with fancy indexing. A fallback may be equivalent.'
        if l<=294:return 'One vertical P1 segment centered at (2,3), look 45 degrees, k=2.7. Integrate both endpoint hats times exp(ik d·r) analytically or by 32 Gauss nodes.'
        if l==393:return 'Mock exactly TABLE_INTERVALS+1 boundaries. Verify the interval budget accepts the final legal table.'
        if l==427:return 'Sum nbytes of the owned arrays for one table. This is accounting only.'
        return 'Supply a one-interval mock Hankel table with relative error 0.995 times its tolerance, then 1.005. Check endpoints and worst sample against direct Hankel evaluation.'
    if 'polynomial_quadrature' in f:
        if l==580:return 'Shared endpoint mismatch at 64.25 ulps of the larger scale. Check whether the gap is zeroed in the displacement calculation.'
        if l==896:return 'Near-zero projected component at the absolute length-product floor. Compare pass/fail just on either side.'
        if l in [660,662,678]:return 'Apply a translated and scaled linear polynomial to 1,t,t². Verify the transformed coefficients by direct evaluation at three points.'
        if l in [321,323,325,326,339,340,341]:return 'Integrate 1, xy and log|x−y| on the unit square. Exact values 1, 1/4 and −3/2.'
        return 'Use one translated slanted pair on subintervals [0.2,0.6] and [0.4,0.9]. Compare separated, self and reversed shared-corner moments to split-triangle Gauss quadrature.'
    if 'thin_gap' in f:return 'Rotate a nearly parallel thin pair by 45 degrees and offset one end almost a length. Compare qualification to its unrotated version.'
    if 'separation' in f:return 'Use an oblique endpoint projecting onto the middle of a segment. Compare exact point-to-line distance and branch selection just below and above 0.25 and 0.5 lengths.'
    if 'direct_flux' in f:return 'Full hats on either side of the reach−1.01h shortcut. Check selection with a brute-force distance mask and count fast exits.'
    if f=='basis.py':return 'P2 and P3 oblique single-panel moments versus 32 Gauss points, phase spans 0.003 and 2.7. Check requested rule at phase span 251 near the order cap.'
    if 'thin_layer' in f:return 'Check jump bounds for beta 4 and 0.2. Expect (0.75,0) and (0,0.8).'
    return 'P1 segment of length 3 and unit weight. Its mass matrix is [[1,0.5],[0.5,1]].'
def read(names):
    for n in names:
        for row in (here/(n+'.jsonl')).read_text().splitlines():yield json.loads(row)
def summarize():
    cases=list(read(['cases','extra']))
    results={}
    for r in read(['even2','odd2','rev1','more']):
        if r['i'] in results:assert r['status']==results[r['i']]['status']
        results[r['i']]=r
    assert len(results)==len(cases)
    probe={int(x[0]):x[1:] for s in (here/'probe.log').read_text().splitlines() if (x:=s.split()) and x[0].isnumeric()}
    rows=[];seen={};dups=[];same=[]
    for m in cases:
        i=m['i'];r=results[i]
        k=(m['file'],m['line'],m['start'],m['end'],m['new'])
        if k in seen:
            dups.append((i,seen[k]));assert r['status']==results[seen[k]]['status'];continue
        seen[k]=i
        if r['status']=='harness':
            p=root/m['file'];src=p.read_bytes();lines=src.splitlines(keepends=True)
            line=lines[m['line']-1]
            lines[m['line']-1]=line[:m['start']]+m['new'].encode()+line[m['end']:]
            assert compile(src,str(p),'exec')==compile(b''.join(lines),str(p),'exec'),i
            same.append(i);continue
        follow=probe.get(i)
        rows.append(dict(id=i,file=m['file'],line=m['line'],old=m['old'],new=m['new'],kind=m['kind'],status=r['status'],
          tests_run=r['tests'],first_stop=r.get('stop',''),followup=' '.join(follow or []),
          test_or_review=('python mutations/probe.py run '+str(i)+' tests '+follow[0]+'()' if follow else suggested(m)) if r['status']=='survive' else ''))
    for dest,table in [('scores',rows),('survivors',[x for x in rows if x['status']=='survive'])]:
        with (here/(dest+'.csv')).open('w') as out:
            w=csv.DictWriter(out,fieldnames=rows[0].keys());w.writeheader();w.writerows(table)
    print('Repeated',dups,'same compiled code',same)
    print('scored',len(rows),'test executions',sum(x['tests_run'] for x in rows),collections.Counter(x['status'] for x in rows))
    for k in sorted(set(x['kind'] for x in rows)):print(k,collections.Counter(x['status'] for x in rows if x['kind']==k))
    print('Survivors caught by probes',collections.Counter(x['followup'].split()[-1] for x in rows if x['status']=='survive' and x['followup']))
if __name__=='__main__':summarize()
