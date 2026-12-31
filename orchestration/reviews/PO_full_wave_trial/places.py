"""Where the scripts of this folder find what they need, from the environment:
PRODUCT  a checkout of main
CSG      a folder with manifold3d (pip install --target), for the CAD-like meshes only
GMSH     a folder with gmsh, for the even meshes only
RWG      a folder with mom.py and rwg.so (sources: orchestration/cross_review/results/fifth_round/scripts/po)"""
import os, sys
for name in ('CSG', 'GMSH', 'RWG', 'PRODUCT'):
    if os.environ.get(name): sys.path.insert(0, os.environ[name])
