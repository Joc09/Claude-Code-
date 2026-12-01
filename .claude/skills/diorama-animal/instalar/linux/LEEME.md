# Linux (sesiones en la nube de Claude Code)
blender.org está bloqueado aquí. Se usa Blender como módulo de Python (`bpy` de PyPI) con un envoltorio que imita la línea de comandos:
```
apt-get install -y libegl1 libgl1 libgles2 libosmesa6
uv venv --python 3.13 ~/.venvs/bpy && uv pip install --python ~/.venvs/bpy/bin/python bpy==5.2.5
mkdir -p ~/.club-videos/bin && cp blender blender_bpy.py ~/.club-videos/bin/ && chmod +x ~/.club-videos/bin/blender && ln -sf ~/.club-videos/bin/blender ~/.local/bin/blender
UV_EXE=$(which uv) PY_REQ=3.12 uv run --no-project --python 3.12 <SKILL>/instalar/instalar.py
```
Voz: ElevenLabs llega conectado por el proxy; `voz_ia.py --clave <cualquier texto de 20+ letras>` (el proxy pone la clave real).
