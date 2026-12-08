"""Run one script of a project inside freecadcmd: cad.py starts FreeCAD on this file, not on the script.

FreeCAD 26 loads the file it is given as a module by its name, so a project's build.py was taken for the
"build" package that ships inside FreeCAD and never ran. This file has a name nothing else has, and runs the
script named in CAD_SCRIPT by its path, as a program.
"""
import os
import runpy
import sys

path = os.environ["CAD_SCRIPT"]
sys.argv = [path]
here = os.path.dirname(path)
if here not in sys.path:
    sys.path.insert(0, here)
try:
    runpy.run_path(path, run_name="__main__")
finally:
    sys.stdout.flush()
    sys.stderr.flush()
