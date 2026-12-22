from campaign import *
def check(k):
    audit('lean_audit',k,['lean'])
def measure(k):
    timepair('pairs',k,3,['parent','lean'])
if __name__=='__main__':
    if sys.argv[1]=='audit':
        many(check,sys.argv[2:] or panel+transfer, int(os.environ.get('LANES',3)))
    elif sys.argv[1]=='measure':
        many(measure,sys.argv[2:] or panel,int(os.environ.get('LANES',4)))
