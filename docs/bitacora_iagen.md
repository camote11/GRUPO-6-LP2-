# Bitácora de uso de IA generativa

Proyecto: Oferta de cines por distrito + cartelera vigente (Lima Metropolitana).

## 1. Cómo usamos la IA generativa
- El equipo definió la problemática, los roles, las fuentes de datos y las decisiones técnicas. La IA fue un apoyo: borradores, explicación de errores, sugerencias cuando el código no corría y ayuda para verificar resultados.
- Ningún código se integró a la rama sin que su autor lo ejecutara, lo revisara y lo validara en su propio equipo.
- Cada registro indica qué se pidió, qué respondió la IA, qué decisión se tomó, qué cambió el equipo y cómo se verificó.
- No se compartieron claves ni datos personales con ninguna herramienta de IA.

## 2. Resumen por integrante

| Integrante | Rol | N.º de usos | Herramienta |
|---|---|---|---|
| I1 · Sánchez Cáceres Danuska Brunela | Repositorio, consulta a TMDB y manejo de errores | [completar] | [completar] |
| I2 · Quinto Pinedo Orlando Alfredo Ruben | Cines, población, expresiones regulares y bitácora | 3 | Claude (Anthropic) |
| I3 · Benavides Pezo Jaime Emilio | Procesamiento, métricas, índice de oportunidad y reporte técnico | [completar] | [completar] |
| I4 · Diaz Pasache Sebastian Mauricio | Gráficos, notebook principal, README y storyboard | 4 | Gemini (Google) |

## 3. Registro detallado

### Integrante 1 · Sánchez Cáceres Danuska Brunela
[completar usos, o escribir "No se usó IA generativa"]

### Integrante 2 · Quinto Pinedo Orlando Alfredo Ruben
Herramienta: Claude (Anthropic).

**I2-01 · Fuente de los cines** · Fecha: 2026-12-09
- **Pedido:** reemplazar Google Places, que puede dar `REQUEST_DENIED`, por otra fuente.
- **Respuesta de la IA:** comparó Overpass (OSM) con Places API (New).
- **Decisión:** aceptada. Elegimos Overpass porque no pide clave y su licencia es ODbL.
- **Verificación:** la consulta se probó en overpass-turbo.

**I2-02 · Módulos `fetch_cines.py`, `fetch_poblacion.py` y `patterns.py`** · Fecha: 2026-12-09
- **Pedido:** un borrador con manejo de errores, `osm_id` único, metadatos, dos regex y pruebas en pytest.
- **Respuesta de la IA:** una primera versión que no encajaba con el `http_client.py` de I1.
- **Decisión:** la primera versión se rechazó y se rehízo sobre el `ClienteAPI` real; el resultado quedó como modificada.
- **Cambios del equipo:** zona Lima Metropolitana, `Cercado de Lima`, código en `src/` y pruebas en `tests/`.
- **Verificación:** `pytest`, y población contrastada con INEI.

**I2-03 · Errores y documentación** · Fecha: 2026-12-09
- **Pedido:** entender el error "Python was not found", ubicar `tests/` y revisar el README y el diccionario de datos.
- **Respuesta de la IA:** explicó el error y los pasos para arreglarlo, la estructura de carpetas y borradores de texto.
- **Decisión:** aceptada. Se corrigieron los problemas correspondientes
- **Verificación:** se uso la terminal (Power Shell) para la lectura de datos

### Integrante 3 · Benavides Pezo Jaime Emilio
[completar usos, o escribir "No se usó IA generativa"]

### Integrante 4 · Diaz Pasache Sebastian Mauricio
Herramienta: Gemini (Google).

**I4-01 · Adaptar `plots.py` y arreglar el mapa** · Fecha: 2026-12-10
- **Pedido:** adaptar `plots.py` a las columnas reales del proyecto, ajustar las etiquetas y arreglar el mapa de Folium (quitar el warning de CartoDB y los `nan` de los popups).
- **Respuesta de la IA:** cambios de columnas y etiquetas, y la corrección del mapa.
- **Decisión:** aceptada.
- **Verificación:** ejecuté el código en mi PC, lo revisé y lo validé antes de pasarlo a la rama.

**I4-02 · Errores de red y timeouts en `analisis_principal.ipynb`** · Fecha: 2026-12-10
- **Pedido:** manejar los errores de red y los timeouts de Overpass y TMDB.
- **Respuesta de la IA:** propuso una caché local y una consulta de respaldo por `bbox`.
- **Decisión:** aceptada.
- **Verificación:** ejecuté el notebook en mi PC, lo revisé y lo validé antes de pasarlo a la rama.

**I4-03 · Borrador de `processing.py` y sus pruebas en pytest** · Fecha: 2026-12-10
- **Pedido:** un borrador de `processing.py` y de sus pruebas para ir probando el flujo completo, y corregir el filtro de votos.
- **Respuesta de la IA:** el borrador y la corrección del filtro, para que los estrenos sin reseñas no bajen la mediana a 0.
- **Decisión:** modificada. El borrador filtraba mal y se corrigió el filtro de votos.
- **Nota:** `processing.py` es el módulo asignado a I3; el borrador sirvió para probar el flujo completo.
- **Verificación:** ejecuté el código y las pruebas en mi PC, los revisé y los validé antes de pasarlos a la rama.

**I4-04 · Revisión del README e interpretaciones finales** · Fecha: 2026-12-11
- **Pedido:** revisar y completar el `README.md` y las interpretaciones finales de los gráficos con las cifras obtenidas.
- **Respuesta de la IA:** revisión y propuesta de redacción de las interpretaciones.
- **Decisión:** aceptada.
- **Verificación:** revisé el texto y lo validé en mi PC antes de pasarlo a la rama.

## 4. Ejemplos de verificación de respuestas de la IA
1. **I2:** la primera versión de los módulos de cines usaba una clase que no existía en el código de I1. Se detectó al integrarla y se rehízo sobre el `ClienteAPI` real.
2. **I4:** el borrador de `processing.py` filtraba mal las películas con pocos votos: los estrenos sin reseñas bajaban la mediana a 0. Se corrigió el filtro y se comprobó ejecutando el código y las pruebas en pytest antes de pasarlo a la rama.

## 5. Reflexión sobre autoría y responsabilidad
- **I1:** [completar]
- **I2:** Usé Claude como apoyo para borradores y para entender errores. La primera versión no encajaba con el código del equipo y la rechazamos. Las decisiones fueron del equipo y yo explico mis módulos.
- **I3:** [completar]
- **I4:** Usé Gemini como apoyo para adaptar los gráficos, manejar errores de red, probar el flujo y revisar la documentación. Todo el código lo ejecuté, revisé y validé en mi PC antes de pasarlo a la rama, y soy responsable de explicarlo en la sustentación.
