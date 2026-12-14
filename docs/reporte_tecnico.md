# Reporte técnico

**Proyecto:** Oferta de cines por distrito y cartelera vigente en Lima Metropolitana  
**Grupo 6 · Lenguaje de Programación II · UNALM 2026-II**  
**Responsable del reporte:** Integrante 3

## 1. Flujo general

El prototipo apoya al área de marketing de una cadena de cines o distribuidora a decidir **en qué distritos concentrar una campaña promocional** y **qué películas o géneros promocionar**.

| Etapa | Módulos | Responsable |
|---|---|---|
| Obtención | `http_client.py`, `fetch_tmdb.py` (cartelera de Perú) | Integrante 1 |
| Obtención y regex | `fetch_cines.py` (OpenStreetMap), `fetch_poblacion.py` (INEI), `patterns.py` | Integrante 2 |
| Procesamiento e integración | `processing.py` | Integrante 3 |
| Visualización | `plots.py` y notebook principal | Integrante 4 |

`processing.py` recibe tres tablas (`peliculas_df`, `cines_df`, `distritos_df`) y, mediante `ejecutar_pipeline_procesamiento()`, entrega al notebook nueve tablas limpias, integradas y resumidas. El módulo se reescribió a partir de un borrador inicial, manteniendo los mismos nombres de funciones, tablas y columnas que ya usaban el notebook y `plots.py`.

## 2. Etapas del procesamiento

| Etapa | Funciones | Operaciones de pandas |
|---|---|---|
| 1. Limpieza | `limpiar_peliculas`, `limpiar_cines`, `marcar_duplicados_cercanos` | `drop_duplicates`, `dropna`, `to_datetime`, `to_numeric`, `str.strip`, `map`, `where` |
| 2. Integración | `integrar_distritos_cines`, `contar_cines_por_distrito`, `cines_sin_cruce` | `groupby` + `agg`, `merge`, `isin`, `fillna` |
| 3. Métricas | `calcular_indice_oportunidad` | columnas calculadas, `cut`, `sort_values` |
| 4. Resúmenes | `resumen_por_zona`, `resumen_cadenas`, `resumen_generos`, `top_peliculas` | `groupby`, `value_counts`, `explode`, filtros |

## 3. Decisiones de procesamiento

1. **Calificación válida con mínimo de 5 votos (`MIN_VOTOS`).** TMDB asigna 0.0 a los estrenos sin reseñas. Si se promediaran, bajarían la nota de su género sin razón. Por eso `calificacion_valida` conserva la nota solo si la película tiene 5 votos o más y deja `NaN` en el resto; `mean` y `median` ignoran esos vacíos. Los estrenos sí se cuentan en la frecuencia de géneros.
2. **Duplicados en dos niveles.** Primero se eliminan los repetidos por `movie_id` y `osm_id`. Además, en OpenStreetMap un mismo cine puede estar registrado como punto y como edificio con distinto `osm_id`. Se marca `posible_duplicado` cuando dos cines tienen el mismo nombre y están a menos de 150 m (`RADIO_DUPLICADO_M`), calculando la distancia con la fórmula de haversine. **Por defecto solo se marcan, no se eliminan**, para revisarlos antes de alterar los conteos; se pueden descartar con `quitar_duplicados_cercanos=True`.
3. **Cines sin coordenadas se eliminan**, porque no pueden ubicarse en el mapa ni compararse por distancia.
4. **Booleanos leídos desde CSV.** Cuando los datos vienen de un archivo de caché, `True`/`False` pueden llegar como texto. Se convierten con `a_booleano`, porque `astype(bool)` transforma el texto `"False"` en `True` y haría contar un cineclub como cine comercial.
5. **Solo cines comerciales cuentan como oferta.** Con la columna `es_cine_comercial` (regex del Integrante 2) se excluyen cineclubs, escuelas y museos. El filtro se aplica una sola vez, en `ejecutar_pipeline_procesamiento`, antes de integrar.
6. **Cruce por clave normalizada.** El `merge` entre población y cines usa el distrito sin tildes, en mayúsculas y con espacios simples (`normalizar_clave`), para que "San Isidro" y "SAN ISIDRO " coincidan. Se usa `how="left"` para conservar los distritos sin cines (quedan con 0) y `validate="one_to_one"` para detectar distritos repetidos.
7. **Validaciones que detienen el proceso.** Si la población de un distrito no es un número positivo, o si un distrito aparece dos veces, se lanza un `ValueError` con un mensaje claro en lugar de producir resultados incorrectos.
8. **Cines que no cruzan.** Los cines cuyo distrito no está en la tabla de población no se pierden en silencio: quedan en la tabla `cines_sin_cruce`.
9. **Cobertura por zona con totales.** En `resumen_por_zona`, la cobertura se calcula como total de cines entre población total de la zona, no como promedio de coberturas distritales, para que un distrito pequeño no pese igual que uno de un millón de habitantes.

