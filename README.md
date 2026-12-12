# Oferta de cines por distrito + cartelera vigente (Lima, Perú)

*Curso:* Lenguaje de Programación II · UNALM · 2026-II
*Integrantes:* Sánchez Cáceres Danuska Brunela · Quinto Pinedo Orlando Alfredo Ruben · Benavides Pezo Jaime Emilio · Diaz Pasache Sebastian Mauricio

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
| Diaz Pasache Sebastián Mauricio | @Auterio43 | Visualizaciones (plots.py), notebook principal, README final y storyboard |

## Fuentes y condiciones de uso
| Fuente | Qué aporta | Formato | Condiciones |
|---|---|---|---|
| TMDB API (/movie/now_playing, /genre/movie/list) | Cartelera vigente en Perú (region=PE, language=es-PE) | JSON | Uso no comercial y con atribución. https://www.themoviedb.org/api-terms-of-use |
| OpenStreetMap, Overpass API (amenity=cinema) | Cines de 12 distritos de Lima Metropolitana: nombre, operador, dirección, coordenadas, número de pantallas y web | JSON | Datos © OpenStreetMap contributors, licencia ODbL (https://www.openstreetmap.org/copyright). Sin clave; una consulta por distrito, con pausa, y servidor de respaldo. |
| INEI, Censos Nacionales 2017 (archivo referencia/poblacion_distritos.csv) | Población por distrito, usada para comparar la oferta de cines con la demanda potencial | CSV | Datos públicos del INEI; se cita la fuente y el año. INEI no ofrece API estable por distrito, por eso se usa un CSV versionado (con valores de respaldo en el código si el archivo no existe). |

Cada consulta a TMDB guarda en datos/ la respuesta y un archivo _meta.json con la fuente, la fecha, los parámetros, los intentos y las condiciones de uso.

> This product uses the TMDB API but is not endorsed or certified by TMDB.

## Estructura

src/         config.py · http_client.py · fetch_tmdb.py   (cada integrante agrega sus módulos)
tests/       test_cliente.py
notebooks/   prueba_tmdb.ipynb
datos/       respuestas guardadas de las APIs (no se suben)


## Cómo conectar con mis módulos (interfaz)
- *ClienteTMDB().obtener_peliculas_df() → peliculas_df* (DataFrame), una fila por película, con estas columnas:
  movie_id, titulo, fecha_estreno, generos, popularity, vote_average, vote_count, idioma_original, fecha_consulta.
  generos es una lista de nombres (ej. ['Acción', 'Comedia']). fecha_estreno viene como texto y puede estar vacía:
  la limpieza y conversión a fecha le toca al módulo de procesamiento.
- ClienteTMDB().obtener_cartelera() devuelve la lista de diccionarios original de TMDB (con genre_ids numéricos).
- ClienteTMDB().obtener_generos() devuelve un diccionario {id: nombre}.
- Para consultar otra API se puede heredar de ClienteAPI (en http_client.py) y redefinir validar().
- Los errores se lanzan como ErrorAPI; su atributo tipo es conexion, http, credenciales, parametros, vacia o estructura.

## Instalación
bash
python -m venv .venv
.venv\Scripts\activate          # Mac/Linux: source .venv/bin/activate
pip install -r requirements.txt

Copia .env.example como .env y pega tu token de TMDB (Configuración > API > Token de acceso de lectura).

## Ejecución
- Pruebas (sin internet): pytest
- Prueba con TMDB real: abrir notebooks/prueba_tmdb.ipynb
- Notebook principal: [COMPLETAR (4)]

## Cómo trabajamos en Git
- Nadie sube directo a main: cada uno trabaja en su rama (feat/...), hace commits con mensajes claros y abre un Pull request que otro compañero revisa.
- Nunca se sube el archivo .env.

## Resultados y limitaciones
[COMPLETAR (3y4)]

## Uso de IA generativa
Se usó Claude (Anthropic) como apoyo en la parte de cines, población y expresiones regulares:
- Diseño de la consulta a Overpass y del cliente `ClienteCines`, que hereda de `ClienteAPI`.
- Propuesta de las dos expresiones regulares (`REGEX_CADENA` y `REGEX_UBICACION`) y de sus casos de prueba.
- Redacción de las pruebas con pytest (`test_cines_poblacion.py`, `test_patterns.py`).
- Ayuda para resolver errores de entorno en VS Code (`No module named 'src'`, instalación de pytest).

Todo el código fue leído, ejecutado y probado por el integrante responsable. Las cifras de población se verifican manualmente contra INEI y no se aceptan sin revisar. El detalle de cada consulta a la IA está en la bitácora de IA del repositorio.