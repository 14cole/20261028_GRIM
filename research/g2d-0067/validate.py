from campaign import *
arms['shared']='shared'
controls='xfer_mag xfer_skew xfer_weak xfer_loss xfer_three xfer_p2'.split()
def job(k):
    if k in controls:audit('checked',k,['parent','shared'],kit='extra')
    else:audit('checked',k,['shared'])
if __name__=='__main__':
    many(job,sys.argv[2:] or ['prism','magnet','insert','stack']+controls+[k for k in panel+transfer if k not in {'prism','magnet','insert','stack'}],int(sys.argv[1]))