## 4. Índice de oportunidad y prioridad

```
cines_por_100k     = num_cines / poblacion × 100 000
hab_por_cine       = poblacion / (num_cines + 1)
indice_oportunidad = hab_por_cine / máx(hab_por_cine) × 100
```

- El `+1` evita dividir entre cero en distritos sin cines.
- El índice va de 0 a 100: el distrito con más habitantes por cine vale 100 y el resto se mide en relación con él. Un índice alto indica mucho público potencial por cada sala, es decir, donde una campaña promocional tiene más personas por alcanzar.
- **Prioridad** (`pd.cut` con `right=False`): **Alta** desde 50, **Media** desde 15 y hasta menos de 50, **Baja** por debajo de 15 (`UMBRAL_ALTA`, `UMBRAL_MEDIA`).
- **Ranking:** de mayor a menor índice; en caso de empate, primero el distrito más poblado.

**Ejemplo con la última corrida del notebook:** San Juan de Lurigancho (1 038 495 habitantes y 2 cines comerciales) tiene 346 165 habitantes por cine y obtiene el índice 100. Ate (599 196 habitantes y 2 cines) tiene 199 732 y obtiene 57.70. Ambos quedan en prioridad alta.

## 5. Supuestos

- La población distrital del INEI (Censo 2017) representa el público potencial; no se consideran ingresos, edad ni hábitos de consumo.
- Todos los cines pesan igual en el conteo, porque el número de pantallas casi no está registrado en OpenStreetMap.
- El distrito de cada cine es el que asigna la consulta a OpenStreetMap del Integrante 2.
- La cartelera de TMDB para Perú es la misma para todos los distritos.

## 6. Limitaciones

- **El índice es relativo.** Compara solo los 12 distritos estudiados entre sí; si se agregan o quitan distritos, los valores cambian.
- **Cobertura de OpenStreetMap.** Si un cine no está mapeado, su distrito aparece con más oportunidad de la real. En la última corrida se descargaron 46 locales, de los cuales 42 se consideraron comerciales.
- **Movilidad entre distritos.** No se considera que las personas viajan a cines de otros distritos, por ejemplo a un centro comercial cercano.
- **Ubicación en centros comerciales.** La columna `cines_en_mall` depende de que el nombre o la dirección mencionen el centro comercial; en la última corrida resultó en 0 para todos los distritos.
- **Duplicados por heurística.** Dos sedes distintas con el mismo nombre a menos de 150 m se marcarían como duplicado.
- **Escalas distintas en la presentación.** La columna `prioridad` usa los cortes 15 y 50, mientras que los colores del mapa en `plots.py` usan otra escala; la clasificación oficial es la de la columna `prioridad`.

## 7. Verificación

El módulo tiene 19 pruebas unitarias en `tests/test_processing.py` (`python -m pytest -q tests/test_processing.py`). Cada una arma una tabla pequeña con un caso difícil: registros repetidos, cines sin coordenadas, cineclubs, estrenos sin votos, fechas mal escritas, distritos escritos de distinta forma, distritos sin cines y población inválida. También se comprobó que el resultado de la reescritura coincide con el del borrador inicial en todas las tablas que usa el notebook, y que los gráficos y el mapa de `plots.py` se generan sin errores con la nueva salida.
