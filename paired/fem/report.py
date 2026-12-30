from collect import *
def report():
    for key in ['filled','empty','plain']:
        v=[]
        for job in jobs:
            a,b,c=[np.load(filename(job,z))[key] for z in [43,54,64]]
            v.append([stats(a,b),stats(b,c)])
        arr=np.array(v)
        print(key,'maximum 43-54,54-64 local complex and level change')
        for j in [0,1]:
            for k,pol in enumerate(['HH','VV']):
                print(['43-54','54-64'][j],pol,arr[:,j,k].max(0),[jobs[t] for t in arr[:,j,k].argmax(0)])
if __name__=='__main__':report()
