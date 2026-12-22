"""Paired cross-fit control using the same mesh, RHS and validation stream in both arms."""
import os
from run_audit import check,arms
for rep in (0,1):
    for k in (('extreme','pecnear','skew400') if not rep else ('skew400','extreme')):
        check('proj'+str(rep),k,['shared','stable'] if not rep else ['stable','shared'],'proj',rep)
