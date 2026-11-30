"""Regenerate Claude's inputs and copy independent reference fields from the named audit checkout."""
import argparse,sys,shutil
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__);p.add_argument('claude_study',type=Path);a=p.parse_args();root=Path(__file__).resolve().parent
study=a.claude_study.resolve();sys.path.insert(0,str(study));import mixed
for label,scale in [('wedge',1),('mixed',1),('mixed2',2)]:
    src=mixed.wedge_text if label=='wedge' else mixed.text
    for layer in [0,4,8,12]:
        (root/f'claude-fixtures/{label}-L{layer}.geo').write_text(src(scale=scale,layers=layer))
for fn,label in [('ref/wedge_15','wedge'),('mixed_ref/mixed_x1_15','mixed'),('mixed_ref/mixed_x2_15','mixed2'),('mixed_ref/mixed_x1_2.5','small')]:shutil.copyfile(study/f'results/{fn}.npz',root/f'references/claude-{label}.npz')
