from blind import *
base=cases['bulk']
bad=[('gap', [bulk(box[:-1])]),('bow',[bulk(box[[0,2,1,3,4]])]),
     ('mismatch',base+[(5,0,2,1,core)]),
     ('reversed',[bulk(box[::-1])]),
     ('outer',[(5,0,1,2,core)]),
     ('flip',[bulk(box[:3]),(3,0,2,0,box[2:])])]
good=[('split', [bulk(box[:3]),bulk(box[2:])]),('void',base+[bulk(core[::-1])]),
      ('reverse5',base+[(5,0,2,1,core[::-1])])]
for name,items in bad+good:
    run('drawing'+name,geo(items))
csv=Path('bulk.csv').read_text()
tests={'dupe':csv+'1.20,1,0,1,0\n','extra':csv.replace('IMAG\n','IMAG,extra\n'),
       'unit':csv.replace('(GHz)',''),'gain':csv.replace('-0.10','0.1'),
       'invalid':csv.replace('2.3','nan'),'outside':csv.replace('0.8','1.1'),
       'header':csv.replace('EPS REAL','eps-r real').replace('MU IMAG','relative_permeability[imag]'),
       'bom':'\ufeff# input\r\n'+csv.replace('\n','\r\n')}
for key,data in tests.items():
    Path(key+'.csv').write_bytes(data.encode())
    run('csv'+key,geo(base,-64,{1:key+'.csv'}))
for name,items in [('box',cases['box']),('bulk',base),('nested',cases['nested'])]:
    for fn in [bi,bc,s.solve_bistatic_rcs_2d_survey]:
        r=run('segments'+name+fn.__name__,geo(items),fn)
        if r: print(name,len(items),r['metadata'].get('segment_count'))
run('touchHH',geo(cases['touch'],-64),s.solve_monostatic_rcs_2d_single_polarization,polarization='TM')
