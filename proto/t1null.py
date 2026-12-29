from t1ghost import *
for shape,name,p,N in [('foil','matched','H',44),('foil','mag','E',44),(.23,'mag','H',100)]:
 for mode in ['local','layer']:job(shape,name,p,mode,N)
