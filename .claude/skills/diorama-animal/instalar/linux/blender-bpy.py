"""Emula la línea de comandos de Blender (-b, --factory-startup, --python-exit-code, --python-expr, -P, --version) con el módulo bpy (Linux)."""
import sys, runpy
args = sys.argv[1:]
if "--version" in args:
    import bpy; print("Blender", bpy.app.version_string); sys.exit(0)
code = 0; expr = None; script = None; rest = []
i = 0
while i < len(args):
    a = args[i]
    if a == "--": rest = args[i+1:]; break
    if a == "--python-exit-code": code = int(args[i+1]); i += 2; continue
    if a == "--python-expr": expr = args[i+1]; i += 2; continue
    if a in ("-P", "--python"): script = args[i+1]; i += 2; continue
    i += 1
import bpy
bpy.ops.wm.read_factory_settings(use_empty=False)
try:
    if expr: exec(compile(expr, "<expr>", "exec"), {"__name__": "__main__"})
    if script:
        sys.argv = [script, "--"] + rest
        runpy.run_path(script, run_name="__main__")
except SystemExit as e:
    raise
except Exception:
    import traceback; traceback.print_exc(); sys.exit(code or 1)
