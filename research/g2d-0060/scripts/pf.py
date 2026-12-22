import sys,cProfile,pstats,io,run
p=cProfile.Profile();p.enable();F,m,w=run.call(sys.argv[1],float(sys.argv[2]),'compressed',1,float(sys.argv[3]));p.disable()
o=io.StringIO();st=pstats.Stats(p,stream=o);st.sort_stats('tottime').print_stats('nested|linalg|einsum|multiply|special',22);print(sys.argv[1],'wall %.0f'%w,{k:round(v,1) for k,v in m['runtime_profile']['stage_seconds'].items() if 'nested' in k});print('\n'.join(l[:130] for l in o.getvalue().splitlines() if l.strip())[-3200:])
