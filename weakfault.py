from attack import trial
for name,d in [('card',2),('card',3),('short',1),('film',1),('away',1)]:
    for scale in [.001,.005,.01]:
        trial(name,d,scale,123)
