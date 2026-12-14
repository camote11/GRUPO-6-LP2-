# Oferta de cines por distrito + cartelera vigente (Lima, Perú)

**Curso:** Lenguaje de Programación II · UNALM · 2026-II  
**Integrantes:** Sánchez Cáceres Danuska Brunela · Quinto Pinedo Orlando Alfredo Rubén · Benavides Pezo Jaime Emilio · Díaz Pasache Sebastián Mauricio

## Objetivo
Cruzar la oferta de cines por distrito de Lima con la cartelera vigente de TMDB para apoyar la elección de distritos y películas de una campaña promocional por zona.

## Problemática, usuario y decisión

**Problemática.** En Lima Metropolitana la oferta de cines no se reparte igual: los distritos céntricos y turísticos (Miraflores, San Isidro, Barranco, San Borja, Surco, Cercado) concentran más salas y formatos premium, mientras que distritos muy poblados (San Juan de Lurigancho, Ate, Villa El Salvador, Los Olivos) tienen proporcionalmente menos. Una campaña promocional que ignore esa diferencia puede gastar presupuesto en zonas saturadas o dejar sin atender zonas con mucha población y poca oferta.

**Usuario.** El equipo de marketing de una cadena de cines o de un distribuidor que planifica campañas promocionales por zona.

**Decisión.** Elegir en qué distritos concentrar la campaña y qué películas de la cartelera vigente promocionar, comparando para cada distrito la cantidad de cines, las cadenas presentes, la presencia en centros comerciales y la población que atiende.

## Responsabilidades
| Integrante | Usuario GitHub | Parte |
|---|---|---|
| Sánchez Cáceres Danuska Brunela | @camote11 | Repositorio, consulta a TMDB y manejo de errores |
| Quinto Pinedo Orlando Alfredo Rubén | @Rubs-5 | Cines por distrito y población, expresiones regulares y consolidación de la bitácora de IA |
| Benavides Pezo Jaime Emilio | @jaimemiliobenav | Procesamiento e integración con pandas, métricas e índice de oportunidad, reporte técnico |
| Díaz Pasache Sebastián Mauricio | @Auterio43 | Visualizaciones (`plots.py`), notebook principal, README final y storyboard |

