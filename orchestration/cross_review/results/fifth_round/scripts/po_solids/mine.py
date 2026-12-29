"""mine.py TREE WHAT SCRIPT ARGS: one of my scripts with the trial change"""
import sys
me=__import__('os').path.dirname(__import__('os').path.abspath(__file__)); sys.path.insert(0,me); tree,what,script,args=sys.argv[1],sys.argv[2],sys.argv[3],sys.argv[4:]; sys.argv=['x',tree]
import fixed
if what!='none': fixed.use(*what.split('+'))
sys.argv=[script,tree,*args]; exec(compile(open(f'{me}/{script}').read(),script,'exec'))
