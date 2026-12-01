# Linux (sesión en la nube)
blender.org está bloqueado en esta red: Blender se usa como módulo `bpy` (PyPI) con un envoltorio que imita la línea de comandos.
1. `apt-get install -y libegl1 libegl-mesa0 libgl1-mesa-dri libgbm1 libxkbcommon0 libxi6 libxxf86vm1 libxfixes3 libxrender1 libsm6`
2. `uv venv --python python3.13 ~/.venvs/blender-bpy && uv pip install --python ~/.venvs/blender-bpy/bin/python bpy==5.2.5`
3. Copia `blender` y `blender-bpy.py` a `~/.club-videos/bin/` (chmod +x) y corre el instalador con `BLENDER=~/.club-videos/bin/blender UV_EXE=$(which uv) uv run --no-project --python 3.12 instalar/instalar.py`.
4. Voz: ElevenLabs está conectado por el proxy; `voz_ia.py --clave <cualquier texto de 20+ letras>` (el proxy pone la clave real).
Eevee corre en CPU (llvmpipe): más lento que en una Mac.
