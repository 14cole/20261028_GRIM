"""Run the verdict and directional warning tests without waiting on unrelated tests."""
from first_run import *
folder=root/'out/first_mut'
s=(folder/'suite_mutations.py').read_text()
a="['test_recipe_search','test_particle_shape','test_changed_setup']"
b="['test_changed_setup.ChangedSetup.test_particles_in_the_layer_plane_stay_limited_to_normal_incidence']"
c="['test_recipe_search.ListedVerdict']"
assert a in s and '"MISS"\',[])' in s
s=s.replace(a,b).replace('"MISS"\',[])','"MISS"\','+c+')').replace("'warning':","'warn-focus':").replace("'pass':","'verdict-focus':").replace("'baseline':('', '', '',[])","'focus':('', '', '',"+b+"+"+c+")")
(folder/'focused.py').write_text(s)
sub(folder,['focused.py','focus','warn-focus','verdict-focus'],'focused',environment(folder))
print((folder/'out/focused.txt').read_text())
