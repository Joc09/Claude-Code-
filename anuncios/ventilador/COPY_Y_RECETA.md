# CR01 · Ventilador humidificador · Ángulo: el calor no te deja dormir

## Copy para Meta
- **Texto principal (106 caracteres):** ¿El calor no te deja dormir y el abanico solo bota fogaje? Brisa fresca con bruma de agua para tus noches.
- **Título (28 caracteres):** Duerme más fresco esta noche

## Guion en pantalla (11 s, 3D)
| Tiempo | Escena 3D | Texto |
|---|---|---|
| 0–0.9 s | Gancho visual: termómetro que se dispara al rojo, con temblor y pulso de calor | ¿EL CALOR NO TE DEJA DORMIR? |
| 0.9–2.7 s | Persona acostada sudando; el abanico viejo le tira ondas naranjas de aire caliente | (sigue el gancho) |
| 2.7–4.2 s | Primer plano de la cara sudando, mano en la frente | ¿Y EL ABANICO SOLO BOTA FOGAJE? |
| 4.2–7.2 s | El ventilador humidificador se enciende: destello frío, bruma, todo pasa a azul | BRISA FRESCA CON BRUMA DE AGUA → PARA DORMIR MÁS FRESCO |
| 7.2–11 s | Toma de héroe del ventilador | ¿ES TU PRIMERA COMPRA? TIENES UN DESCUENTO ESPECIAL · Disponible solo hasta hoy · TOCA LA PANTALLA Y DESCÚBRELO |

Sin precio, sin «compra ahora», sin mencionar ciudades. No promete grados ni compara con aire acondicionado.

## RECETA CR01
```
RECETA CR01
Producto: Ventilador humidificador portátil (BG2 Online)
Cliente ideal: personas en clima caliente que duermen mal por el calor (sin mencionar ciudad)
Dolor / resultado: el calor no te deja dormir y el abanico solo bota fogaje → brisa fresca con bruma de agua
Gancho: ¿El calor no te deja dormir? + gancho visual del termómetro al rojo
Estilo: animación 3D (Blender), noche cálida naranja → fresca azul; Inter Black con contorno negro; acento cian #5BCEEE + negro + blanco; logo BG2 arriba a la izquierda
CTA: ¿Es tu primera compra? Tienes un descuento especial · Disponible solo hasta hoy · Toca la pantalla y descúbrelo
Base: final/BASE_9x16.mp4
```

Archivos: `final/CR01_calor-no-deja-dormir_9x16.mp4`, `final/CR01_calor-no-deja-dormir_4x5.mp4`, `final/BASE_9x16.mp4`.
Rehacer: `render.sh` (escena 3D, `escena3d.py`) y luego `python3 componer.py` (textos, efectos y videos).
