from compare import HERE,run,a
from aft import new_model
import sys
if __name__=='__main__':
    run(HERE,'aft.npz','A905',new_model(),'generate' in sys.argv[1:])