## Fuentes y condiciones de uso
| Fuente | Qué aporta | Formato | Condiciones |
|---|---|---|---|
| TMDB API (`/movie/now_playing`, `/genre/movie/list`) | Cartelera vigente en Perú (`region=PE`, `language=es-PE`) | JSON | Uso no comercial y con atribución. [https://www.themoviedb.org/api-terms-of-use](https://www.themoviedb.org/api-terms-of-use) |
| OpenStreetMap, Overpass API (`amenity=cinema`) | Cines de 12 distritos de Lima Metropolitana: nombre, operador, dirección, coordenadas, número de pantallas y web | JSON | Datos © OpenStreetMap contributors, licencia ODbL ([https://www.openstreetmap.org/copyright](https://www.openstreetmap.org/copyright)). Sin clave; consulta por distrito con pausa, servidor alternativo y respaldo por `bbox`. |
| INEI, Censos Nacionales 2017 (`referencia/poblacion_distritos.csv`) | Población por distrito, usada para comparar la oferta de cines con la demanda potencial | CSV | Datos públicos del INEI; se cita la fuente y el año. Al no existir API estable por distrito, se usa un CSV versionado con respaldo en código si el archivo no está presente. |

Cada consulta a TMDB guarda en `datos/` la respuesta y un archivo `_meta.json` con la fuente, la fecha, los parámetros, los intentos y las condiciones de uso.

> This product uses the TMDB API but is not endorsed or certified by TMDB.

## Estructura del repositorio
```text
├── src/
│   ├── config.py           # Rutas del proyecto y carga de variables de entorno
│   ├── http_client.py      # ClienteAPI base con reintentos, timeout y ErrorAPI
│   ├── fetch_tmdb.py       # Consulta a TMDB (cartelera vigente y géneros)
│   ├── fetch_cines.py      # Consulta a OpenStreetMap / Overpass por distrito
│   ├── fetch_poblacion.py  # Carga de población distrital INEI (CSV o respaldo)
│   ├── patterns.py         # Expresiones regulares (cine comercial, cadena, mall, formato)
│   ├── processing.py       # Limpieza, integración de tablas e índice de oportunidad
│   └── plots.py            # 4 gráficos estáticos (matplotlib/seaborn) y mapa Folium
├── notebooks/
│   ├── prueba_tmdb.ipynb         # Verificación aislada de TMDB
│   └── analisis_principal.ipynb  # Flujo completo: carga, métricas, gráficos, mapa e informe
├── tests/
│   ├── test_cliente.py
│   ├── test_cines_poblacion.py
│   ├── test_patterns.py
│   └── test_processing.py
├── referencia/             # Datos locales de población INEI
HEAD
├── docs/                   # Diccionario de datos y bitácora de uso de IA
=======
├── docs/                   # Diccionario de datos, bitácora de uso de IA y reporte técnico
8bfeb2c (actualizar README.md)
└── datos/                  # Caché local, figuras PNG y mapa HTML (ignorados por Git)
```

## Módulos e interfaces principales
- **Cartelera (`src/fetch_tmdb.py`):** `ClienteTMDB().obtener_peliculas_df()` devuelve `peliculas_df` con `movie_id`, `titulo`, `fecha_estreno`, `generos` (lista de nombres), `popularity`, `vote_average`, `vote_count`, `idioma_original` y `fecha_consulta`. Los errores de red o validación se lanzan como `ErrorAPI` (`conexion`, `http`, `credenciales`, `parametros`, `vacia` o `estructura`).
- **Cines y población (`src/fetch_cines.py`, `src/fetch_poblacion.py`, `src/patterns.py`):** `ClienteCines` hereda de `ClienteAPI` para extraer locales de los 12 distritos; `aplicar_patrones()` clasifica cines comerciales frente a cineclubs/museos y detecta cadena, centro comercial y formato; `cargar_poblacion()` entrega la tabla de población y tipo de zona (`turístico/céntrico` o `no céntrico`).
HEAD
- **Procesamiento (`src/processing.py`):** `ejecutar_pipeline_procesamiento()` limpia duplicados y tipos, filtra cines comerciales, calcula `cines_por_100k`, `hab_por_cine` e `indice_oportunidad` (0 a 100) y genera las tablas resumen por zona, cadena y género.

- **Procesamiento (`src/processing.py`):** `ejecutar_pipeline_procesamiento()` limpia duplicados y tipos, filtra cines comerciales, calcula `cines_por_100k`, `hab_por_cine` e `indice_oportunidad` (0 a 100) y genera las tablas resumen por zona, cadena y género. Las decisiones, supuestos y limitaciones del procesamiento se detallan en el reporte técnico (`docs/reporte_tecnico.md`).
8bfeb2c (actualizar README.md)
- **Visualizaciones (`src/plots.py`):** genera el ranking distrital (`grafico_oportunidad_distritos`), dispersión población vs. oferta (`grafico_poblacion_vs_cines`), distribución de calificaciones (`grafico_distribucion_calificaciones`), géneros dominantes (`grafico_generos_cartelera`) y el mapa interactivo con capas por distrito y por local (`mapa_oportunidad_lima`).

## Instalación
```bash
python -m venv .venv
.venv\Scripts\activate          # Mac/Linux: source .venv/bin/activate
pip install -r requirements.txt
```

Copia `.env.example` como `.env` y pega tu token de TMDB (*Configuración > API > Token de acceso de lectura*).

## Ejecución
- **Pruebas unitarias (sin internet):**
  ```bash
  pytest
  ```
- **Prueba rápida de TMDB:** abrir y ejecutar `notebooks/prueba_tmdb.ipynb`.
- **Análisis completo:** abrir `notebooks/analisis_principal.ipynb` y ejecutar todas las celdas.
  - Con `USAR_CACHE = True`, el notebook lee los archivos guardados en `datos/` (`cache_peliculas.json` y `cache_cines.csv`) y corre en pocos segundos.
  - Con `USAR_CACHE = False`, consulta en vivo a TMDB y Overpass (con respaldo automático por `bbox` si los servidores de Overpass están saturados).
  - Al finalizar, exporta en `datos/` los 4 gráficos (`fig1_oportunidad_distritos.png` a `fig4_generos_cartelera.png`) y el mapa interactivo (`mapa_oportunidad_lima.html`).

## Cómo trabajamos en Git
- Nadie sube directo a `main`: cada integrante trabaja en su rama (`feat/...`), hace commits con mensajes claros y abre un Pull Request revisado por otro compañero.
- Nunca se sube el archivo `.env` ni los archivos temporales generados en `datos/`.

## Resultados y limitaciones

### Principales hallazgos
- **Brecha entre zonas:** De 46 locales extraídos de OpenStreetMap quedaron **42 cines comerciales** (4 cineclubs/espacios culturales descartados). Los 6 distritos **no céntricos** agrupan a 2,673,941 habitantes con 19 cines (**0.71 cines/100k hab.**, índice promedio 37.23), frente a los 6 distritos **turístico/céntricos** con 892,959 habitantes y 23 cines (**2.58 cines/100k hab.**, índice promedio 8.77 — más de 3.6 veces la cobertura).
- **Distritos prioritarios:** **San Juan de Lurigancho** lidera el ranking de oportunidad (índice **100.00**; 1,038,495 hab. y 2 cines; 0.19/100k hab.), seguido por **Ate** (índice **57.70**; 599,196 hab. y 2 cines; 0.33/100k hab.). En el extremo opuesto, **San Isidro** registra 9.22 cines/100k hab. (índice 2.61), alrededor de 48 veces la cobertura per cápita de SJL.
- **Participación de cadenas:** **Cineplanet** concentra 20 de los 42 locales (**47.62 %**), seguido por **Cinestar** con 5 (**11.90 %**). UVK, Cinemark y los locales independientes suman 4 cada uno (9.52 % por grupo).
- **Cartelera vigente (48 títulos en TMDB):** Predominan **Drama** (18 títulos; mediana 7.81 en títulos con ≥ 5 votos), **Acción** (12; mediana 7.40), **Comedia** (10; mediana 7.12) y **Terror** (10; mediana 6.31). Entre los títulos con mayor respaldo de votos destacan *Puedes verlo todo* (8.33, 476 votos), *Yo soy Rocky* (8.27, 130 votos) y *Wild Horse Nine* (7.90, 397 votos).

### Recomendación de campaña
- Concentrar promociones (descuentos entre semana, combos familiares y pauta geolocalizada) en **San Juan de Lurigancho** y **Ate**, con una segunda fase en **Villa El Salvador** y **Los Olivos**.
- Priorizar alianzas con **Cineplanet** y **Cinestar** para maximizar cobertura en zonas no céntricas.
- Impulsar piezas centradas en **Drama**, **Acción** y **Comedia**, que combinan alto volumen en cartelera y medianas superiores a 7.1 puntos (dejando Terror en segundo plano por su menor valoración relativa).

### Limitaciones
- **Cartelera nacional (TMDB):** no detalla funciones ni horarios por sede o distrito.
- **OpenStreetMap:** es una fuente colaborativa con campos incompletos (`screen` casi vacío y `cines_en_mall` en 0), por lo que se contabilizan locales físicos y no capacidad de butacas. Además, en la consulta alternativa por `bbox`, los locales sin etiqueta distrital se asignaron al distrito de la muestra con centroide más cercano, pudiendo incluir locales limítrofes.
- **Población base:** el respaldo corresponde al Censo INEI 2017; para inversión real conviene actualizar los denominadores con proyecciones recientes.

## Uso de IA generativa
El equipo utilizó herramientas de IA generativa como apoyo en diseño, depuración y pruebas, manteniendo revisión y ejecución manual de todo el código:
HEAD
- **Claude (Anthropic) — Integrante 2:** consulta a Overpass y `ClienteCines`, expresiones regulares (`REGEX_CADENA`, `REGEX_UBICACION`), pruebas unitarias (`test_cines_poblacion.py`, `test_patterns.py`) y configuración de entorno en VS Code.
- **Gemini (Google) — Integrante 4:** ajuste de funciones de visualización en `plots.py`, integración de caché y respaldo `bbox` en `analisis_principal.ipynb`, borrador de procesamiento y revisión del `README.md`.

Todo el código fue leído, ejecutado y validado por el integrante responsable; las cifras de población y resultados numéricos se contrastaron directamente contra las salidas del proyecto. El detalle de las consultas se registra en la bitácora de IA del repositorio.

- **Claude (Anthropic) — Integrante 1:** organización del repositorio y división en módulos, manejo del token y de errores de conexión en la consulta a TMDB, y pruebas con respuestas HTTP simuladas.
- **Claude (Anthropic) — Integrante 2:** consulta a Overpass y `ClienteCines`, expresiones regulares (`REGEX_CADENA`, `REGEX_UBICACION`), pruebas unitarias (`test_cines_poblacion.py`, `test_patterns.py`) y configuración de entorno en VS Code.
- **Claude (Anthropic) — Integrante 3:** revisión del borrador de procesamiento, propuesta de código por etapas para la reescritura de `processing.py` y sus pruebas (`test_processing.py`), y borrador del reporte técnico.
- **Gemini (Google) — Integrante 4:** ajuste de funciones de visualización en `plots.py`, integración de caché y respaldo `bbox` en `analisis_principal.ipynb`, borrador de procesamiento y revisión del `README.md`.

Todo el código fue leído, ejecutado y validado por el integrante responsable; las cifras de población y resultados numéricos se contrastaron directamente contra las salidas del proyecto. El detalle de las consultas se registra en la bitácora de IA del repositorio (`docs/bitacora_iagen.md`).
8bfeb2c (actualizar README.md)
