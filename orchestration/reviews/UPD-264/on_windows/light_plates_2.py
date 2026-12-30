from start import run
ONE = 'light_plates.py'
run((ONE, 'N=-40', 'plates=0'), (ONE, 'EPS=1.02', 'weight=0', 'plates=0,1'), (ONE, 'EPS=1.02', 'plates=0,1'), (ONE, 'DEEP=.15', 'DOME=.1', 'plates=0,1'))
