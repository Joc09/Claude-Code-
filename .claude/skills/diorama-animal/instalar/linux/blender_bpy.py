"""Imita la línea de comandos de Blender usando el módulo bpy (Linux sin blender.org)."""
import sys, runpy
args = sys.argv[1:]
extra = args[args.index("--"):] if "--" in args else []
args = args[:args.index("--")] if "--" in args else args
import bpy
if "--version" in args or "-v" in args:
    print("Blender", bpy.app.version_string); sys.exit(0)
code_exit = 0
i = 0
while i < len(args):
    a = args[i]
    if a == "--python-exit-code": code_exit = int(args[i+1]); i += 2; continue
    if a in ("-P", "--python"):
        sys.argv = [args[i+1]] + extra
        try: runpy.run_path(args[i+1], run_name="__main__")
        except SystemExit as e:
            if e.code not in (None, 0): sys.exit(e.code if isinstance(e.code, int) else code_exit or 1)
        except Exception:
            import traceback; traceback.print_exc(); sys.exit(code_exit or 1)
        i += 2; continue
    if a == "--python-expr":
        sys.argv = ["blender"] + extra
        try: exec(args[i+1], {"__name__": "__main__"})
        except Exception:
            import traceback; traceback.print_exc(); sys.exit(code_exit or 1)
        i += 2; continue
    i += 1
