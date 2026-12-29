from t1ghost import *
for shape,name,p,N in [(.23,'high','H',128),('strip','thick','H',46),('foil','thick','H',44),('fins','thick','H',40)]:
 for mode in ['local','layer']:job(shape,name,p,mode,N)
