"""Second hierarchy size, with four end layers and the same eight original corners."""
from fixtures import make,here
import json
x={name:make(name,112,ratio,layers) for name,ratio,layers in [('larger_uniform',1.,0),('larger_quarter',.25,4)]}
(here/'fixtures'/'larger.json').write_text(json.dumps(x,indent=2)+'\n')
