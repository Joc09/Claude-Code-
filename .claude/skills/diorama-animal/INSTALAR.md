# Instalar «diorama-animal» (Mac y Windows)

> **Ya no hace falta seguir esto a mano.** Un solo comando instala todo: Mac `bash instalar/instalar.sh` · Windows
> `powershell -NoProfile -ExecutionPolicy Bypass -File instalar\instalar.ps1` (desde la carpeta de la skill). Esta guía queda
> por si algo falla y hay que arreglarlo a mano.

Todo se dibuja en tu computadora: Blender hace el mundo 3D y Python le pone textos, tarjetas y audio. Lo único de pago es la voz
(ElevenLabs). Whisper (verifica la voz) corre local y gratis: la primera vez baja su modelo (~1.6 GB) y después funciona sin internet.

**Requisitos:** Python **3.12** (o 3.11), **Blender 4.2 o superior** (probado con 4.2 LTS y 5.2), ~8 GB libres (~3 GB de capas por video),
16 GB de RAM recomendados y una tarjeta gráfica con drivers al día (Blender Eevee la usa también sin ventana).
No hace falta ser administrador en ningún paso (salvo el instalador de Blender en Windows, que tiene alternativa portátil).

## 1 · Python

**Mac**
- Sin contraseña de administrador (recomendado): `curl -LsSf https://astral.sh/uv/install.sh | sh` y luego `~/.local/bin/uv python install 3.12`.
  Queda en `~/.local/bin/python3.12`.
- O el instalador de <https://www.python.org/downloads/macos/> (pide la contraseña de la Mac). **Después** abre
  `/Applications/Python 3.12/Install Certificates.command`: sin eso la conexión con ElevenLabs falla con `CERTIFICATE_VERIFY_FAILED`.

**Windows 10/11**
- `winget install -e --id Python.Python.3.12 --scope user` (sin administrador).
- O el instalador «Windows installer (64-bit)» de <https://www.python.org/downloads/windows/> → **Install Now** (se instala solo para tu
  usuario) y marca «Add python.exe to PATH».
- **PC con procesador ARM** (Snapdragon / Copilot+): instala la versión **x64**, no la ARM64 (`winget … --architecture x64`).
  OpenCV no tiene versión ARM64 para Windows y `pip` falla con «No matching distribution».
- Usa siempre `py -3.12`: el `python` que trae Windows de fábrica solo abre la Microsoft Store.

## 2 · Blender

**Mac**
- Descarga el .dmg de <https://www.blender.org/download/> y arrastra Blender a **Aplicaciones** (o `brew install --cask blender`).
  Sin contraseña de administrador: arrástralo a la carpeta **Aplicaciones de tu usuario** (`~/Applications`); el kit también lo busca ahí.

