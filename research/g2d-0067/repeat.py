"""Three assembly threads and a second seed. Independent dense reference each time."""
from validate import audit
for key in ('prism','insert','stack','extreme'):
    audit('repeat',key,['parent','shared'],rep=1,threads=3)
