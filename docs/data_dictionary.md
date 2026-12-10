# Diccionario de datos

Zona de estudio: **Lima Metropolitana**, analizada distrito por distrito (muestra de 12 distritos).
Fechas en UTC (ISO 8601, segundos), salvo `fecha_consulta` de `peliculas_df`, que es la fecha local de consulta.

## `cines_df`  (`src/fetch_cines.py`; fuente: OpenStreetMap / Overpass API)

| Columna | Tipo | Nulos | Descripción |
|---|---|---|---|
| `osm_id` | str | no | ID único OSM con el tipo de objeto: `node/123`, `way/456`, `relation/789`. Clave primaria. |
| `nombre` | str | sí | Tag `name`; si falta, `brand` u `operator`. |
| `operador` | str | sí | Tag `operator` o `brand` (empresa o cadena). |
| `direccion` | str | sí | Tag `addr:full` o construida con `addr:street`, `addr:housenumber`, `addr:suburb`, `addr:city`. |
| `distrito` | str | no | Distrito consultado (clave de `DISTRITOS`). Une con `distritos_df.distrito`. |
| `lat`, `lon` | float | no | Coordenadas WGS84. En vías y relaciones es el centro (`out center`). |
| `pantallas` | int | sí | Número del tag `screen`; muy incompleto en OSM. |
| `web` | str | sí | Tag `website` o `contact:website`. |
| `fuente` | str | no | `OpenStreetMap/Overpass API`. |
| `fecha_extraccion` | str | no | Momento de la consulta del distrito. |
| `parametros` | str (JSON) | no | `zona`, `distrito`, `osm_names`, `bbox`, `admin_level`, `amenity`, `endpoint` usado. |

Metadatos de la consulta: `cines_df.attrs["errores"]` (distritos que fallaron) y `cines_df.attrs["sin_cines"]` (distritos con 0 cines en OSM). Cada consulta también guarda en `datos/` la respuesta y un `_meta.json` (fuente, fecha, parámetros, intentos, condiciones de uso).

Columnas que agrega `patterns.aplicar_patrones(cines_df)`:

| Columna | Tipo | Descripción |
|---|---|---|
| `es_cine_comercial` | bool | Regex 1: `False` para cine clubs, escuelas, museos, etc. |
| `cadena` | str | Regex 1: `cineplanet`, `cinemark`, `cinepolis`, `cinestar`, `uvk`... o nulo. |
| `en_centro_comercial` | bool | Regex 2: el nombre o la dirección menciona un mall o centro comercial. |
| `mall` | str | Regex 2: texto detectado (`real plaza`, `jockey plaza`...). |
| `formato` | str | Regex 2: `imax`, `4dx`, `xd`, `prime`, `vip`... o nulo. |

## `distritos_df`  (`src/fetch_poblacion.py`)

| Columna | Tipo | Nulos | Descripción |
|---|---|---|---|
| `distrito` | str | no | Clave de `DISTRITOS`. |
| `tipo_zona` | str | no | `turístico/céntrico` o `no céntrico` (criterio del equipo, definido en `DISTRITOS`). |
| `poblacion` | int | no | Habitantes (> 0). |
| `superficie_km2` | float | sí | Superficie del distrito, si el CSV la trae. |
| `anio` | int | no | Año de la cifra (censo o proyección). |
| `fuente_dato` | str | no | Cita de la tabla de origen (INEI). **Verificar antes de entregar.** |
| `fuente` | str | no | `CSV local (poblacion_distritos.csv)` o valores de respaldo en el código. |
| `fecha_extraccion` | str | no | Momento de la carga. |
| `parametros` | str (JSON) | no | `origen`, `archivo` y lista de distritos. |

## `peliculas_df`  (`src/fetch_tmdb.py`; fuente: TMDB, cartelera nacional)

| Columna | Tipo | Nulos | Descripción |
|---|---|---|---|
| `movie_id` | int | no | ID único de la película en TMDB. Clave primaria. |
| `titulo` | str | no | Título localizado según el idioma pedido (`es-PE`). |
| `fecha_estreno` | str | sí | Texto `AAAA-MM-DD` tal como lo manda TMDB (a veces vacío). La conversión a fecha la hace el procesamiento. |
| `generos` | list[str] | no | Nombres de género, por ejemplo `['Acción', 'Comedia']`. Un id desconocido figura como `Desconocido`. |
| `popularity` | float | sí | Índice de popularidad de TMDB (cambia a diario). |
| `vote_average` | float | sí | Calificación promedio, de 0 a 10. |
| `vote_count` | int | sí | Cantidad de votos. |
| `idioma_original` | str | sí | Código ISO 639-1. |
| `fecha_consulta` | str | no | Fecha en que se hizo la consulta (`AAAA-MM-DD`). |

Limitación: la cartelera de TMDB es nacional; no trae horarios por cine ni por distrito.