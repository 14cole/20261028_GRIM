from t1ghost import *
for shape,name,p in [(.23,'high','H'),(.23,'matched','E'),(.23,'matched','H'),(.23,'invisible','H'),(.61,'high','H'),(1.43,'thick','E'),(3.65,'mag','H'),(.61,'mag','E'),(1.43,'high','H'),(3.65,'mag','E')]:
 for N in ([64,100] if shape==.23 else [22,34]):
  for mode in ['local','layer']:job(shape,name,p,mode,N)