**Windows 10/11**
- `winget install -e --id BlenderFoundation.Blender` (o el instalador .msi de <https://www.blender.org/download/>; pide administrador).
  Queda en `C:\Program Files\Blender Foundation\Blender X.Y\blender.exe`; si tienes varias versiones, el kit usa la más nueva.
- Sin administrador: baja el **.zip portátil** de la misma página, descomprímelo en una carpeta corta (p. ej. `C:\Blender`) y apunta el kit a
  su `blender.exe` con `setx BLENDER C:\Blender\blender-5.2.2-windows-x64\blender.exe` (sin comillas; cierra y abre Claude Code).
- Steam también sirve (`…\Steam\steamapps\common\Blender`). Siempre `blender.exe`, nunca `blender-launcher.exe`.

**En los dos:** si Blender está en otro lugar, pon la ruta en la variable `BLENDER` o en `perfil.json → "blender"`. En `perfil.json` escribe la
ruta de Windows con `/` (`"C:/Blender/blender.exe"`): una `\` suelta rompe el archivo. Un solo Blender a la vez: si lo tienes abierto, el
motor espera a que lo cierres.

## 3 · ffmpeg

No hace falta instalar nada: `requirements.txt` trae `imageio-ffmpeg`, que incluye un ffmpeg para Mac (Apple e Intel) y Windows, y el kit
lo usa solo si no encuentra otro. Si prefieres uno propio:
- **Mac, sin Homebrew:** un ffmpeg estático (por ejemplo de <https://evermeet.cx/ffmpeg/>). Bájalo con `curl` (así macOS no lo pone en
  cuarentena), `chmod +x ffmpeg` y déjalo en `~/.local/bin/` o apúntalo con la variable `FFMPEG=/ruta/ffmpeg`.
- **Windows:** `winget install -e --id Gyan.FFmpeg` (sin administrador). Queda en el PATH de las terminales **nuevas**: cierra y vuelve a abrir
  Claude Code. O el zip «ffmpeg-release-essentials» de <https://www.gyan.dev/ffmpeg/builds/> descomprimido en `C:\ffmpeg` y
  `setx FFMPEG C:\ffmpeg\bin\ffmpeg.exe` (sin comillas).

## 4 · Entorno virtual y paquetes

Siempre en el disco interno (en un disco externo exFAT `pip` falla). Desde la carpeta de la skill (la que tiene `requirements.txt`):

**Mac** (Terminal)
```bash
python3.12 -m venv ~/.venvs/diorama-animal
PY=~/.venvs/diorama-animal/bin/python
$PY -m pip install --upgrade pip
$PY -m pip install -r requirements.txt
```

**Windows** — lo que corre Claude Code (Git Bash):
```bash
py -3.12 -m venv "$HOME/.venvs/diorama-animal"
PY="$HOME/.venvs/diorama-animal/Scripts/python.exe"
"$PY" -m pip install --upgrade pip
"$PY" -m pip install -r requirements.txt
```
Si lo haces tú a mano en PowerShell:
```powershell
py -3.12 -m venv "$HOME\.venvs\diorama-animal"
$PY = "$HOME\.venvs\diorama-animal\Scripts\python.exe"
& $PY -m pip install --upgrade pip
& $PY -m pip install -r requirements.txt
```
La única diferencia entre sistemas es dónde queda Python: `.venvs/diorama-animal/bin/python` en Mac y `.venvs\diorama-animal\Scripts\python.exe` en Windows.
Si al importar algo sale «DLL load failed»: `winget install -e --id Microsoft.VCRedist.2015+.x64` y vuelve a probar.

**Whisper:** en Mac con chip Apple se instala `mlx-whisper` (GPU); en Mac Intel y en Windows, `faster-whisper` (CPU). En Windows con tarjeta
NVIDIA y CUDA 12 + cuDNN 9 instalados puedes usar la GPU con `setx WHISPER_CUDA 1` (sin eso va en CPU: con una NVIDIA sin cuDNN el
proceso se cerraría sin avisar). El modelo se guarda en `~/.cache/huggingface` (Windows: `C:\Users\<tú>\.cache\huggingface`). Si tu usuario de
Windows tiene acentos o ñ y Whisper no abre el modelo: `setx HF_HOME C:\hf` y abre una terminal nueva.

## 5 · Clave de ElevenLabs
Copia `env.ejemplo` como `.env` dentro de la carpeta de la skill (Mac/Git Bash: `cp env.ejemplo .env`) y pega tu clave después del `=`
con TextEdit o el Bloc de notas. Nunca la pegues en el chat.

## 6 · Prueba (sin voz, no gasta nada)
Desde la carpeta de la skill:
```bash
cp -R ejemplos/burro ~/prueba-diorama-animal
"$PY" motor/variantes/burro/motor.py ~/prueba-diorama-animal capas --escala .5 --samples 6 --frames 30,600     # Blender (unos segundos o minutos)
"$PY" motor/variantes/burro/motor.py ~/prueba-diorama-animal prueba 1 20
```
Debe salir `~/prueba-diorama-animal/revision/prueba.jpg`. Si dice «No encuentro Blender», vuelve al paso 2.

## Render largo
El render final de Blender va por bloques y no hay que vigilarlo. En Mac, para que no se duerma: `caffeinate -dims "$PY" … capas`.
En Windows no hace falta nada (ahí no existe `caffeinate`): el motor le pide a Windows que no se suspenda mientras corre Blender;
deja la laptop conectada. Con 16 GB de RAM cierra otras apps pesadas (Blender + composición no deben pasar del 80 %).

## Dónde guardar tus proyectos
En una carpeta corta de tu disco: `~/reels` (Mac) o `C:\Users\<tú>\reels` (Windows). En Windows, **fuera de OneDrive** (el Escritorio y
Documentos suelen estar dentro): OneDrive bloquea archivos mientras los sube y ffmpeg o Blender fallan con «Permission denied». Lo mismo si
el video final está abierto en un reproductor al volver a renderizar: ciérralo.

## Estado de Windows
Revisado para Windows 10/11 el 16 nov 2026: núcleo (textos y JSON en UTF-8, salida en UTF-8, rutas con acentos o apóstrofo, tope de RAM,
Whisper en CPU) y código propio del kit (Blender se busca solo en `Program Files`, Steam o la ruta que le des, con o sin comillas; imágenes
con acentos en la ruta; la PC no se suspende durante el render; Blender 4.2–4.5 y 5.x). Probado en Mac con Blender 4.2 LTS y 5.2
(mismos cuadros que antes). **En una PC con Windows todavía no se ha corrido de punta a punta:** si algo falla, Claude debe leer el error
y arreglarlo.
