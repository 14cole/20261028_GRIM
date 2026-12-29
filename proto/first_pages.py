"""Repeat the last part of pages after oblique TM correctly raises."""
from first_run import *
folder=root/'out/first_short'
s=(folder/'compare.py').read_text()
start=s.index('        p=w.analysis_panels',s.index('def pages():'))
stop=s.index("        filler=folder/'filler.csv'",start)
s=s[:start]+"        page('Material Mix')\n"+s[stop:]
a=s.index("        print('D5 TM accepted'")
b=s.index('\n',a)
s=s[:a]+'        try:\n    '+s[a:b]+"\n        except ValueError as ex:print('D5 TM refused',ex)"+s[b:]
(folder/'pages_tail.py').write_text(s)
sub(folder,['pages_tail.py','pages'],'pages_tail',environment(folder),None)
