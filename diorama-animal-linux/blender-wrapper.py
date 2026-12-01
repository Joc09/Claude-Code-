#!/root/.club-videos/bpyenv/bin/python
"""Envoltura: imita la línea de comandos de Blender usando el módulo bpy (Linux sin blender.org)."""
import sys, runpy, traceback
a = sys.argv[1:]
if "--version" in a and "-P" not in a:
    import bpy; print("Blender", bpy.app.version_string.split()[0]); sys.exit(0)
rest = a[a.index("--")+1:] if "--" in a else []
pre = a[:a.index("--")] if "--" in a else a
exitcode = 1 if "--python-exit-code" in pre else 0
import bpy
try:
    if "--python-expr" in pre:
        exec(pre[pre.index("--python-expr")+1], {"__name__": "__main__"})
    for flag in ("-P", "--python"):
        if flag in pre:
            s = pre[pre.index(flag)+1]
            sys.argv = ["blender", *pre, "--", *rest]
            runpy.run_path(s, run_name="__main__")
except SystemExit as e:
    raise
except Exception:
    traceback.print_exc(); sys.exit(exitcode or 1)
sys.exit(0)
