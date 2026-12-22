"""Fresh subprocesses. Reverse each case's entire order for a second round."""
from campaign import *
groups=[['notch','magnet','gap'],['prism','bridge','insert'],['shield','offsetP2','extreme'],['loose','finP3','stack']]
def measure(k,j):
    variants=['parent','solo','half','combo','lean']
    r=j%len(variants)
    v=variants[r:]+variants[:r]
    for i,order in enumerate([v,v[::-1]]):
        for a in order:
            run(Path('time')/k,k,a,f'time{i}{a}')
if __name__=='__main__':
    i=int(sys.argv[1])
    for j,k in enumerate(groups[i]):
        measure(k,4*j+i)
