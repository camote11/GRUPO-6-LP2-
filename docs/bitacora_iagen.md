# Bitácora de uso de IA generativa (consolidada)

Responsable de consolidarla: Integrante 2. Cada integrante anota aquí **todo** uso de IA generativa (código, texto, análisis o revisión) y el Integrante 2 une las tablas antes de la entrega.

## 1. Reglas de registro
- Una fila por interacción relevante, no por cada mensaje.
- Resumir el prompt de forma que se pueda verificar. Si es largo, guardarlo completo en `docs/prompts/<integrante>_<fecha>.md`.
- Nunca pegar claves, tokens ni datos personales en un prompt.
- Anotar siempre qué se verificó y qué se cambió a mano. La IA no es una fuente de datos.

## 2. Integrantes y resumen

| Integrante | Rol | N.º de usos | Herramientas |
|---|---|---|---|
| I1 · Sánchez Cáceres Danuska Brunela | Repositorio, consulta a TMDB y manejo de errores | | |
| I2 · Quinto Pinedo Orlando Alfredo Ruben | Cines, población, expresiones regulares y bitácora | | |
| I3 · Benavides Pezo Jaime Emilio | Procesamiento, métricas, índice de oportunidad y reporte técnico | | |
| I4 · Diaz Pasache Sebastian Mauricio | Gráficos, notebook principal, README y storyboard | | |

## 3. Registro detallado

| ID | Fecha | Integrante | Herramienta y modelo | Objetivo | Prompt (resumen) | Salida obtenida | Qué se verificó | Cambios manuales | Archivo(s) | Estado (aceptado / modificado / descartado) |
|---|---|---|---|---|---|---|---|---|---|---|
| I1-01 | | I1 | | | | | | | | |
| I2-01 | 2026-12-09 | I2 | Claude | Módulos de cines, población y regex | Código de `fetch_cines`, `fetch_poblacion` y `patterns` con zona Lima Metropolitana | Módulos y pruebas | `pytest`; consulta probada en overpass-turbo; población contrastada con INEI | | `src/fetch_cines.py`, `src/fetch_poblacion.py`, `src/patterns.py` | |
| I3-01 | | I3 | | | | | | | | |
| I4-01 | | I4 | | | | | | | | |

## 4. Reflexión de cada integrante (2 a 4 líneas)
- **I1:** ¿Qué errores de la IA detectaste? ¿Qué aprendiste que no habrías hecho solo?
- **I2:**
- **I3:**
- **I4:**

## 5. Declaración final
Declaramos que el uso de IA generativa quedó registrado completo en esta bitácora, que todo el código fue ejecutado y revisado por al menos un integrante distinto de quien lo generó, y que no se compartieron claves ni datos sensibles con herramientas de IA.

| Integrante | Fecha | Conforme |
|---|---|---|
| I1 | | |
| I2 | | |
| I3 | | |
| I4 | | |