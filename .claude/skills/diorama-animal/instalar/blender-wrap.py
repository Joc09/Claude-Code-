"""Emula la línea de comandos de Blender (-b, --factory-startup, -P, --python-expr, --python-exit-code, --version) usando el módulo bpy."""
import sys, os, runpy, traceback
argv = sys.argv[1:]
if "--" in argv:
    i = argv.index("--"); mine, rest = argv[:i], argv[i:]
else:
    mine, rest = argv, []
import bpy
if "--version" in mine or "-v" in mine:
    print("Blender", bpy.app.version_string); sys.exit(0)
code = 0; j = 0; exit_code = 1
while j < len(mine):
    a = mine[j]
    if a == "--python-exit-code": exit_code = int(mine[j+1]); j += 2; continue
    if a in ("-P", "--python"):
        script = mine[j+1]; j += 2
        sys.argv = [sys.executable] + mine + rest
        try: runpy.run_path(script, run_name="__main__")
        except SystemExit as e:
            if e.code not in (None, 0): code = e.code if isinstance(e.code, int) else exit_code
        except Exception: traceback.print_exc(); code = exit_code
        continue
    if a == "--python-expr":
        try: exec(mine[j+1], {"__name__": "__main__"})
        except Exception: traceback.print_exc(); code = exit_code
        j += 2; continue
    j += 1
sys.stdout.flush(); os._exit(code)
