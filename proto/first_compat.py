"""Rerun archive cases whose old reproduction assumes an unfixed defect.
Only alter drivers in scratch. Reuse original selectors otherwise."""
from first_run import *
folder=root/'out/first'
s=(folder/'compare.py').read_text()
old="""            i=np.where((z.imag[:-1]>0)&(z.imag[1:]<0))[0][0]
            f=x[i]-(x[i+1]-x[i])*z[i].imag/(z[i+1]-z[i]).imag
            print(x[i:i+2],z[i:i+2])"""
new="""            # Locate the false null as it was with the original two requested rows.
            f=x[0]-(x[-1]-x[0])*z[0].imag/(z[-1]-z[0]).imag"""
assert old in s
s=s.replace(old,new)
old="""                print('actual attachment',ghost.ibcs_entries,_load_impedance_csv(str(stub.parent/path.name)).sample(10))"""
new="""                print('changed attachment after No',ghost.ibcs_entries,(stub.parent/path.name).exists())
                assert not (stub.parent/path.name).exists()
                path.write_text(previous)
                host.attach_to_ghost_button.click()
                print('restored attachment',ghost.ibcs_entries,(stub.parent/path.name).exists())"""
assert old in s
s=s.replace(old,new)
(folder/'adapted.py').write_text(s)
for part in sys.argv[1:] or ['handoff','H']:
    sub(folder,['adapted.py',part],'adapted-'+part,environment(folder))
