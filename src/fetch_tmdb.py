"""Consulta de TMDB (The Movie Database): géneros y cartelera vigente.
Este módulo descarga, revisa y entrega la tabla peliculas_df con los géneros ya con nombre.
La limpieza (fechas vacías, duplicados, etc.) la hace el módulo de procesamiento."""
from datetime import date

import pandas as pd

from src.http_client import ClienteAPI, ErrorAPI
from src.config import IDIOMA, REGION, RUTA_DATOS, obtener_token


# Columnas de peliculas_df (acordadas con el equipo, ver README)
COLUMNAS_PELICULAS = ["movie_id", "titulo", "fecha_estreno", "generos", "popularity",
                      "vote_average", "vote_count", "idioma_original", "fecha_consulta"]


class ClienteTMDB(ClienteAPI):
    def __init__(self, token=None, **kwargs):
        if token is None:
            token = obtener_token()
        # TMDB recibe el token en el encabezado Authorization
        headers = {"accept": "application/json", "Authorization": "Bearer " + token}
        kwargs.setdefault("guardar_en", RUTA_DATOS)
        super().__init__("https://api.themoviedb.org/3", headers=headers, **kwargs)
        self.condiciones = ("Uso no comercial y con atribución. "
                            "https://www.themoviedb.org/api-terms-of-use")

    def validar(self, datos):
        """Revisa que TMDB haya devuelto un diccionario con 'results' o 'genres' y que no esté vacío."""
        if not isinstance(datos, dict):
            raise ErrorAPI("estructura", "TMDB no devolvió un objeto JSON.")
        if datos.get("success") is False:
            raise ErrorAPI("parametros", "TMDB indicó error: " + str(datos.get("status_message")))

        if "results" in datos:
            clave = "results"
        elif "genres" in datos:
            clave = "genres"
        else:
            raise ErrorAPI("estructura", "Faltan las claves 'results' o 'genres'.")

        if not isinstance(datos[clave], list):
            raise ErrorAPI("estructura", f"'{clave}' no es una lista.")
        if len(datos[clave]) == 0:
            raise ErrorAPI("vacia", f"TMDB devolvió '{clave}' vacío.")

    def obtener_generos(self, idioma=IDIOMA):
        """Devuelve un diccionario {id: nombre}, por ejemplo {28: 'Acción'}."""
        datos = self.get_json("/genre/movie/list", {"language": idioma}, "tmdb_generos")
        generos = {}
        for g in datos["genres"]:
            generos[g["id"]] = g["name"]
        return generos

    def obtener_cartelera(self, region=REGION, idioma=IDIOMA, max_paginas=3):
        """Devuelve la lista de películas en cartelera. TMDB entrega 20 por página."""
        # Se revisan los parámetros ANTES de consultar para no gastar una llamada inútil
        if len(region) != 2 or not region.isupper():
            raise ErrorAPI("parametros", f"region debe ser un código de 2 letras mayúsculas (ej. 'PE'), no '{region}'")
        if max_paginas < 1:
            raise ErrorAPI("parametros", "max_paginas debe ser 1 o más")

        peliculas = []
        pagina = 1
        total_paginas = 1   # se actualiza con la primera respuesta
        while pagina <= min(total_paginas, max_paginas):
            datos = self.get_json("/movie/now_playing",
                                  {"region": region, "language": idioma, "page": pagina},
                                  f"tmdb_cartelera_p{pagina}")
            peliculas.extend(datos["results"])
            total_paginas = datos.get("total_pages", 1)
            pagina += 1
        return peliculas

    def obtener_peliculas_df(self, region=REGION, idioma=IDIOMA, max_paginas=3):
        """Devuelve peliculas_df: una fila por película, con los géneros ya con nombre.

        >>> PUNTO DE INTEGRACIÓN: este DataFrame es lo que recibe Persona 3 (procesamiento).
        - 'generos' es una lista de nombres, por ejemplo ['Acción', 'Comedia'].
        - 'fecha_estreno' viene como TEXTO tal como lo manda TMDB (a veces vacío):
          convertirla y limpiarla le toca al módulo de procesamiento.
        """
        generos = self.obtener_generos(idioma)                    # {id: nombre}
        peliculas = self.obtener_cartelera(region, idioma, max_paginas)
        hoy = date.today().isoformat()

        filas = []
        for p in peliculas:
            nombres = []
            for id_genero in p.get("genre_ids", []):
                nombres.append(generos.get(id_genero, "Desconocido"))   # por si aparece un id nuevo
            filas.append({
                "movie_id": p.get("id"),
                "titulo": p.get("title"),
                "fecha_estreno": p.get("release_date"),
                "generos": nombres,
                "popularity": p.get("popularity"),
                "vote_average": p.get("vote_average"),
                "vote_count": p.get("vote_count"),
                "idioma_original": p.get("original_language"),
                "fecha_consulta": hoy,
            })
        return pd.DataFrame(filas, columns=COLUMNAS_PELICULAS)
